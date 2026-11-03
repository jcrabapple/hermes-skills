---
name: expose-local-service
description: >
  Run a local web service, persist it with a systemd user service, and expose it
  to the internet via a dedicated Cloudflare Tunnel with its own subdomain.
trigger: >
  Any time you need to make a locally running web app accessible from the public
  internet with a custom domain, especially when setting up new self-hosted tools.
---

# Expose a Local Web Service via Cloudflare Tunnel

## 1. Run the local service

Verify the service works on localhost first. Note the port (e.g. `8787`).

```bash
curl -s http://127.0.0.1:<PORT> | head -5
```

## 2. Create a systemd user service

### Option A: Bare process (Python, Node, binary)

```bash
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/<service>.service << 'EOF'
[Unit]
Description=<Human-readable name>
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=%h/<app-dir>
Environment=KEY=value
ExecStart=%h/<path-to-binary-or-interpreter> <cmd>
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
```

### Option B: Podman container (quadlet — preferred)

Prefer a quadlet (`~/.config/containers/systemd/<svc>.container`) over a hand-written `podman run` unit: it gets AutoUpdate, health checks, and declarative volumes. Working example (ntfy):

```ini
[Unit]
Description=ntfy push server (Podman)
After=network-online.target
Wants=network-online.target

[Container]
Image=docker.io/binwiederhier/ntfy:latest
ContainerName=ntfy
Exec=serve
PublishPort=127.0.0.1:8495:80
Volume=%h/ntfy/server.yml:/etc/ntfy/server.yml:ro,Z
Volume=%h/ntfy/data:/var/lib/ntfy:Z
AutoUpdate=registry
HealthCmd=/bin/sh -c 'wget -qO- http://localhost:80/v1/health | grep -q true || exit 1'

[Service]
Restart=on-failure

[Install]
WantedBy=default.target
EOF
```

Then `systemctl --user daemon-reload && systemctl --user start <svc>.service` (no enable; see Pitfall). The quadlet `Exec=` line must NOT repeat the image's entrypoint, only its args (`Exec=serve` for ntfy).

> Distroless/scratch images (Beszel, etc.) have no shell: do NOT add Quadlet `HealthCmd`/`HealthInterval` lines — see Pitfalls. Verify with `podman exec <container> <binary> health` plus HTTP probes instead.

### Option B-b: Binary agent with no root (Beszel pattern)

When sudo needs a password (Aurora default), install a monitoring/host agent as a **systemd user unit** instead of a system unit — host CPU/mem/disk/net/temps are still reported. Pattern: binary in `~/.local/bin`, env (ports, keys) in a `~/.config/<app>/agent.env` mode 600 file referenced with `EnvironmentFile=%h/.config/<app>/agent.env`, `Restart=on-failure`, `WantedBy=default.target`.

### Option C: Bare `podman run` unit

When the service runs in a Podman container, use a `ExecStartPre` to clean up any stale container, and `ExecStop` to gracefully stop:

```bash
cat > ~/.config/systemd/user/<service>.service << 'EOF'
[Unit]
Description=<Human-readable name> (Podman container)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStartPre=-/usr/bin/podman rm -f <container-name>
ExecStart=/usr/bin/podman run --name <container-name> \
  -p <HOST_PORT>:<CONTAINER_PORT> \
  -v <volume-name>:/path/in/container:Z \
  --restart unless-stopped \
  <image>
ExecStop=/usr/bin/podman stop -t 30 <container-name>
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF
```

> The `:Z` suffix on volume mounts is required on SELinux systems (Fedora/Aurora) to relabel the volume for container use.

```bash
systemctl --user daemon-reload
systemctl --user enable <service>.service
systemctl --user start <service>.service
systemctl --user status <service>.service --no-pager
```

> Store secrets (passwords, API keys) in an `EnvironmentFile=-%h/.app/.env` (mode 600) and reference it with `EnvironmentFile=-%h/.app/.env` in the `[Service]` section.

