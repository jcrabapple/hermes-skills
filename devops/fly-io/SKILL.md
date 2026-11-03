---
name: fly-io
description: Deploy, manage, and debug applications on fly.io. Covers flyctl installation on immutable Linux, authentication, deploying Dockerized apps, SSH console/SFTP file retrieval, volume management, staging clones, and reconstructing lost config from running apps.
---

# fly.io Operations

## When to use

- Deploying, updating, or managing apps on fly.io
- Retrieving source code or data from a fly.io app container (no git repo)
- Reconstructing lost fly.toml or Dockerfile from a deployed app
- Debugging fly.io app issues (suspended apps, volume data, SSH access)
- Cloning an app to a staging environment

## Fly MCP server (mcp.fly.io) and Sprites

Fly announced (2026-10-23, blog `feng-shui-for-robots`) a hosted MCP server at `https://mcp.fly.io` that covers both Sprites and existing Fly apps over one connection. Not connected here yet (needs a browser OAuth consent; ask Jason before wiring it into `mcp_servers` in config.yaml, see native-mcp skill).

- **Auth**: browser OAuth, no API token. Consent screen picks the org, which existing apps, and Sprites permissions. Discovery only returns what was approved; unapproved apps look nonexistent.
- **Can do on approved apps**: Machines (list/get/create/start/stop/restart/suspend/signal/cordon/exec/leases/events), volumes (CRUD, extend, snapshots), app secrets (set/delete; values never returned). IPs and certificates are read-only.
- **Cannot do**: deployments, app creation (`create the app first`, then grant it), product provisioning (Postgres/MPG), org admin. Keep using `flyctl deploy` / `flyctl apps create` for those.
- **Sensitive reads** (machine config, versions, processes, exec) need separate explicit grants (`fly:machines:sensitive:read`, `fly:machines:exec`). Mutations are not auto-retried: after a lost response, inspect before repeating.
- **Sprites tools**: create/destroy, exec, file read/write/list, services (+logs), checkpoints (create/list/restore), network policy. `get_sprite_info` and the inspector do not wake a Sprite; runtime reads, logs and files may. Grant may limit `name_prefix` and `max_sprites_total`; call `get_fly_context` first.
- **Intended workflow**: prototype on a Sprite (real Linux box, services get an HTTPS URL, checkpoint before risky changes), then migrate to a Fly Machine + volume + secrets once it needs to be always-on.
- **Sprites storage (SBD)**: Sprites now use the Sprites Block Device (ext4 on an NBD device backed by a bucket) instead of the old JuiceFS layer. Checkpoints are block snapshots from one catalog; restore costs about a restart. Sprites created before 2026-10-06 can be migrated: https://docs.fly.io/sprites/sprite-maintenance#storage-upgrades

## Installing flyctl on Aurora (Fedora Immutable)

flyctl's official install script installs to `~/.fly/bin/` — no root needed, works on immutable filesystems.

```bash
curl -L https://fly.io/install.sh | sh
```

Add to PATH (persists across sessions):

```bash
# Append to ~/.bashrc
export FLYCTL_INSTALL="~.fly"
export PATH="$FLYCTL_INSTALL/bin:$PATH"
```

Verify: `flyctl version`

> Do NOT use `brew install flyctl` — Homebrew's flyctl is often outdated. The install script always gets the latest.

## Authentication

```bash
flyctl auth login
```

Opens a browser-based OAuth flow. In Hermes desktop GUI, run with `pty=true` and `background=true` + `notify_on_complete=true` — the spinner ("Waiting for session...") runs for ~30-60 seconds while the user authenticates in their browser.

Verify: `flyctl auth whoami`

For headless/CI: `flyctl auth token` (uses saved token, no browser).

## App Management

### List apps
```bash
flyctl apps list
```

### Check app status
```bash
flyctl status -a <app-name>
```
Shows machine ID, region, state (running/stopped/suspended), and deployment info.

### Start/stop machines
```bash
flyctl machine start <machine-id> -a <app-name>
flyctl machine stop <machine-id> -a <app-name>
```

> Apps with `auto_stop_machines: true` will suspend after inactivity. This is normal and free-tier friendly. The machine restarts on first HTTP request.

### View app config (reconstruct lost fly.toml)
```bash
flyctl config show -a <app-name>
```
Returns the full app configuration as JSON — includes env vars, volume mounts, http_service settings, VM size. Use this to rebuild a lost `fly.toml`.

## SSH Console and SFTP

