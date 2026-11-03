---
name: podman-helper
description: Podman container management — start, stop, create, remove, inspect, and monitor containers on immutable Linux systems
category: devops
version: 1.0.0
tags: [podman, containers, devops, infrastructure]
---

# Podman Helper Skill

Manage Podman containers on immutable Linux systems (Fedora Silverblue, CoreOS, etc.) using rootless containers.

## When to Use

- Starting/stopping existing containers
- Creating new containers with proper podman syntax
- Monitoring container health and logs
- Debugging container issues
- Cleaning up unused containers/images

## Commands

### List Containers
```bash
podman ps              # Running containers
podman ps -a           # All containers (including stopped)
podman ps --format "{{.Names}}\t{{.Status}}\t{{.Ports}}"
```

### Start/Stop/Restart
```bash
podman start <container_name>
podman stop <container_name>    # Graceful shutdown (SIGTERM)
podman stop -t 0 <name>         # Force immediate stop
podman restart <container_name>
podman pause <container_name>
podman unpause <container_name>
```

### Remove Containers
```bash
podman rm <container_name>           # Remove stopped container
podman rm -f <container_name>        # Force remove running container
podman rm $(podman ps -q -f status=exited)  # Bulk cleanup
```

### Create & Run Containers
```bash
podman run -d --name <name> [OPTIONS] <image> [COMMAND]

Common options:
  -d, --detach          Run in background
  --name <name>         Assign container name
  -p <host>:<container> Publish port (e.g., -p 8080:80)
  -v <host>:<container> Bind mount volume
  -e KEY=value          Set environment variable
  --env-file <file>     Load env from file
  --network <network>   Connect to network (host, bridge, none)
  --restart=policy      Restart policy (no, on-failure, always, unless-stopped)
  --memory=<limit>      Memory limit (e.g., 512m, 2g)
  --cpus=<limit>        CPU limit (e.g., 1.5)
  --health-cmd=<cmd>    Health check command
  --health-interval=<s> Health check interval
```

### View Logs
```bash
podman logs <container_name>           # All logs
podman logs -f <container_name>        # Follow (tail -f)
podman logs --tail 100 <name>          # Last 100 lines
podman logs -t <name>                  # With timestamps
```

### Inspect & Debug
```bash
podman inspect <container_name>        # Full JSON inspection
podman inspect --format '{{.State.Status}}' <name>
podman inspect --format '{{.NetworkSettings.IPAddress}}' <name>
podman top <container_name>            # Running processes
podman stat <container_name>           # Resource usage (CPU, memory)
podman exec -it <name> <command>       # Execute command in container
podman exec -it <name> bash            # Interactive shell
```

### Container Health
```bash
podman healthcheck run <container_name>    # Run health check manually
podman inspect --format '{{.State.Health.Status}}' <name>
```

### Images
```bash
podman images              # List images
podman pull <image>        # Pull new image
podman rmi <image>         # Remove image
podman rmi -a              # Remove all unused images
podman prune images        # Remove dangling images
```

### Networks
```bash
podman network ls          # List networks
podman network inspect <network>
podman network create <name>
podman network rm <name>
```

### Volumes
```bash
podman volume ls           # List volumes
podman volume inspect <name>
podman volume create <name>
podman volume rm <name>
podman volume prune        # Remove unused volumes
```

### System Cleanup
```bash
podman system prune        # Remove stopped containers, unused networks, dangling images
podman system prune -a     # Also remove unused images (not just dangling)
podman system prune --volumes  # Include volumes
```

### Service Integration (for immutable systems)

Generated systemd services (from `podman generate systemd`) are stored in:
- User services: `~/.config/systemd/user/container-<name>.service`
- Check existing: `ls ~/.config/systemd/user/ | grep container`

```bash
# Generate user systemd service unit
podman generate systemd --name <container_name> > <container_name>.service
# Move to user systemd directory
mv <container_name>.service ~/.config/systemd/user/
# Reload and enable
systemctl --user daemon-reload
systemctl --user enable --now <container_name>
```

#### Modifying Existing Container Services

To change ports or other settings in an existing generated service:

1. **Edit the service file** directly (e.g., `~/.config/systemd/user/container-dynacat.service`)
2. **Find the port mapping** in the `ExecStart` line: `-p 8080:8080`
3. **Change host port** to avoid conflicts: `-p 8081:8080`
4. **Reload and restart**:
   ```bash
   systemctl --user daemon-reload
   systemctl --user restart container-<name>.service
   ```