## 3. Create a dedicated Cloudflare Tunnel

**Do NOT reuse an existing tunnel config for a new service.** Each service gets its own tunnel to avoid route conflicts and config clobbering.

```bash
cd ~/.cloudflared

# 1. Create the tunnel
cd ~/.cloudflared
cloudflared tunnel create <tunnel-name>
# Note the Tunnel ID from the output.

# 2. Route DNS to the NEW tunnel (specify UUID explicitly)
cloudflared tunnel route dns --overwrite-dns <TUNNEL_UUID> <subdomain.yourdomain.com>

# 3. Write a dedicated config
# Do NOT edit config.yml if it already belongs to another tunnel.
cat > ~/.cloudflared/<tunnel-name>.yml << 'EOF'
tunnel: <tunnel-name>
credentials-file: /home/<user>/.cloudflared/<TUNNEL_UUID>.json

ingress:
  - hostname: <subdomain.yourdomain.com>
    service: http://127.0.0.1:<PORT>
  - service: http_status:404
EOF

# 4. Validate
cloudflared tunnel --config ~/.cloudflared/<tunnel-name>.yml ingress validate
```

> **Pitfall:** `cloudflared tunnel route dns <name> <hostname>` defaults to the tunnel whose *name* matches `<name>`. If you have multiple tunnels or reuse a generic name, it may silently route to the wrong tunnel. Always use the tunnel UUID explicitly.

## 4. Create a systemd service for the tunnel

```bash
cat > ~/.config/systemd/user/cloudflared-<service>.service << 'EOF'
[Unit]
Description=Cloudflare Tunnel for <service>
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/local/bin/cloudflared tunnel --config %h/.cloudflared/<tunnel-name>.yml run <tunnel-name>
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable cloudflared-<service>.service
systemctl --user start cloudflared-<service>.service
```

## 5. Verify end-to-end

```bash
curl -sL https://<subdomain.yourdomain.com> | head -5
systemctl --user is-active <service>.service cloudflared-<service>.service
```

The local machine's resolver can lag behind a fresh CNAME for minutes; if local curl says NXDOMAIN while cloudflared logs `Registered tunnel connection`, force the check through a Cloudflare edge IP: `curl --resolve <host>:443:104.21.96.103 https://<host>/`. Don't restart anything on a local-only NXDOMAIN.

For a fleet-wide check after any tunnel/DNS change, sweep every hostname in the ymls and interpret status codes rather than only expecting 200:

```bash
for h in $(grep -hE '^\s*-\s*hostname:' ~/.cloudflared/*.yml | awk '{print $NF}' | sort -u); do \
  printf "%-30s %s\n" $h "$(curl -sk -o /dev/null -m 10 -w '%{http_code}' https://$h/)"; done
```

Login walls (401/302) and API roots with no index page (404) are healthy. 530 = dead tunnel (see Pitfalls); 502 = connector up but backend down.

### DNS-over-HTTPS services (AdGuard Home and similar)

For a DNS resolver (or any service whose admin surface must stay private), restrict the ingress to the service path and 404 everything else, including that same hostname:

```yaml
ingress:
  - hostname: dns.<domain>
    path: ^/dns-query
    service: http://127.0.0.1:3001
  - hostname: dns.<domain>
    service: http_status:404
  - service: http_status:404
```

Verify with a real wire-format probe of the service protocol, not just a status code (DNS: `curl --doh-url https://dns.<domain>/dns-query https://example.com`), and curl the root from outside to confirm the admin UI is unreachable.

The full AdGuard Home procedure (reverse-proxy DoH mode, rootless port-53 limits, AGH API/install scripting, client config) lives in the `adguard-home` skill.

## 6. Updating Locally-Managed Services

When the service runs from a locally-cloned Git repo (e.g. `hermes-agent`, `hermes-webui`), updates follow a stash-pull-pop pattern:

