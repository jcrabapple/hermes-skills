# Docker Compose v2 on Podman — Full Adaptation Workflow

When a Docker Compose project uses `depends_on` with `condition: service_healthy`
or `condition: service_started`, the `podman-compose` Python script (v1.x)
fails with "not a valid container, cannot be used as a dependency" errors. The
fix is to install Docker Compose v2 binary and point it at the Podman socket.

This reference covers the full workflow discovered deploying the Promptly
project (12-service stack with health conditions, tmpfs, read-only filesystems,
and bind mounts) on Aurora Linux (Fedora immutable, SELinux enforcing, rootless
Podman).

## Step 1: Install Docker Compose v2 Binary

```bash
mkdir -p ~/.local/lib/docker/cli-plugins
curl -fsSL "https://github.com/docker/compose/releases/download/v2.29.2/docker-compose-linux-$(uname -m)" \
  -o ~/.local/lib/docker/cli-plugins/docker-compose
chmod +x ~/.local/lib/docker/cli-plugins/docker-compose
```

Verify: `~/.local/lib/docker/cli-plugins/docker-compose version`

The `docker` command on Aurora is a symlink to `podman`. Docker Compose v2
binary works standalone against the Podman socket — it doesn't need the
Docker CLI.

## Step 2: Ensure Podman Socket is Running

```bash
systemctl --user start podman.socket
systemctl --user status podman.socket
# Socket path: /run/user/<uid>/podman/podman.sock
```

## Step 3: Generate .env Secrets

```bash
cd <project-dir>
cp .env.example .env 2>/dev/null || true

SECRET_KEY=$(openssl rand -hex 32)
POSTGRES_PASSWORD=$(openssl rand -hex 24)
SEARXNG_SECRET=$(openssl rand -hex 32)

sed -i "s|^SECRET_KEY=change-me.*|SECRET_KEY=${SECRET_KEY}|" .env
sed -i "s|^POSTGRES_PASSWORD=change-me.*|POSTGRES_PASSWORD=${POSTGRES_PASSWORD}|" .env
sed -i "s|^SEARXNG_SECRET=change-me.*|SEARXNG_SECRET=${SEARXNG_SECRET}|" .env
```

Also check for port conflicts before starting:
```bash
ss -tlnp | grep -E ':(8087|8488|11435)\b'
```

## Step 4: Build Images with podman-compose

Use `podman-compose build` (or individual `podman build` commands) to build
the images. Do NOT use docker-compose v2 for building — its BuildKit backend
conflicts with Podman's container storage.

```bash
# Set env for short-name resolution if needed
export CONTAINERS_SHORT_NAME_MODE=permissive
podman-compose build
```

### Image Naming Mismatch

`podman-compose build` derives image prefixes from the compose project name
but **drops uppercase characters**. For example, project name "Promptly" produces
images like `romptly_backend`, `romptly_frontend`. Docker Compose v2 expects
lowercase hyphen-separated names: `promptly-backend`, `promptly-frontend`.

Find what was built:
```bash
podman images --format '{{.Repository}}:{{.Tag}}' | grep -i romptly
```

Retag to match what docker-compose v2 expects (check with `docker-compose config --images`):
```bash
for svc in backend frontend arq-worker sandbox whisper tts collab; do
  podman tag localhost/romptly_${svc}:latest localhost/promptly-${svc}:latest
done
```

## Step 5: Fix Compose File for Podman Compatibility

### SELinux `:Z` on ALL Bind Mounts

On SELinux-enforcing systems, every bind mount needs `:Z` (or `:z`) for
Podman to relabel the host directory. Without it, containers fail with
"Permission denied" on bind-mounted volumes (Postgres `chown`, Redis `find`,
etc.).

Bulk-fix with sed:
```bash
sed -i 's|\./data/uploads:/app/uploads$|./data/uploads:/app/uploads:Z|g; \
  s|\./data/postgres:/var/lib/postgresql/data$|./data/postgres:/var/lib/postgresql/data:Z|g; \
  s|\./data/redis:/data$|./data/redis:/data:Z|g; \
  # ... repeat for every bind mount in the file
  ' docker-compose.yml
```

Also create the data directories and set permissions:
```bash
mkdir -p data/postgres data/redis data/ollama data/uploads data/whiteboard data/whisper data/tts
chmod -R 777 data/
```

### tmpfs Options — Strip uid=/gid=

Podman doesn't support `uid=` / `gid=` in tmpfs mount options. Any compose
entry like:

```yaml
tmpfs:
  - /sandbox/run:size=512m,uid=10001,gid=10001,mode=0700
```

Fails with: `unknown mount option "uid=10001": invalid mount option`