#### Troubleshooting Port Conflicts

When a container fails to start due to port already in use:

1. **Check what's using the port**:
   ```bash
   ss -tlnp | grep <port>
   # or
   lsof -i :<port>
   ```

2. **Find conflicting services**:
   ```bash
   grep -r "<port>" ~/.config/systemd/user/
   ```

3. **Resolution options**:
   - Change the container's host port (e.g., 8080 → 8081)
   - Stop the conflicting service if not needed
   - Use `--network=host` if appropriate (less common)

4. **Verify after fix**:
   ```bash
   systemctl --user status container-<name>
   ss -tlnp | grep <new_port>
   ```

### Docker Compose on Podman (SELinux Systems)

> **See `references/docker-compose-v2-on-podman.md` for the full step-by-step
> adaptation workflow** — installing Docker Compose v2 binary, building with
> podman-compose then running with docker-compose v2, image tag remapping,
> SELinux `:Z` on all bind mounts, and tmpfs option stripping.
>
> **SUB/WAVE-specific note:** The SUB/WAVE project (perminder-klair/subwave) uses `depends_on: service_healthy` and a `docker-socket-proxy` for container metrics. `podman-compose` may not fully support these health-check dependencies or the Docker socket integration. It is highly recommended to install the official `docker compose` v2 binary and configure it to use your user's Podman socket (`unix:///run/user/$(id -u)/podman/podman.sock`) as detailed in `references/docker-compose-v2-on-podman.md` rather than relying on `podman-compose`.

#### podman-compose vs Docker Compose v2 — When to Use Which

The `podman-compose` Python script (v1.x) **does not support** Docker Compose
v2's `depends_on` with `condition: service_healthy` / `service_started`.
Containers fail with "not a valid container, cannot be used as a dependency"
errors. When a compose file uses health-conditioned dependencies, install the
real Docker Compose v2 binary and point it at the Podman socket:

```bash
# Install Docker Compose v2 binary (one-time)
mkdir -p ~/.local/lib/docker/cli-plugins
curl -fsSL "https://github.com/docker/compose/releases/download/v2.29.2/docker-compose-linux-$(uname -m)" \
  -o ~/.local/lib/docker/cli-plugins/docker-compose
chmod +x ~/.local/lib/docker/cli-plugins/docker-compose

# Use it against the Podman socket
export DOCKER_HOST="unix:///run/user/$(id -u)/podman/podman.sock"
~/.local/lib/docker/cli-plugins/docker-compose up -d
```

Key differences when using docker-compose v2 on Podman:

1. **Build with `podman-compose build`** (or `podman build`), then run with
   **`docker-compose up -d --no-build`**. The `--no-build` is critical:
   docker-compose v2's BuildKit backend conflicts with Podman's container
   storage (`buildx_buildkit_default` name collision on parallel builds).

2. **Image naming mismatch** — `podman-compose build` derives image prefixes
   from the compose project name but drops uppercase chars (project "Promptly"
   → images `romptly_backend`). Docker Compose v2 expects lowercase
   hyphen-separated names (`promptly-backend`). Retag after building:
   ```bash
   for svc in backend frontend worker; do
     podman tag localhost/romptly_${svc}:latest localhost/promptly-${svc}:latest
   done
   ```

3. **tmpfs options** — Podman doesn't support `uid=` / `gid=` in tmpfs mount
   options. Compose entries like `/sandbox/run:size=512m,uid=10001,gid=10001,mode=0700`
   fail with `invalid mount option`. Strip `uid=` / `gid=`.

4. **SELinux `:Z` on ALL bind mounts** — not just data dirs. Use sed to
   bulk-append `:Z` to every bind-mount line in the compose file.

### Short-Name Resolution

Podman enforces short-name resolution by default. Dockerfiles using `FROM oven/bun:latest` will break.

**Fix**: Always prefix commands:
```bash
CONTAINERS_SHORT_NAME_MODE=permissive podman-compose up --build -d
```

### SELinux Bind Mount Labels

On SELinux-enforcing systems (Fedora, Aurora, RHEL), bind mounts are blocked unless relabeled. Add `:z` to all bind mounts:
```yaml
volumes:
  - ./config/app.yaml:/app/config.yaml:z        # bind mount — needs :z
  - pg_data:/var/lib/postgresql                   # named volume — no :z needed
```