### Run a single command on the container
```bash
flyctl ssh console -a <app-name> -C "ls -la /app"
flyctl ssh console -a <app-name> -C "cat /app/server.js"
flyctl ssh console -a <app-name> -C "cat /app/package.json"
```

### Interactive shell
```bash
flyctl ssh console -a <app-name>
```

### Download files (SFTP)
```bash
flyctl ssh sftp get -a <app-name> /data/collections.db /tmp/collections.db
```

Works for binary files (SQLite DBs, images). Use `sftp put` to upload.

## Retrieving Source Code from a Running Container

When the source code isn't in a git repo (e.g. app was built and deployed from another machine), pull it directly from the fly.io container:

> **Reference:** `references/mastodon-oauth-collections-api.md` — condensed Mastodon OAuth2 + Collections API docs (endpoints, scopes, PKCE flow) for apps integrating Mastodon authentication.

> **Reference:** `references/mastodon-collections-directory.md` — app-specific inventory, schema, API endpoints, and OAuth debugging path for the Mastodon Collections Directory project.

1. **List files**: `flyctl ssh console -a <app-name> -C "ls -la /app"`
2. **Text files**: `flyctl ssh console -a <app-name> -C "cat /app/<filename>"` — capture output, write locally
3. **Binary files**: `flyctl ssh sftp get -a <app-name> /path/to/file /local/path`
4. **Reconstruct fly.toml**: `flyctl config show -a <app-name>`
5. **Write Dockerfile**: Based on the app's dependencies and runtime (check `package.json`, `requirements.txt`, etc.)

- **PATH not loaded in detached shell commands** — when invoking `flyctl` via `terminal` in a detached shell (e.g., `background=True`), `~/.bashrc` or `~/.profile` may not be sourced automatically. If `flyctl` is not found, prepend the command with the necessary `export` statements: `export FLYCTL_INSTALL="~.fly" && export PATH="$FLYCTL_INSTALL/bin:$PATH" && flyctl ...`
- **flyctl deploy can take a long time to complete** — especially on the first deploy or when there are many layer changes, `flyctl deploy` can take several minutes. Ensure adequate `timeout` on `terminal` and `process` tools when waiting for deployment.

### Pitfall: `-C` flag does not support shell operators

The `-C` flag passes the entire command as arguments to a single binary. Shell operators (`;`, `&&`, `||`, `2>&1`, pipes) are treated as literal arguments, not shell syntax.

**Broken** (operators treated as file arguments to `ls`):
```bash
flyctl ssh console -a app -C "ls -la /app && cat /app/server.js"
# Error: ls: cannot access '&&': No such file or directory
# Error: ls: cannot access 'cat': No such file or directory
```

**Correct** — run each command separately:
```bash
flyctl ssh console -a app -C "ls -la /app"
flyctl ssh console -a app -C "cat /app/server.js"
flyctl ssh console -a app -C "cat /app/package.json"
```

For multi-command sequences, use interactive SSH (`flyctl ssh console -a app` without `-C`) and type commands manually, or script with multiple `-C` calls.

## Deploying Apps

### Project structure
```
my-app/
├── Dockerfile       # Container build instructions
├── fly.toml         # fly.io config (region, volumes, http_service)
├── .dockerignore    # Exclude node_modules, .git, local DBs
├── package.json     # (for Node apps)
├── server.js
└── public/          # Static assets
```

### Minimal Dockerfile (Node with native addons)
```dockerfile
FROM node:22-bookworm

RUN apt-get update && apt-get install -y python3 make g++ && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY package.json ./
RUN npm install --production --build-from-source

COPY . .

EXPOSE 3000

CMD ["node", "server.js"]
```

> **Why `--build-from-source`?** If the app uses native addons like `sqlite3`, prebuilt binaries may require a newer GLIBC than the slim image provides. Building from source avoids this entirely. If you're certain your deps have no native addons, `FROM node:22-slim` + `npm install --production` is fine and produces a smaller image.

> **Why `npm install` instead of `npm ci`?** When source is recovered from a fly.io container, `package-lock.json` may not exist. `npm ci` requires it; `npm install` does not. If you have the lock file, prefer `npm ci` for reproducible builds.

### Minimal fly.toml
```toml
app = "<app-name>"
primary_region = "iad"

[env]
  NODE_ENV = "production"

[mounts]
  source = "data"
  destination = "/data"

[http_service]
  internal_port = 3000
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true
  min_machines_running = 0
  processes = ["app"]

[[vm]]
  memory = "1gb"
  cpu_kind = "shared"
  cpus = 1
```

