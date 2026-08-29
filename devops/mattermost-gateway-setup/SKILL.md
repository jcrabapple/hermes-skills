---
name: mattermost-gateway-setup
description: Use when setting up Mattermost gateway or server.
category: devops
version: 1.0.0
tags: [mattermost, gateway, podman, devops, cloudflare-tunnel]
---

# Mattermost Gateway & Self-Hosting Guide

Complete guide for deploying a self-hosted Mattermost server, exposing it via Cloudflare Tunnels, creating bot integration tokens, and configuring the Hermes Agent Mattermost gateway.

## 1. Deployment Architecture (Podman & Systemd)

On immutable Linux (Aurora / Fedora Silverblue), Mattermost is best run via rootless Podman containers supervised by systemd user units.

### Container & Service Layout

1. **Database**: PostgreSQL 16+ container (`mattermost-postgres.service`)
2. **App**: Mattermost Team Edition container (`mattermost.service`)
3. **Tunnel**: Dedicated Cloudflare Tunnel service (`cloudflared-mattermost.service`)

### Environment & Credential Management

Store database and service credentials in secure environment files (`mode 600`), e.g., `%h/.config/mattermost/mattermost.env` and `postgres.env`.

```ini
# mattermost.env
MM_SQLSETTINGS_DRIVERNAME=postgres
MM_SQLSETTINGS_DATASOURCE=postgres://mmuser:PASSWORD@127.0.0.1:5432/mattermost?sslmode=disable
MM_SERVICESETTINGS_SITEURL=https://mattermost.example.com
```

### Podman Quadlet / Systemd Unit Conflicts (CRITICAL)

If systemd Quadlets or user units (`~/.config/containers/systemd/` or `~/.config/systemd/user/`) are already configured for Mattermost, systemd will automatically restart the containers on failure or boot.

> **Pitfall:** Do NOT run `podman-compose` or `docker compose` alongside systemd/Quadlet units. The competing container managers will fight over container names and ports, resulting in 10-second crash loops. Always check existing systemd units first:
> ```bash
> systemctl --user list-units "*mattermost*"
> ```

---

## 2. Server Configuration & Bot Enablement

Before Hermes can connect, enable Bot Accounts and Personal Access Tokens on the Mattermost instance.

### System Settings via CLI / API

```bash
# Enable bot account creation & access tokens via mmctl local mode or API
podman exec mattermost mmctl --local config set ServiceSettings.EnableBotAccountCreation true
podman exec mattermost mmctl --local config set ServiceSettings.EnableUserAccessTokens true
```

### Creating Bot Account & Token via REST API

When `mmctl --local` is restricted, use the REST API (`/api/v4`):

```python
import json, urllib.request

base = "http://localhost:8065/api/v4"

# 1. Login as Admin
req = urllib.request.Request(f"{base}/users/login",
    data=json.dumps({"login_id": "admin_user", "password": "admin_password"}).encode(),
    headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req) as r:
    token = r.headers.get("Token")
    admin_id = json.loads(r.read())["id"]

# 2. Create Bot Account
req = urllib.request.Request(f"{base}/bots",
    data=json.dumps({"username": "hermes", "display_name": "Hermes Agent"}).encode(),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
with urllib.request.urlopen(req) as r:
    bot = json.loads(r.read())

# 3. Create Personal Access Token for Bot
req = urllib.request.Request(f"{base}/users/{bot['user_id']}/tokens",
    data=json.dumps({"description": "Hermes Gateway Token"}).encode(),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
with urllib.request.urlopen(req) as r:
    bot_token = json.loads(r.read())["token"]
```

---

## 3. Cloudflare Tunnel Expose

Expose Mattermost securely using a dedicated Cloudflare Tunnel.