### PostgreSQL 18+ Volume Path

Postgres 18 changed its data directory layout:
```yaml
# Wrong (Postgres 17 and earlier):
volumes:
  - pg_data:/var/lib/postgresql/data

# Correct (Postgres 18+):
volumes:
  - pg_data:/var/lib/postgresql
```

### Full Deployment Pattern

```bash
export CONTAINERS_SHORT_NAME_MODE=permissive
podman pull docker.io/library/postgres:18-alpine
podman pull docker.io/library/nginx:alpine
cd deploy/
CONTAINERS_SHORT_NAME_MODE=permissive podman-compose up --build -d
```

### Pitfalls
1. Always prefix podman-compose commands with `CONTAINERS_SHORT_NAME_MODE=permissive`
2. Don't mix podman-compose and podman commands on the same stack
3. Named volumes survive `down` — use `down -v` to wipe
4. `--force-recreate` is broken — always use `down` + `up` instead

## Quadlet (Declarative Container Config - Fedora 41+)
Create `/etc/containers/systemd/<name>.container`:
```ini
[Unit]
Description=My Container

[Container]
Image=docker.io/library/nginx:latest
ContainerName=nginx
PublishPort=8080:80
Volume=/var/lib/nginx:/usr/share/nginx/html:Z
Environment=NGINX_HOST=example.com

[Service]
Restart=always
```

## Rootless Considerations

On immutable systems, you're likely running rootless:
- Ports below 1024 require `net.ipv4.ip_unprivileged_port_start=0` or use higher ports
- Home directory volumes work without special permissions
- Use `--userns=keep-id` to preserve UID/GID mapping for bind mounts
- Systemd integration works via user services: `systemctl --user`

## Common Patterns

### Hermes Gateway Container
```bash
podman run -d --name hermes-gateway \
  --restart=unless-stopped \
  -p 8501:8501 \
  -v ~/.hermes:/home/user/.hermes:Z \
  -e HERMES_HOME=/home/user/.hermes \
  hermes-agent:latest
```

### Database with Persistent Volume
```bash
podman run -d --name postgres \
  -e POSTGRES_PASSWORD=secret \
  -v postgres_data:/var/lib/postgresql/data \
  -p 5432:5432 \
  docker.io/library/postgres:16
```

### Health Check Example
```bash
podman run -d --name webapp \
  --health-cmd="curl -f http://localhost:8080/health || exit 1" \
  --health-interval=30s \
  --health-retries=3 \
  myapp:latest
```

## Updating Containers (Pull → Compare → Recreate)

When a container uses a pinned tag (e.g., `:latest`, `:main`, `:pg15`), a fresh
pull may bring a newer image. The workflow:

### 1. Pull fresh images and compare IDs

```bash
# Pull all relevant images first
podman pull <image>:<tag>

# Compare running vs freshly pulled image IDs
podman inspect <container> --format '{{.Image}}'     # running
podman image inspect <image>:<tag> --format '{{.Id}}'  # pulled
```

If IDs differ, the container is stale. IDs match → already up to date, skip.

### 2. Inspect the running container's full config BEFORE removing it

```bash
podman inspect <container> --format '
Mounts: {{range .Mounts}}{{.Source}}:{{.Destination}}:{{.Type}} {{end}}
Ports:  {{range $p := .NetworkSettings.Ports}}{{range $p}}Host:{{.HostPort}}->{{end}}{{$p}} {{end}}
Env:    {{.Config.Env}}
Networks: {{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}'
```

Capture EVERYTHING: mounts, ports, env vars, network, health checks. The old
container is your only source of truth — once removed, there's no going back.

### 3. Stop, remove, recreate

```bash
podman stop <container>
podman rm <container>
podman run -d --name <container> [ALL_SAME_FLAGS] <image>:<tag>
```

Preserve the exact name, ports, mounts, env vars, network, and health checks.

### 4. Verify

```bash
podman ps --filter name=<container> --format '{{.Names}} {{.Status}}'
curl -s http://localhost:<port>/<health-endpoint>  # if applicable
```

### Pitfalls specific to updates