### Deploy
```bash
cd ~/projects/my-app
flyctl deploy --remote-only -y
```

> `--remote-only` uses fly.io's remote builder — no local Docker daemon needed. Essential on Aurora (immutable Fedora) where Docker isn't available outside Podman/toolbox.

For first deploy: `flyctl launch` (creates app, generates fly.toml, deploys).

## Cloning an App for Staging

To create a separate staging environment without touching production:

1. Copy the local project directory: `cp -r ~/projects/my-app ~/projects/my-app-staging`
2. Remove old `.git` and local DB: `rm -rf .git collections.db`
3. Create the fly.io app: `flyctl apps create <staging-name>`
4. Create a volume: `flyctl volumes create data --app <staging-name> --region iad --size 1 -y`
5. Update `fly.toml`: set `app = "<staging-name>"` at the top
6. Set secrets: `flyctl secrets set SESSION_SECRET="$(openssl rand -hex 32)" -a <staging-name>`
7. Deploy: `flyctl deploy --remote-only -y`

## Volume Management

### List volumes
```bash
flyctl volumes list -a <app-name>
```

### Create a volume
```bash
flyctl volumes create data -a <app-name> --size 1 -y
```

### Volume auto-extend
fly.toml can configure automatic volume growth:
```toml
[mounts]
  source = "data"
  destination = "/data"
  auto_extend_size_threshold = 80
  auto_extend_size_increment = "1GB"
  auto_extend_size_limit = "10GB"
```

## Secrets

### List secrets
```bash
flyctl secrets list -a <app-name>
```

### Set secrets
```bash
flyctl secrets set KEY=value -a <app-name>
```

> Secrets show as names only (no values) in `flyctl secrets list`. Values are injected as environment variables at runtime. Setting secrets triggers a machine config update + restart automatically — no separate deploy needed.

## Useful Commands Quick Reference

| Task | Command |
|------|---------|
| List apps | `flyctl apps list` |
| App status | `flyctl status -a <name>` |
| Show config | `flyctl config show -a <name>` |
| Deploy | `flyctl deploy --remote-only -a <name> -y` |
| SSH single command | `flyctl ssh console -a <name> -C "cmd"` |
| SSH interactive | `flyctl ssh console -a <name>` |
| SFTP download | `flyctl ssh sftp get -a <name> /remote /local` |
| SFTP upload | `flyctl ssh sftp put -a <name> /local /remote` |
| List volumes | `flyctl volumes list -a <name>` |
| List secrets | `flyctl secrets list -a <name>` |
| Set secret | `flyctl secrets set KEY=val -a <name>` |
| Start machine | `flyctl machine start <id> -a <name>` |
| Stop machine | `flyctl machine stop <id> -a <name>` |
| App logs | `flyctl logs -a <name>` |
| Open in browser | `flyctl open -a <name>` |

## App Inventory

| App | Region | Purpose | Volume |
|-----|--------|---------|--------|
| `mastodon-collections-directory-1782847084` | iad | Mastodon Collections Directory — production | `data` (1GB) at `/data` |
| `mastodon-collections-directory-staging` | iad | Mastodon Collections Directory — staging | `data` (1GB) at `/data` |

### Pitfalls

- **FastAPI/Uvicorn `og:url` showing `http://` instead of `https://` on Fly.io** — When deploying FastAPI or Uvicorn applications behind Fly.io's proxy, `request.url_for` (or similar URL generation) might incorrectly generate `http://` URLs instead of `https://`. This is because Uvicorn, by default, does not trust `X-Forwarded-Proto` headers set by proxies. **Fix:** Add `--forwarded-allow-ips "*"` to your Uvicorn `CMD` in the Dockerfile:
  ```dockerfile
  CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
  ```
  Without `--forwarded-allow-ips "."`, Uvicorn will not correctly handle the forwarded headers, leading to incorrect base URLs in generated links and Open Graph tags.

### Pitfalls

