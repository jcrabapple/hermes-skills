---
name: curatorr-setup
description: Set up Curatorr (Plex music discovery and smart playlists) on a VPS with Docker and NGINX Proxy Manager reverse proxy
tags: [docker, nginx, plex, music, curatorr, reverse-proxy]
author: hermes
---

# Curatorr Setup

Set up Curatorr (Plex music discovery and smart playlists) on a VPS with Docker and NGINX Proxy Manager reverse proxy.

---

## When to Use

- Need a self-hosted Plex music companion for smart playlists and discovery
- Want automated music suggestions based on listening habits
- Have Plex running with Tautulli already deployed

---

## Prerequisites

- VPS with SSH access
- Docker and Docker Compose installed
- NGINX Proxy Manager running
- Plex server URL (including token/plex.direct if applicable)
- Domain name for Curatorr (optional but recommended for HTTPS)

---

## Quick Setup

### 1. SSH into VPS

```bash
ssh user@your-vps-ip
```

### 2. Create Curatorr directory structure

```bash
mkdir -p ~/apps/curatorr/{config,data}
cd ~/apps/curatorr
```

### 3. Generate session secret

```bash
openssl rand -hex 32 > session_secret.txt
cat session_secret.txt  # Keep this value
```

### 4. Create docker-compose.yml

Replace the placeholder values:

```yaml
services:
  curatorr:
    image: mickygx/curatorr:latest
    container_name: curatorr
    ports:
      - "7676:7676"
    volumes:
      - ./config:/app/config
      - ./data:/app/data
    environment:
      - SESSION_SECRET=your_generated_secret_here
      - BASE_URL=https://curatorr.yourdomain.com
      - TRUST_PROXY=true
      - COOKIE_SECURE=true
    restart: unless-stopped
networks:
  npm:
    external: true
```

### 5. Connect to NGINX Proxy Manager network

Find the npm network name first:

```bash
docker network ls | grep npm
```

Then manually connect the container:

```bash
docker network connect npm curatorr
```

Note: The docker-compose.yml includes the network config, so the manual connect is only needed if recreating.

### 6. Start Curatorr

```bash
cd ~/apps/curatorr
docker compose up -d
```

Verify it's running:

```bash
docker ps | grep curatorr
docker logs curatorr --tail 10
```

### 7. Configure NGINX Proxy Manager

1. Login to NGINX Proxy Manager: `http://your-vps-ip:81`
2. Navigate to **Hosts** → **Proxy Hosts** → **Add Proxy Host**

**Details Tab:**
  - Domain Names: `curatorr.yourdomain.com`
  - Scheme: `http`
  - Forward Hostname / IP: `curatorr`
  - Forward Port: `7676`
  - Access List: Publicly Accessible
  - Websockets Support: **Enable** (toggle ON)

**SSL Tab:**
  - SSL Certificate: Let's Encrypt → Request a new SSL Certificate
  - Force SSL: Enable
  - HTTP/2 Support: Enable
  - HSTS Enabled: Enable
  - Certificate Email: your@email.com

3. **Save** and wait 30-60 seconds for certificate generation

---

## Verification

Test HTTP and HTTPS:

```bash
# HTTP (should redirect)
curl -I http://your-vps-ip:7676

# HTTPS (should return HTTP/2 with redirect)
curl -I https://curatorr.yourdomain.com
```

Expected HTTPS response:
```
HTTP/2 302
location: /login
```

---

## Setup Wizard

1. Navigate to: `https://curatorr.yourdomain.com/wizard`
2. Enter your Plex URL and API token
3. The wizard will automatically register the Plex webhook
4. Create your admin account

Plex webhook URL format (auto-configured):
```
https://curatorr.yourdomain.com/webhook/plex?key=<webhook-secret>
```

---

## Post-Setup Optional Integrations

### Tautulli (Backup Webhook)

Use for daily gap-fill backup if Plex webhook misses plays:

1. Login to Tautulli → Settings → Notification Agents → Webhook
2. Configure URL: `https://curatorr.yourdomain.com/webhook/tautulli?key=<webhook-secret>`
3. Method: POST
4. Webhook ID: Find in Curatorr Settings → Tautulli

### Last.fm Integration

Two purposes:

1. **Discovery Data Source** (trending, similar artists):
   - Settings → Discovery → Last.fm API key
   - Get free API key at last.fm

2. **History Backfill** (import past scrobbles):
   - User Profile → Last.fm username
   - Settings → Jobs → Enable "Last.fm History Sync"

### Lidarr Integration

If using Lidarr for music library management:

1. Settings → Lidarr → Enter URL and API key
2. Configure automation rules in Settings → Lidarr → Automation
3. Set weekly quotas per role (use `-1` for unlimited)

---

## Common Issues

### GHCR Pull Denied

Use Docker Hub image instead:
```yaml
image: mickygx/curatorr:latest  # Docker Hub (no ghcr.io/)
```

### Webhook Not Registering

- Verify BASE_URL is correct (https with domain, not IP:port)
- Check TRUST_PROXY=true in docker-compose
- Ensure NGINX Proxy Manager has Websockets enabled

### Container Not Connecting to npm Network

List networks:
```bash
docker network ls
```

Connect manually:
```bash
docker network connect npm curatorr
```

Restart container:
```bash
docker compose restart
```

---

## File Locations

```
~/apps/curatorr/
├── docker-compose.yml
├── config/          # Curatorr config files
├── data/            # SQLite database and runtime data
└── session_secret.txt  # Session encryption key
```

Container paths:
- Config: `/app/config`
- Data: `/app/data`

---

## Management

### View logs

```bash
docker logs -f curatorr
```

### Stop/Start/Restart

```bash
cd ~/apps/curatorr
docker compose stop
docker compose start
docker compose restart
```

### Update Curatorr

```bash
cd ~/apps/curatorr
docker compose pull
docker compose up -d
```

---

## Key Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SESSION_SECRET` | Yes | Random 32-byte hex string for session encryption |
| `BASE_URL` | Yes | Full HTTPS URL (for webhooks, redirects) |
| `TRUST_PROXY` | No | Set to `true` behind reverse proxy (recommended) |
| `COOKIE_SECURE` | No | Set to `true` for HTTPS-only cookies (recommended) |
| `LOCAL_AUTH_MIN_PASSWORD` | No | Min password length, default `12` |

---

## References

- Curatorr GitHub: https://github.com/MickyGX/curatorr
- Curatorr Documentation: https://github.com/MickyGX/curatorr#readme

---

## Notes

- Curatorr uses SQLite for data storage (no external DB needed)
- Webhooks are the primary tracking method (Plex > Tautulli > Last.fm)
- Smart playlist algorithms analyze: play duration, skip patterns, frequency, and genre affinity