```bash
cd <repo-dir>
git stash            # save local modifications
git pull             # fetch upstream changes
git stash pop        # re-apply local changes on top
```

### Handling stash pop conflicts

`git stash pop` will leave conflicts in the working tree and **not** drop the stash. Resolve, then drop manually:

```bash
# See which files conflicted
git diff --name-only --diff-filter=U

# CRITICAL: stash pop ours/theirs are REVERSED from normal merges
#   --ours   = what was pulled (UPSTREAM) ← usually what you want
#   --theirs = what was stashed (LOCAL modifications)
# This is the opposite of a normal merge where --ours = your branch.

# Resolve by taking upstream for all conflicted files:
git diff --name-only --diff-filter=U | xargs git checkout --ours
git diff --name-only --diff-filter=U | xargs git add

# If upstream DELETED a file you modified locally:
git rm <deleted-file>

# Drop the stash after resolution
git stash drop

# Reinstall and restart
pip install -e .                     # Python projects
systemctl --user restart <service>   # pick up changes
```

> **Pitfall:** In stash pop conflicts, `--ours` means upstream (what was pulled), NOT your local changes. This is the opposite of normal merge semantics. If you pick `--theirs`, you keep the stale local version and discard upstream fixes.

### Verified service locations (this system)

| Service | Repo path | Branch | Systemd unit |
|---------|-----------|--------|-------------|
| Hermes Agent | `~/.hermes/hermes-agent` | `master` | (CLI process) |
| Hermes WebUI | `~/hermes-webui` | `master` | `hermes-webui.service` |
| WebUI tunnel | — | — | `cloudflared-hermes-webui.service` |
| Webchat | — | — | `hermes-webchat.service` |
| OpenWebUI | — | — | `open-webui.service` (Podman container) |
| OpenWebUI tunnel | — | — | `cloudflared-openwebui.service` |

Full tunnel inventory (all hostnames, backends, config files): see `references/cloudflare-tunnels.md`. For a fleet-wide cloudflared binary upgrade (e.g. responding to a Cloudflare security-advisory email), follow `references/cloudflared-fleet-upgrade.md`. To audit which hostnames are publicly reachable without a login (including non-tunnel hosts on pico.sh/here.now), follow `references/exposure-audit.md`.

After updating, always restart the related systemd units:

```bash
systemctl --user restart hermes-webui.service hermes-webchat.service
systemctl --user is-active hermes-webui.service hermes-webchat.service cloudflared-hermes-webui.service
```

## Pitfalls

- **Rootless pasta SNATs the client IP to the host LAN address:** with `PublishPort=127.0.0.1:<host>:<container>`, the backend sees every request as coming from the host's LAN IP, so `X-Forwarded-For` is ignored unless the backend is told to trust that address, and all external clients share one rate-limit bucket and one stats bucket. Check what the app actually logged for a real external request rather than assuming the forwarded IP arrived.
- **Cloudflare bot protection can 403 UA-less clients:** python-urllib and empty User-Agent requests intermittently got a 403 HTML page from the edge while curl/okhttp/app UAs passed. Test several UAs before declaring an endpoint usable, and if a client is blocked, add a WAF skip for that hostname/path or disable Bot Fight Mode for the zone.
- **Quadlet `HealthCmd` needs `/bin/sh`:** it generates a `CMD-SHELL` health check. Distroless/scratch images such as Beszel have no shell, so the container stays falsely `unhealthy` even when `podman exec <svc> /binary health` succeeds. Omit the Quadlet health directives for these images (or use an image with a shell), and verify the app with `podman exec` plus HTTP probes instead.
- **Quadlet cap-drop ALL breaks images that drop privileges:** images whose entrypoint setuid's to a non-root user (e.g. `mauriceboe/trek` -> `node`) fail with `error: failed switching to 'node': operation not permitted` if you `--cap-drop=ALL`. Add back `--cap-add=CHOWN --cap-add=SETUID --cap-add=SETGID` (same caps the upstream docker-compose grants). Pair with `UserNS=keep-id` so the container user's uid maps to the host user and mounted volumes are writable.
- **Quadlet-generated units can't be `systemctl --user enable`d:** podman quadlets (`~/.config/containers/systemd/*.container`) generate transient units; `enable` refuses with "transient or generated". Boot persistence is automatic: the generator honors the `[Install]` section in the `.container` file and creates the `default.target.wants` symlink under `/run/user/<uid>/systemd/generator/`. Verify with `ls /run/user/$(id -u)/systemd/generator/default.target.wants/`. Only the hand-written `cloudflared-<svc>.service` unit needs an explicit `enable`.
- **Infisical secrets on this host:** the `infisical` CLI has no login session and the INFISICAL_CLIENT_ID/SECRET identity is not a member of the main project (reads 404/empty). Two working paths: `eval "$(infisical-env 2>/dev/null)"` (exports CLOUDFLARE_API_TOKEN etc.), or `INFISICAL_TOKEN=$(cat ~/.cache/infisical/token) infisical run --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev --silent -- <cmd>`. Never echo values; print only prefixes/lengths.