- Local `flyctl` builds use local Docker daemon. Remote builds use Fly.io's build servers. Debug remote build failures by running `flyctl deploy --local-only` to force local build and inspect the build output directly.
- When `pip install .` fails in a Dockerfile with `ValueError: Unable to determine which files to ship inside the wheel`, it means `hatch` (or similar build backend) can't infer the package structure. Instead of `pip install .`, explicitly list all dependencies in `requirements.txt` and `RUN pip install -r requirements.txt`, or list them directly in the `RUN pip install` command in the Dockerfile.
- **Suspended apps still allow SSH** — fly.io keeps machines in "stopped" state for auto-stop apps, but `flyctl ssh console` still works. You can retrieve files without starting the machine.
- **`flyctl info` is deprecated** — use `flyctl status`, `flyctl ips list`, and `flyctl services list` instead.
- **PATH not persisted in background shells** — after adding flyctl to `.bashrc`, export PATH explicitly in each terminal command: `export FLYCTL_INSTALL="~.fly" && export PATH="$FLYCTL_INSTALL/bin:$PATH"`
- **Node `package-lock.json` in container** — if pulling source from container, grab `package-lock.json` too (not just `package.json`) so `npm ci` works locally with exact versions. If it's missing, use `npm install` instead of `npm ci`.
- **GLIBC_2.38 not found (sqlite3 native addon)** — `node:20-slim` and `node:22-slim` (Debian Bookworm) ship GLIBC 2.36, but sqlite3's prebuilt binary requires GLIBC 2.38. The app crashes on boot with `ERR_DLOPEN_FAILED`. Fix: use `node:22-bookworm` (full image) + install build tools (`python3 make g++`) + `npm install --build-from-source`. This compiles the native addon against the container's actual GLIBC. The image is larger (~344MB vs ~85MB) but works reliably.
- **`flyctl deploy` can stall pushing layers** — remote builder uploads can hang for 5+ minutes on first deploy (no cache). If the push seems stuck with no new log lines, kill and retry — the second attempt usually completes quickly because layers are already partially pushed to the registry.
- **`flyctl secrets set` triggers machine restart** — setting secrets updates the machine config and restarts it automatically. No separate deploy needed for env var changes.
- **Auto-stop kills in-memory session stores** — `auto_stop_machines: true` suspends the machine after inactivity. If the app uses `express-session` with the default MemoryStore, all sessions are lost when the process dies. This **breaks OAuth redirect flows**: the user starts the login on your site, gets redirected to the instance's auth page, and by the time they come back the machine has auto-stopped and restarted with a fresh memory state — the session is gone, causing "session_expired" errors. **Fix:** use a persistent session store (e.g. `connect-sqlite3` backed by a SQLite file on the persistent volume) so sessions survive machine restarts. This is critical for any fly.io app with auto-stop that uses sessions, not just OAuth.
- **Secure cookies not set behind fly.io proxy** — fly.io terminates TLS at the proxy and forwards plain HTTP to the app. If `express-session` is configured with `cookie.secure = true` (common for production), the app sees an HTTP connection and **never sends the Set-Cookie header**. The session is created in the store but the cookie never reaches the browser. The session ID is different on each request, and OAuth callbacks fail with "session_expired" even though the server-side store works. **Fix:** add `app.set('trust proxy', 1)` before any middleware so Express honors the `X-Forwarded-Proto: https` header from fly's proxy. This is required for **any** Express app on fly.io that uses secure cookies. Debugging tip: log `req.sessionID` at login and callback — if the SIDs differ, the cookie isn't being set.
- **Session save race condition** — with async session stores (SQLite, Redis), `req.session.foo = bar` followed by `res.json()` may respond before the store finishes writing. The session data exists in memory but not in the persistent store when the next request arrives. **Fix:** explicitly call `req.session.save()` before responding:
  ```js
  await new Promise((resolve, reject) => {
    req.session.save(err => err ? reject(err) : resolve());
  });
  res.json({ authUrl });
  ```
  This is especially important for OAuth flows where the next request (the callback) may hit a freshly restarted machine.
- **Stale OAuth redirect_uri after domain change** — when switching from `*.fly.dev` to a custom domain, any OAuth apps registered on external services (e.g. Mastodon instances) still have the old redirect URI cached in your database. The external service redirects back to the old domain, so the session cookie doesn't match and auth fails with "session_expired". Symptom: same as the `trust proxy` bug (different SIDs at login vs callback), but `trust proxy` is already correct. **Fix:** set the `REDIRECT_URI` env var via `flyctl secrets set` to the new domain, delete stale OAuth app entries from the DB, and add code to auto-detect mismatches:
  ```js
  if (existing.redirect_uri !== REDIRECT_URI) {
    await db.run('DELETE FROM oauth_apps WHERE instance = ?', [instance]);
  }
  ```
  The server will re-register with the correct redirect URI on the next login attempt.