- **SELinux `:Z` regression**: An image that worked fine before may fail after
  a pull because the newer image ships with different directory permissions or
  volume paths. If `mkdir` or `touch` inside a mounted volume fails with
  "Permission denied" despite correct host permissions (e.g., host dir is 777),
  add `:Z` to the mount: `-v /host/path:/container/path:Z`. This is especially
  common with images that write to `/root/` (e.g., Ollama). The old image may
  have worked without `:Z` but the new one won't — always test with `:Z` if
  write access fails. See `references/selinux-z-regression.md`.
- **Postgres/pgvector**: When updating database containers, the data volume
  is the only thing you can't recreate — preserve the exact same `-v` mapping
  and `PGDATA` env var. Stop dependent services first if they hold open
  connections.
- **Dependent stacks**: If other containers connect to the one being updated,
  they'll reconnect on their own after a brief outage. No need to restart the
  whole stack for a single-container update — but verify all services recover.
- **Never skip the config inspection step**. Guessing ports or env vars from
  memory will bite you. Always `podman inspect` before `podman rm`.

## Related Skills

- **podman-compose-deploy** — For deploying Docker Compose stacks on Podman. Covers short-name resolution, SELinux `:z` labels, Postgres 18 volume changes, and compose-specific pitfalls.

## Pitfalls

1. **Container name conflicts**: Podman won't let you create a container with an existing name. Remove first: `podman rm <name>`
2. **Znotty terminal in exec**: Always use `-it` for interactive shells
3. **Rootless port binding**: Can't bind ports <1024 without sysctl adjustment
4. **SELinux denials**: Use `:Z` or `:z` suffix on volumes for SELinux relabeling
5. **Systemd user session**: Must enable linger for user services: `loginctl enable-linger $USER`
6. **Quadlet location**: System-wide in `/etc/containers/systemd/`, user-level in `~/.config/containers/systemd/`
7. **Rootless port forwarding silent failure**: `podman ps` and `podman port` show port mappings, but `ss -tlnp` reveals nothing is actually bound on the host. The `rootlessport` process can fail silently. **Diagnosis**: curl the host port → connection refused; `podman exec <name> curl http://127.0.0.1:<port>/health` → works. **Fix**: restart the container, or recreate with `--network host` if appropriate. Check for `rootlessport` in `ss -tlnp` output — if missing, port forwarding is broken.
8. **Assuming container runtime**: Don't assume a process listening on a port is a Podman/Docker container just because the user calls it a 'container.' Always run `ss -tlnp | grep <port>` (or `lsof -i :<port>`) first to identify the actual process type (Python venv, binary, systemd service, container) before choosing stop/removal commands.
9. **Missing DNS aliases on Podman networks**: Unlike Docker, Podman does NOT auto-create DNS aliases from compose service names. A container named `Promptly-Postgres` on the `promptly` network won't resolve `postgres` unless an explicit `--network-alias postgres` or compose `aliases: [postgres]` is set. **Symptoms**: backend logs show `socket.gaierror: [Errno -2] Name or service not known` when connecting to another service by its compose service name; health check goes unhealthy. **Diagnosis**: `podman inspect <container> --format '{{json .NetworkSettings.Networks.<network>.Aliases}}'` — if only the container ID hex appears, the alias is missing. `podman exec <container> getent hosts <expected-hostname>` returns nothing. **Hot fix** (in-place, no recreate): `podman network disconnect <network> <container> && podman network connect --alias <service-name> <network> <container>`. **Permanent fix**: add `aliases: [<service-name>]` under the service's `networks:` block in docker-compose.yml. See `references/docker-compose-v2-on-podman.md` for the compose-specific workflow. After fixing DNS, restart affected containers (`podman restart <backend>`) to flush dead DB connection pools, then reload nginx if it uses upstream blocks that cache IPs (`podman exec <nginx> nginx -s reload`).
10. **Host-networking port conflict with localhost-bound host processes**: A container using `--network host` that binds `0.0.0.0:<port>` will fail with "address already in use" if any host process is already bound to `127.0.0.1:<port>`. Linux treats the wildcard bind as conflicting with the more specific localhost bind — even though they're technically different addresses. **Symptoms**: container exits with code 1, logs show `[Errno 98] error while attempting to bind on address ('0.0.0.0', <port>)`. `ss -tlnp | grep <port>` shows a host process (not a container) on `127.0.0.1:<port>` but no container on `0.0.0.0:<port>`. **Fix**: either stop the host process (`systemctl --user stop <service>`) to free the port, or switch the container to bridge networking with an explicit `-p <host_port>:<container_port>` mapping.