- **nvm/pyenv/volta runtime not in PATH:** systemd doesn't load shell profiles, so `#!/usr/bin/env node` shebangs fail with status 127. If the service crash-loops, add `Environment="PATH=<nvm-or-pyenv-bin>:..."` to the service file. See `systemd-service-crash-loop-fix` skill for diagnosis.
- **Podman pasta IPv6 bug:** Podman's rootless networking (pasta) only binds IPv4. `cloudflared` resolves `localhost` to `::1` (IPv6) by default, causing 502 "connection reset by peer" errors. **Always use `http://127.0.0.1:<PORT>` in cloudflared ingress configs**, never `http://localhost:<PORT>`. This affects all Podman-backed services.
- **Python http.server:** Returns HTTP 501 for HEAD requests. Use `curl -sL` (follow redirects) instead of `curl -I` when testing.
- **Config flag placement:** Must be `cloudflared tunnel --config FILE run TUNNEL`, not `cloudflared tunnel run --config ...`.
- **Separate tunnels per service:** Avoid adding new ingress rules to an existing tunnel's config unless you are certain the DNS CNAMEs point to that same tunnel. Creating a new tunnel per service is cleaner and prevents accidental routing to the wrong backend.
- **Dashboard-managed (remote) tunnels silently ignore local config.yml:** If a tunnel was created/configured via the Cloudflare Zero Trust dashboard (not CLI-only), the remote config is pushed to the connector on every heartbeat. Editing the local `config.yml` has ZERO effect — the remote config overwrites it within seconds. Check the cloudflared logs for `"Updated to new configuration"` — if the JSON in that log line doesn't match your local file, the tunnel is remote-managed. Three fix options: (a) manage the tunnel entirely from the dashboard (add hostnames there), (b) create a NEW tunnel managed purely from CLI config, (c) **use the Cloudflare API to programmatically add ingress rules to the remote config** — see `references/cloudflare-api-tunnel-config.md` for the full workflow (extract account ID + API token from cert.pem, PUT to `/accounts/{id}/cfd_tunnel/{id}/configurations`, tunnel picks up the new config automatically without a restart). Option (c) is the fastest when you already control the tunnel and just need to add a hostname.
- **DNS "already configured" doesn't mean "correctly configured":** `cloudflared tunnel route dns` may report `already configured to route to your tunnel` even when the existing CNAME points to a DIFFERENT tunnel UUID. The `--overwrite-dns` flag doesn't reliably fix this. Verify with `dig CNAME <subdomain>` or check the DNS record in the Cloudflare dashboard. If the CNAME points to the wrong tunnel, delete it manually in the dashboard and re-run the route command.
- **Name-based tunnel commands resolve against a config file, not against the tunnel of the same name:** `cloudflared tunnel route/info <name>` binds to whichever tunnel the effective config names, so a name can silently operate on the wrong tunnel (a `tunnel info` on three different names once returned the same ID). Always use the tunnel UUID with an explicit config: `cloudflared tunnel --config ~/.cloudflared/<svc>.yml route dns --overwrite-dns <UUID> <hostname>`; for account-level ops (`tunnel info/delete/list`) pass `--config /dev/null` and the UUID. Read the tunnelID in the command's log line to confirm what it actually touched.
- **There is no default `~/.cloudflared/config.yml` on this host.** Every tunnel has its own `<svc>.yml`; never recreate a shared config.yml — it becomes the silent fallback for any name-based command.
- **`route dns --overwrite-dns` may refuse to repoint an existing CNAME.** PATCH the record via the CF API instead (see the Infisical pitfall for the token), then verify the record's `content` = `<UUID>.cfargotunnel.com`.
- **`tunnel delete` removes the local credentials JSON itself.** Archive the yml/unit first if you want a record; don't expect the json to still be there.
- **Retiring a tunnel: first list every DNS record whose content contains its UUID.** Records left pointing at a dead tunnel surface as HTTP 530 on every client hostname until repointed; this burned three hostnames once. After retiring, sweep all live hostnames (grep `hostname:` from the remaining ymls and curl each) to catch stragglers.
- **A 530 from Cloudflare means the CNAME targets a tunnel with no live connector.** Check the DNS record's target UUID against `cloudflared tunnel list` before debugging the backend.
- **Isolated public-health timeouts can be QUIC path flapping, not a dead backend.** If the local health check stays 200 and `cloudflared` logs `timeout: no recent network activity` followed by a quick reconnect, add `protocol: http2` to that tunnel's dedicated YAML, validate it, and restart the tunnel; confirm the registration log says `protocol=http2`. Health watchdogs should also retry a failed public probe and require two consecutive failed runs before alerting, otherwise one blip produces an alarm/recovery pair.
- **YAML validation after sed/awk edits:** If you edit a YAML config with sed and accidentally leave duplicate keys (e.g., two `service:` lines), cloudflared will fail with `mapping key "service" already defined`. After any sed edit on YAML, validate: `cloudflared tunnel --config <file> ingress validate`.
- **`localhost` resolves to IPv6 `[::1]`, causing 502 errors:** Podman's rootless networking (pasta) and some other local servers only bind IPv4 (`127.0.0.1`). But `cloudflared` resolves `localhost` to `[::1]` (IPv6) first, causing connection reset / EOF errors and HTTP 502 on the public URL. **Always use `http://127.0.0.1:<PORT>` in cloudflared ingress configs, never `http://localhost:<PORT>`.** If you see `read tcp [::1]:xxxxx->[::1]:<PORT>: read: connection reset by peer` in cloudflared logs, this is the cause.
- **Podman container first-boot delays:** Containerized apps (e.g. OpenWebUI) may take 3-5 minutes on first start for DB migrations, embedding model downloads, etc. The port may be OPEN (pasta process listening) but the app not yet accepting connections. Don't panic — check `podman logs` for progress. Use `podman exec <container> curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:<internal_port>/` to test if the app is actually up inside the container vs. just the port forwarding layer.
- **hermes-webui HTTP 409 `agent_runtime_stale` after `hermes update`:** The WebUI holds the old agent runtime in memory; every request returns `{"error": "Hermes Agent was updated while Hermes WebUI was running...", "type": "agent_runtime_stale", "retryable": true}` (surfaces in the Hermex app as "Could Not Load Messages"). Fix: `systemctl --user restart hermes-webui.service` (and `hermes-webchat.service`). The gateway auto-restarts on update but the WebUI does not, so this hits after every update until restarted.
