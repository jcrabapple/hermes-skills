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

### Option B: Podman container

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

Full tunnel inventory (all hostnames, backends, config files): see `references/cloudflare-tunnels.md`.
| OpenWebUI | — | — | `open-webui.service` (Podman container) |
| OpenWebUI tunnel | — | — | `cloudflared-openwebui.service` |

After updating, always restart the related systemd units:

```bash
systemctl --user restart hermes-webui.service hermes-webchat.service
systemctl --user is-active hermes-webui.service hermes-webchat.service cloudflared-hermes-webui.service
```

## Pitfalls

- **nvm/pyenv/volta runtime not in PATH:** systemd doesn't load shell profiles, so `#!/usr/bin/env node` shebangs fail with status 127. If the service crash-loops, add `Environment="PATH=<nvm-or-pyenv-bin>:..."` to the service file. See `systemd-service-crash-loop-fix` skill for diagnosis.
- **Podman pasta IPv6 bug:** Podman's rootless networking (pasta) only binds IPv4. `cloudflared` resolves `localhost` to `::1` (IPv6) by default, causing 502 "connection reset by peer" errors. **Always use `http://127.0.0.1:<PORT>` in cloudflared ingress configs**, never `http://localhost:<PORT>`. This affects all Podman-backed services.
- **Python http.server:** Returns HTTP 501 for HEAD requests. Use `curl -sL` (follow redirects) instead of `curl -I` when testing.
- **Config flag placement:** Must be `cloudflared tunnel --config FILE run TUNNEL`, not `cloudflared tunnel run --config ...`.
- **Separate tunnels per service:** Avoid adding new ingress rules to an existing tunnel's config unless you are certain the DNS CNAMEs point to that same tunnel. Creating a new tunnel per service is cleaner and prevents accidental routing to the wrong backend.
- **Dashboard-managed (remote) tunnels silently ignore local config.yml:** If a tunnel was created/configured via the Cloudflare Zero Trust dashboard (not CLI-only), the remote config is pushed to the connector on every heartbeat. Editing the local `config.yml` has ZERO effect — the remote config overwrites it within seconds. Check the cloudflared logs for `"Updated to new configuration"` — if the JSON in that log line doesn't match your local file, the tunnel is remote-managed. Three fix options: (a) manage the tunnel entirely from the dashboard (add hostnames there), (b) create a NEW tunnel managed purely from CLI config, (c) **use the Cloudflare API to programmatically add ingress rules to the remote config** — see `references/cloudflare-api-tunnel-config.md` for the full workflow (extract account ID + API token from cert.pem, PUT to `/accounts/{id}/cfd_tunnel/{id}/configurations`, tunnel picks up the new config automatically without a restart). Option (c) is the fastest when you already control the tunnel and just need to add a hostname.
- **DNS "already configured" doesn't mean "correctly configured":** `cloudflared tunnel route dns` may report `already configured to route to your tunnel` even when the existing CNAME points to a DIFFERENT tunnel UUID. The `--overwrite-dns` flag doesn't reliably fix this. Verify with `dig CNAME <subdomain>` or check the DNS record in the Cloudflare dashboard. If the CNAME points to the wrong tunnel, delete it manually in the dashboard and re-run the route command.
- **YAML validation after sed/awk edits:** If you edit a YAML config with sed and accidentally leave duplicate keys (e.g., two `service:` lines), cloudflared will fail with `mapping key "service" already defined`. After any sed edit on YAML, validate: `cloudflared tunnel --config <file> ingress validate`.
- **`localhost` resolves to IPv6 `[::1]`, causing 502 errors:** Podman's rootless networking (pasta) and some other local servers only bind IPv4 (`127.0.0.1`). But `cloudflared` resolves `localhost` to `[::1]` (IPv6) first, causing connection reset / EOF errors and HTTP 502 on the public URL. **Always use `http://127.0.0.1:<PORT>` in cloudflared ingress configs, never `http://localhost:<PORT>`.** If you see `read tcp [::1]:xxxxx->[::1]:<PORT>: read: connection reset by peer` in cloudflared logs, this is the cause.
- **Podman container first-boot delays:** Containerized apps (e.g. OpenWebUI) may take 3-5 minutes on first start for DB migrations, embedding model downloads, etc. The port may be OPEN (pasta process listening) but the app not yet accepting connections. Don't panic — check `podman logs` for progress. Use `podman exec <container> curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:<internal_port>/` to test if the app is actually up inside the container vs. just the port forwarding layer.
- **hermes-webui HTTP 409 `agent_runtime_stale` after `hermes update`:** The WebUI holds the old agent runtime in memory; every request returns `{"error": "Hermes Agent was updated while Hermes WebUI was running...", "type": "agent_runtime_stale", "retryable": true}` (surfaces in the Hermex app as "Could Not Load Messages"). Fix: `systemctl --user restart hermes-webui.service` (and `hermes-webchat.service`). The gateway auto-restarts on update but the WebUI does not, so this hits after every update until restarted.