Fix: remove `uid=` and `gid=` from the tmpfs options:
```yaml
tmpfs:
  - /sandbox/run:size=512m,mode=0700
```

### read_only: true Containers

Podman supports `read_only: true` on containers. This works fine as long as
all writable paths have explicit tmpfs mounts. No changes needed.

### internal: true Networks

Podman supports `internal: true` on networks (air-gapped network with no
internet route). Works as-is.

## Step 6: Start the Stack

```bash
export DOCKER_HOST="unix:///run/user/$(id -u)/podman/podman.sock"
~/.local/lib/docker/cli-plugins/docker-compose up -d --no-build
```

The `--no-build` flag is critical. Without it, docker-compose v2 tries to
use BuildKit which conflicts with Podman (the `buildx_buildkit_default`
container name collides across parallel builds, producing errors like:
`container create: creating container storage: the container name
"buildx_buildkit_default" is already in use`).

If a stale buildkit container exists:
```bash
podman rm -f buildx_buildkit_default
```

## Step 7: Verify

```bash
# Check all containers are up
DOCKER_HOST="unix:///run/user/$(id -u)/podman/podman.sock" \
  ~/.local/lib/docker/cli-plugins/docker-compose ps

# Test the web endpoint
curl -s -o /dev/null -w "%{http_code}" http://localhost:<port>/
curl -s -o /dev/null -w "%{http_code}" http://localhost:<port>/api/health

# Check individual container logs if something failed
podman logs <container-name> --tail 20
```

## Summary of What Breaks and Why

| Issue | Cause | Fix |
|-------|-------|-----|
| `depends_on` conditions fail | podman-compose v1.x doesn't support health conditions | Install docker-compose v2 binary, use against Podman socket |
| Image not found errors | podman-compose drops uppercase from project name → image prefix | Retag images to lowercase-hyphen format |
| BuildKit container name collision | docker-compose v2 buildkit backend conflicts with Podman | Build with podman-compose, run with `--no-build` |
| Bind mount Permission denied | SELinux blocks access to host dirs without relabeling | Add `:Z` suffix to every bind mount |
| tmpfs `invalid mount option` | Podman doesn't support `uid=`/`gid=` in tmpfs | Strip `uid=`/`gid=` from tmpfs entries |
| Service name DNS resolution fails | Podman does NOT auto-create DNS aliases from compose service names (unlike Docker). `postgres`, `redis`, `backend` etc. don't resolve. | Add `aliases: [<name>]` under each service's `networks:` block in docker-compose.yml, or use podman-compose v1.x (which handles service-name aliasing differently) |

## Post-Deploy DNS Verification

After `docker-compose up -d`, verify inter-container DNS resolution works.
Podman does NOT auto-create DNS aliases from compose service names — every
service that other containers reference by name needs an explicit `aliases:`
block.

### Check every service name resolves from the backend

```bash
for host in postgres redis searxng ollama whisper tts sandbox; do
  printf "%-12s " "$host:"
  podman exec Promptly-Backend getent hosts "$host" 2>&1 || echo "MISSING"
done
```

### Hot-fix a missing alias (no recreate)

```bash
podman network disconnect promptly Promptly-Postgres
podman network connect --alias postgres promptly Promptly-Postgres
```

Verify: `podman exec Promptly-Backend getent hosts postgres`

Note: containers using `pasta` network mode (e.g. Ollama on some setups)
cannot be hot-patched with `network disconnect/connect`. They require a
recreate or a compose file fix + `down`/`up`.

### Permanent fix

Add `aliases` to the service definition in docker-compose.yml:

```yaml
postgres:
  image: pgvector/pgvector:pg15
  container_name: Promptly-Postgres
  ...
  networks:
    promptly:
      aliases:
        - postgres
```

### After fixing DNS

1. **Restart dependent containers** — dead DB connection pools from the
   failure period persist even after DNS is fixed:
   ```bash
   podman restart Promptly-Backend Promptly-ArqWorker
   ```

2. **Reload nginx** — its upstream blocks cache IP addresses at startup:
   ```bash
   podman exec Promptly-Nginx nginx -s reload
   ```

3. **Verify recovery**:
   ```bash
   curl -s http://localhost:8087/api/health
   curl -s -X POST http://localhost:8087/api/auth/login \
     -H "Content-Type: application/json" \
     -d '{"identifier":"test@example.com","password":"wrong"}'
   # Should return HTTP 401 with "Invalid credentials" — not 500 or hang
   ```

Add to shell config:
```bash
alias dc='DOCKER_HOST="unix:///run/user/$(id -u)/podman/podman.sock" ~/.local/lib/docker/cli-plugins/docker-compose'
```

Then: `dc up -d --no-build`, `dc ps`, `dc logs -f backend`, `dc down`
