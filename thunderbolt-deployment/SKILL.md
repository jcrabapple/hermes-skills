---
name: thunderbolt-deployment
description: Deploy Mozilla Thunderbolt AI client on Aurora/Podman. Multi-service stack with Keycloak auth, PowerSync, PostgreSQL, MongoDB.
tags: [podman, self-hosted, ai, containers, aurora]
---

# Thunderbolt Deployment

**Repo:** https://github.com/Thunderbird/thunderbolt  
**Stack:** Frontend + Backend (Elysia/Bun) + Keycloak + PowerSync + PostgreSQL 18 + MongoDB  
**Status:** Early development, not production-ready per upstream docs

## Services & Ports

| Service | Port | Notes |
|---------|------|-------|
| App (frontend) | 3000 | Main UI |
| Backend API | 8000 | Elysia server |
| Keycloak | 8180 | Admin: admin/admin |
| PowerSync | 8082 | Real-time sync |
| PostgreSQL | 5434 | External access |
| MongoDB | internal | PowerSync storage only |

**Login:** `demo@example.com` / `demo` (Keycloak SSO)

## Pitfalls on Aurora/Podman

### 1. Podman short-name resolution
Image pulls fail with short names. Set before building:
```bash
export CONTAINERS_SHORT_NAME_MODE=permissive
```

### 2. Keycloak version mismatch
`docker-compose.yml` may reference Keycloak 26.0 while `Dockerfile` uses 26.6. Realm import fails on version mismatch. Bump compose to match Dockerfile (check both files).

### 3. PostgreSQL 18 volume path
Postgres 18 changed its data directory. Volume must mount to `/var/lib/postgresql` not `/var/lib/postgresql/data`.

### 4. SELinux labels on bind mounts
All bind mount volumes need `:z` suffix:
```yaml
volumes:
  - ./data:/data:z
```

### 5. PowerSync JWT secret length
PowerSync requires JWT secret >= 32 characters. Generate with:
```bash
openssl rand -hex 32
```

## Deployment Steps

1. Clone repo to `~/projects/thunderbolt/`
2. Copy `.env.example` to `.env`
3. Generate secrets: `openssl rand -hex 32` for all `_SECRET` / `_KEY` vars
4. Set `CONTAINERS_SHORT_NAME_MODE=permissive`
5. Apply all fixes above to `docker-compose.yml`
6. `cd ~/projects/thunderbolt && podman compose up -d --build`
7. Wait for Keycloak realm import (~2 min)
8. Access app at http://localhost:3000

## Local AI Integration
Can hook up Ollama for local model inference (recommended by upstream).
