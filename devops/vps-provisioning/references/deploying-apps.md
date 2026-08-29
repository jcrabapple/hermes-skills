# Deploying containerized web apps to the provisioned VPS

Battle-tested 2026-08-22 on the FeedEcho v1.12.0/v1.12.1 deploy to the user's VPS (107.150.1.236). This is the "deploy step" vps-provisioning defers to. The box runs docker (not podman — that's the Aurora desktop convention).

## Artifacts to ship (from the repo)

- `docker-compose.yml` with app + Postgres + Caddy on a dedicated compose network (e.g. 172.28.0.0/16). App container gets NO host port (network-only, reachable only through Caddy); Postgres also network-only.
- `Caddyfile` (site name, reverse_proxy to app, auto-TLS)
- `.env` — generated secrets (`token_urlsafe`), 0600, built on the VPS from Infisical vars
- README hosted-section for the operator

## Release chain (repo side)

1. Bump the version across all manifest files (pyproject + Dockerfile + compose + workflow), tag `vX.Y.Z`, `gh release create vX.Y.Z --title ... --notes ...`.
2. **Push via SSH** (`git@github.com:owner/repo.git`): HTTPS push is rejected when the release adds/edits a workflow file and the PAT lacks the `workflow` scope. SSH key auth has no scope limit. (The Actions build itself uses the workflow token, so GHCR builds are unaffected.)
3. Build + push the image to GHCR, then make the package PUBLIC so the VPS pulls without docker login: `gh api /user/packages/container/<repo>/visibility -f visibility=public -X PATCH`. Private packages would need a PAT on the VPS.

## Deploy order (verify each step before the next)

1. **Create the DNS A record BEFORE starting Caddy** — Caddy needs the name resolving for ACME. Porkbun API: see the `porkbun-domain-api` skill.
2. **Ship and start**: scp compose + Caddyfile + .env to `/opt/<app>/`, `docker compose up -d`.
3. **Wait for Postgres readiness with a retry loop, not a fixed sleep.** 8s was NOT enough. Poll `pg_isready` (`docker compose exec -T db pg_isready -U <user>`) until ready, then run migrations / dialect tests.
4. **Verify TLS end-to-end**: `curl https://<domain>/healthz` → `{"status":"ok"}`; unauthenticated `/` → 401 (multi-tenant gate working); `/login` → 200.

## Verification with a session cookie (no browser)

Python urllib: HTTPRedirectHandler subclass that returns None (so redirects RAISE HTTPError — catch it and read `e.code`; 302 means success), plus HTTPCookieProcessor. POST /login → expect HTTPError 302, then GET `/` with the cookie jar → assert the logged-in email appears in the HTML plus chrome markers (trial banner, stats grid, logout form). Register → 302 = account created, same raise-on-redirect semantics.

## Pitfalls that actually bit

- **Caddy env passthrough**: the Caddy container must receive its env via compose `env_file:`/`environment:` — the Caddyfile alone does not read `.env`. Missing ACME/email vars → crash-loop on first boot. (Caught by review pre-ship; would have crash-looped in production.)
- **Pin image tags and service versions in compose — never `:latest`.**
- **SQLite-only suites miss PG dialect bugs.** Production FeedEcho's dashboard 500'd on Postgres: `fetchone()[0]` raises `KeyError: 0` on psycopg dict_row (sqlite's Row allows positional). Ship a real-PG regression test (pytest `pg` marker + podman PG + readiness poll) BEFORE the first production deploy. Details in backend-engineering's `sqlite-pg-dialect` reference.
- **URL-safe passwords**: generate with `secrets.token_urlsafe()`; enforce/state length in the registration UI or validation 400s ("password too short").

## Remote one-off scripts (quoting rules)

Running a script inside the app container on the VPS went through three failed shapes before the working one:

1. NEVER interpolate secrets or scrypt hashes into a double-quoted ssh command — bash expands `$131072` (any `$n`) and silently corrupts the value. An UPDATE that "succeeded" stored a mangled hash; login 401'd forever.
2. NEVER inline `python -c '...'` inside ssh double quotes — quote layers get eaten and valid code arrives as a SyntaxError.
3. WORKING PATTERN:
   - write the script locally (plain python, no nested quoting),
   - `scp script.py user@ip:/tmp/script.py`,
   - `ssh user@ip 'docker cp /tmp/script.py <container>:/tmp/script.py && docker exec -e PYTHONPATH=/app -e SECRET=<value> <container> python /tmp/script.py'`.
   - `docker exec -w /app` does NOT help: for `python /tmp/script.py`, `sys.path[0]` is the SCRIPT's dir (/tmp), not cwd. Set `PYTHONPATH=/app` explicitly.
   - Carry secrets via `-e NAME=value` env vars (`token_urlsafe` values are shell-safe) — never through the command text.
4. Verify the roundtrip inside the container (print `verify_password(...)` result) before trusting the write; only then store the secret in Infisical.

## Post-deploy checklist

- [ ] https://<domain>/healthz → 200
- [ ] unauthenticated / → 401; /login → 200
- [ ] register → 302; login → 302; dashboard 200 with the user's email
- [ ] release tagged, GHCR image pushed, compose pinned
- [ ] local self-hosted copy pulled (`git pull --ff-only`) + service restarted on the same version