```bash
# 1. Create dedicated tunnel
cloudflared tunnel create mattermost

# 2. Route DNS (explicitly pass tunnel UUID)
cloudflared tunnel route dns --overwrite-dns <TUNNEL_UUID> mattermost.yourdomain.com

# 3. Configure ingress (~/.cloudflared/mattermost.yml)
cat > ~/.cloudflared/mattermost.yml << 'EOF'
tunnel: mattermost
credentials-file: ~/.cloudflared/<TUNNEL_UUID>.json

ingress:
  - hostname: mattermost.yourdomain.com
    service: http://127.0.0.1:8065
  - service: http_status:404
EOF
```

> **DNS Flush Tip:** If `curl https://mattermost.yourdomain.com` fails with 502/DNS resolution errors immediately after setting up the tunnel, local systemd-resolved may hold a negative cache. Flush it with: `resolvectl flush-caches`.

---

## 4. Configuring Hermes Agent Gateway

Add the Mattermost configuration to `~/.hermes/.env`:

```bash
# Required
MATTERMOST_URL=https://mattermost.yourdomain.com
MATTERMOST_TOKEN=<bot_access_token>
MATTERMOST_ALLOWED_USERS=<user_26_char_id>

# Optional
MATTERMOST_REPLY_MODE=thread     # 'thread' or 'off' (default: off)
MATTERMOST_REQUIRE_MENTION=true  # set false to respond to all channel messages
```

### Finding Your 26-Character User ID
In Mattermost: Click Profile avatar → User ID is shown in the dialog (e.g. `3uo8dkh1p7g1mfk49ear5fzs5c`).
> **Warning:** `MATTERMOST_ALLOWED_USERS` MUST be the 26-character alphanumeric User ID, NOT the `@username`.

### Launching the Gateway
```bash
hermes gateway
```

---

## Pitfalls & Troubleshooting

1. **`mmctl config set` DB Password Poisoning**:
   Running `mmctl config set <key> <val>` exports the full running configuration, but masks passwords/secrets as `***`. Saving that exported config writes literal `***` back into the `Configurations` table in Postgres, destroying the DB connection and causing infinite crash loops on restart.
   *Fix*: Avoid `mmctl config set` when passwords are involved. Use environment variables (`MM_SERVICESETTINGS_SITEURL=...`) in `mattermost.env` or clean up poisoned rows directly in Postgres: `DELETE FROM configurations WHERE id = '...';`.

2. **Secret Redaction Layer Mangling**:
   Inline shell commands or heredocs containing raw secret assignments can be intercepted and corrupted by security redaction proxies. Always handle passwords via Python scripts or mode 600 files reading from Infisical or environment variables.

3. **Cloudflare CNAME attached to wrong tunnel**:
   If `cloudflared tunnel route dns` is run without specifying the explicit UUID, it can attach the DNS CNAME record to a different default tunnel. Always pass `--overwrite-dns <TUNNEL_UUID> <hostname>`.

4. **Bot 403 Forbidden / Not Responding**:
   Verify that the bot has been added as a member to the public/private channel in Mattermost, and that your 26-character User ID is present in `MATTERMOST_ALLOWED_USERS`.

5. **Admin Password Reset on Distroless Containers**:
   Distroless Mattermost container images lack a shell, and interactive `mmctl` password prompts require a TTY. For clean, non-interactive password resets, generate a bcrypt hash locally (e.g. via Python `bcrypt.hashpw`) and pass it using `--hashed`:
   ```bash
   podman exec mattermost mmctl user change-password <username> --local --password '<BCRYPT_HASH>' --hashed
   ```

6. **Cloudflare 403 (Error 1010) on API Requests**:
   HTTP API calls (e.g., `/api/v4/users/login`) routed through a Cloudflare Tunnel will be blocked with `403 Forbidden` (Cloudflare error code 1010) if sent with default script User-Agents (e.g., Python `urllib/3.x`). Always include a standard browser `User-Agent` header (e.g., `Mozilla/5.0 (X11; Linux x86_64)`).
