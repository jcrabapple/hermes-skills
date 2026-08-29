# Mastodon Collections Directory — fly.io Apps

## Production App

- **App name:** `mastodon-collections-directory-1782847084`
- **URL:** `https://collections.mastoadmin.social` (custom domain, CNAME to fly.io)
- **fly.dev URL:** `mastodon-collections-directory-1782847084.fly.dev`
- **Region:** iad (Virginia)
- **Machine:** `851397f11e73d8`, v6
- **Volume:** `vol_r7y1zxpo309mmq1r` (1GB, encrypted, at `/data`)
- **Auto-stop:** enabled (machine suspends after inactivity)
- **Secrets:** `SESSION_SECRET`, `REDIRECT_URI`
- **Local project:** `~/projects/mastodon-collections-directory/` (git: master)

## Staging App

- **App name:** `mastodon-collections-directory-staging`
- **URL:** `mastodon-collections-directory-staging.fly.dev`
- **Region:** iad (Virginia)
- **Machine:** `286d252b376108`
- **Volume:** `vol_491nopnk27eoql6r` (1GB, encrypted, at `/data`)
- **Secrets:** `SESSION_SECRET`, `REDIRECT_URI`
- **Local project:** `~/projects/mastodon-collections-directory-staging/` (git: main)

## Stack

- **Runtime:** Node.js 22 (ESM, Express 5)
- **Database:** SQLite at `/data/collections.db` (production), `./collections.db` (dev)
- **Session store:** SQLite at `/data/sessions.db` via `connect-sqlite3` (both prod + staging). MemoryStore was used initially but breaks with auto-stop — see pitfall in SKILL.md.
- **Dependencies:** express, cors, node-fetch, sqlite3, express-session, connect-sqlite3
- **Port:** 3000 internal
- **Docker image:** `node:22-bookworm` with build tools for sqlite3 source compilation

## Database Schema

```sql
CREATE TABLE collections (
    uri TEXT PRIMARY KEY,
    instance TEXT,
    collection_id TEXT,
    url TEXT,
    name TEXT,
    description TEXT,
    language TEXT,
    tag TEXT,
    item_count INTEGER,
    submitted_by TEXT,       -- added in v1.1 (OAuth)
    created_at TEXT
);

CREATE TABLE oauth_apps (
    instance TEXT PRIMARY KEY,
    client_id TEXT,
    client_secret TEXT,
    redirect_uri TEXT,
    created_at TEXT
);
```

6 collections as of 2026-07-01 (production). Staging has a fresh empty DB. OAuth apps registered per-instance are cached in the `oauth_apps` table.

## Features

### v1.0
- Manual URL submission: users paste a Mastodon Collection URL
- Server fetches collection metadata from instance API, stores in SQLite
- Searchable card grid with light/dark theme toggle

### v1.1 (deployed to both production + staging)
- Mastodon OAuth2 with PKCE flow
- User enters their instance -> server registers OAuth app (cached per instance in DB)
- Redirect to instance authorize page -> callback exchanges code for token
- Fetches user profile via `verify_credentials`
- "My Collections" section: fetches user's collections via `GET /api/v1/accounts/:id/collections`
- "Add to Directory" button on each collection card
- Authenticated submissions store submitter's acct
- Scopes: `read:accounts read:collections` (read-only)

## Custom Domain

Production is accessible via `https://collections.mastoadmin.social` (CNAME to fly.io). Staging remains on `*.fly.dev`.

### OAuth Debugging Path (session_expired)

Four bugs were hit in sequence when implementing OAuth. All four must be fixed for the flow to work on fly.io with auto-stop + custom domain:

1. **Auto-stop kills MemoryStore** — machine suspends during the OAuth redirect. Session data is gone when callback arrives. Fix: switched to `connect-sqlite3` backing store writing to `/data/sessions.db` on the persistent volume.

2. **Secure cookies not set behind proxy** — even with SQLite store, the cookie never reached the browser. fly.io terminates TLS at proxy, forwards plain HTTP. `cookie.secure = true` meant Express refused to set the Set-Cookie header. Symptom: session IDs were different at login vs callback (`sid=hoeV...` vs `sid=k6KG...`). Fix: `app.set('trust proxy', 1)` so Express honors `X-Forwarded-Proto: https`.

3. **Session save race** — `req.session.oauth = {...}` followed by `res.json()` sometimes responds before SQLite finishes writing. Fix: explicitly `await req.session.save()` before sending the auth URL response.

4. **Stale OAuth app redirect_uri after custom domain change** — when the app is accessed via a custom domain (e.g. `collections.mastoadmin.social`) after initially being deployed on `*.fly.dev`, the cached OAuth app in the `oauth_apps` table still has the old `fly.dev` redirect URI. Mastodon redirects back to the wrong domain, so the session cookie doesn't match and the callback gets a fresh (empty) session. Symptom: same "session_expired" error, but logs show the callback SID differs from the login SID even with `trust proxy` fixed. Fix: delete stale `oauth_apps` entries where `redirect_uri != current REDIRECT_URI`, and add code to auto-detect and re-register when the redirect URI changes:
  ```js
  if (existing.length > 0 && existing[0].redirect_uri !== REDIRECT_URI) {
    await runQuery('DELETE FROM oauth_apps WHERE instance = ?', [instance]);
  }
  ```
  The `REDIRECT_URI` env var must be set via `flyctl secrets set` to the custom domain callback URL.

### Key debugging command
```bash
flyctl logs -a <app> --no-tail | grep AUTH
```
The server logs `[AUTH]` lines with session IDs at login and callback. If the SIDs differ, the cookie isn't being set (check `trust proxy` setting).

## API Endpoints

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/auth/login` | No | Begin OAuth flow for given instance |
| GET | `/auth/callback` | No | OAuth redirect callback |
| GET | `/auth/status` | Session | Check if logged in |
| POST | `/auth/logout` | Session | Revoke token + destroy session |
| GET | `/api/my-collections` | Session | Fetch user's collections from their instance |
| POST | `/api/submit` | Optional | Add collection to directory (uses auth token if same instance) |
| GET | `/api/search?q=` | No | Search directory collections |
| GET | `/api/collection/:instance/:id` | Optional | Fetch collection detail from instance |

## How source was recovered

The app was originally deployed from a Macbook via OhMyPi coding harness.
No git repo existed. Source was pulled directly from the fly.io container:

1. `flyctl ssh console -a <app> -C "ls -la /app"` — discovered file structure
2. `flyctl ssh console -a <app> -C "cat /app/server.js"` — grabbed server code
3. `flyctl ssh console -a <app> -C "cat /app/public/index.html"` — frontend files
4. `flyctl ssh sftp get -a <app> /data/collections.db /tmp/collections.db` — SQLite DB
5. `flyctl config show -a <app>` — reconstructed fly.toml from JSON output
6. Created Dockerfile (not present in container) based on Node.js 22 bookworm