## Verification

After creating/starting a container:
```bash
podman ps --filter name=<container_name>
podman logs --tail 20 <container_name>
podman inspect --format '{{.State.Running}}' <container_name>  # Should be 'true'
```

## Integration with Hermes Agent

Use this skill when:
- Managing containers on your immutable Linux host
- Debugging container startup failures
- Setting up new services via podman
- Cleaning up unused resources
- Generating systemd units for service integration

For complex multi-container setups, consider delegating to a subagent with this skill loaded.

## Known host issue: pasta "Couldn't open flow specific socket: Address already in use"

On aurora, rootless pasta gives every container netns the SAME ephemeral range as the
host (32768-60999). cloudflared runs ~19 tunnels whose QUIC edge sockets bind wildcard
`*:PORT` in that range. When a container allocates a UDP source port that a cloudflared
socket already holds, pasta cannot bind the host-side flow socket, drops the datagram
(journal: `Flow N (UDP flow): Couldn't open flow specific socket` + `Dropping datagram
with no flow TAP <hostIP>:<port> -> 169.254.1.1:53`), and aardvark-dns logs
`dns request got empty response` 1-2s later. Steady state was ~28 drops/hour; clients
retry so impact is sporadic DNS latency, not outage.

Fix (applied 2026-11-01): shift every container netns to a disjoint range
(`10240 30239`). Topology traps discovered during the fix, all of which bite:
- pasta PROCESSES run in the HOST netns; `nsenter -t <pasta-pid> -n` enters the
  host, not the guest. Do not use pasta pids to reach guest netns's.
- netns files under /run/user/1000/netns and
  /run/user/1000/containers/networks/rootless-netns do NOT stat to matching
  /proc/*/ns/net inodes; inode matching finds nothing.
- Root CANNOT setns into a rootless-owned netns directly (`Operation not
  permitted`); enter the owning user namespace first:
  `nsenter -t <pid-running-in-the-netns> -U -n sysctl ...`
- Working sweep: `lsns -t net -n --output NS,PID`, skip the init net (compare
  readlink /proc/1/ns/net), nsenter -U -n each example pid. This skill ships the
  sweep as `scripts/podman-netns-portrange.sh` — install it to
  /usr/local/sbin with a NOPASSWD sudoers entry scoped to the exact script path
  (`jason ALL=(root) NOPASSWD: /usr/local/sbin/<script>`; a directory or
  wildcard grant is rejected on principle) plus a user
  podman-netns-portrange.{service,timer} firing every minute, because netns are
  recreated on every container restart and the guard must outlive the session.
- Verify the sweep by reading the range INSIDE each container:
  `podman exec <c> cat /proc/sys/net/ipv4/ip_local_port_range` (expect
  `10240 30239`) and by allocating a fresh UDP socket in a container to confirm
  the source port. SKIP `--network host` containers — they share the host netns
  and must keep the host range (`podman inspect <c> --format
  '{{.HostConfig.NetworkMode}}'` first).
- Silent-failure trap: guard scripts must be loudly verified on first install.
  An old `lsns` rejects `--no-headings` (wants `-n`/`--noheading`), and the
  sweep's `|| true` swallowed the parse error so it reported success while doing
  nothing. Run the sweep once with the error channel visible, then confirm one
  guest range before trusting the timer.
Persistence: /usr/local/sbin/podman-netns-portrange.sh + sudoers NOPASSWD entry +
user units podman-netns-portrange.{service,timer} (re-applies every minute; netns
are recreated on container restart). Sudo timestamps do NOT persist across Hermes
terminal calls: batch every nsenter into a single `sudo sh -c`.

**The sudo approval gate times out, and it eats the install step.** On 2026-11-01 two
separate `sudo` install attempts in this same fix both ended in "approval gate timed out"
(the gate asks for confirmation and expires while nobody is at the keyboard), so the
persistence layer was never installed in that session even though the live fix worked.
Plan for it: stage the script with `write_file`, verify it with a non-root dry run, and
hand Jason the exact one-line install command to paste — or run it under `systemd-run
--user` if the profile has passwordless privileges already scoped to that path. Do not
burn turns retrying `sudo`; each retry costs the same timeout.
