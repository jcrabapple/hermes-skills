# Cloudflare Tunnel — Verified Services (this system)

Active tunnels and their configurations on aurora (as of 2026-10-28).

## Deleted tunnels (2026-10-14)

audiomuse-tunnel, mattermost, mastodon (test instance) deleted from the account along with their DNS records and units (`cloudflared.service`, `cloudflared-audiomuse.service`, `cloudflared-mastodon.service`). Configs/units archived in `~/.cloudflared/retired-2026-10-14/`. There is no `~/.cloudflared/config.yml` anymore. Hermes hostnames live on `hermes-webui.yml` (local config authoritative; your-instance.example needs the `path: ^/gw/` → `127.0.0.1:8643` rule ahead of its catch-all → :5173). The mastodon-test-* podman containers were left in place (db still running).

## mead (local config, 2026-10-14)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8789` (Basic auth by the app) |

- **Tunnel ID:** `096b3d50-89a1-4128-9e3d-356d9420ff6b`, config `~/.cloudflared/mead.yml`, unit `cloudflared-mead.service`.
- Moved off audiomuse-tunnel after that tunnel's retirement left it 530. DNS CNAME had to be PATCHed via the CF API (`route dns --overwrite-dns` refused).

## hermes-webui (Remote-Managed)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8787` |
| your-instance.example | `127.0.0.1:8642` |

- **Config source:** `cloudflare` (remote/dashboard-managed)
- **Tunnel ID:** `acc8b05f-9902-4de2-8d2e-83b384f3102e`
- **Systemd unit:** `cloudflared-hermes-webui.service`
- **Local config:** `~/.cloudflared/hermes-webui.yml` (but remote config overrides it)

## openwebui (Local-Managed)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:3000` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/openwebui.yml`)
- **Tunnel ID:** `4f5fbe70-087d-4d0e-801a-01e264946281`
- **Systemd unit:** `cloudflared-openwebui.service`

## gotosocial (Local-Managed)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8080` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/gotosocial.yml`)
- **Tunnel ID:** `6f042e62-3782-445f-a5c1-10125be744a9`
- **Systemd unit:** `cloudflared-gotosocial.service`
- **Backend:** GoToSocial container (`gotosocial.service`, podman, SQLite in volume `gotosocial-storage`, config `~/gotosocial/config.yaml`, admin creds `~/gotosocial/admin.env` mode 600)

## dsh (Local-Managed)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:3080` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/dsh.yml`)
- **Tunnel ID:** `e96ac197-14b5-4024-90dd-39fa2e720736`
- **Systemd unit:** `cloudflared-dsh.service`
- **Backend:** DeepSeek Harness Web UI (`dsh-web.service`, node/tsx from `~/projects/deepseek-harness`); process-token auth, launched with `--trusted-host your-instance.example`

## freescout (Local-Managed)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8490` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/freescout.yml`)
- **Tunnel ID:** `1b6ddc8c-fb88-4679-b86e-577f53f39351`
- **Systemd unit:** `cloudflared-freescout.service`
- **Backend:** FreeScout help desk — `freescout.service` = podman-compose stack in `~/freescout/` (images `nfrastack/freescout:latest` + `nfrastack/mariadb:11.8`; bind mounts `./data`, `./db`, `./logs` with `:Z`). Admin `you@example.com`; all secrets in `~/freescout/.env` (mode 600), consumed via `env_file`. Email: IMAP-fetches a Fastmail folder, sends via Mailgun SMTP as `you@example.com`.

## trek (Local-Managed)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8480` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/trek.yml`)
- **Tunnel ID:** `abcb91c7-4155-4517-9de0-ecd831bcf7bc`
- **Systemd unit:** `cloudflared-trek.service`
- **Backend:** TREK travel planner (liketrek/TREK) — quadlet `~/.config/containers/systemd/container-trek.container` (`container-trek.service`, image `mauriceboe/trek`, read-only + cap-drop ALL except CHOWN/SETUID/SETGID, `UserNS=keep-id`). Data `~/trek/{data,uploads}` (SQLite `travel.db`), env `~/trek/trek.env` mode 600 (ENCRYPTION_KEY in `~/trek/.encryption-key`), `FORCE_HTTPS` + `TRUST_PROXY=1` behind Cloudflare. Deployed 2026-09-15.
- **SMTP (via `infisical-env` MAILGUN_SMTP_PASSWORD):** env vars in `~/trek/trek.env` — `SMTP_HOST=smtp.mailgun.org`, `SMTP_PORT=587`, `SMTP_USER=you@example.com`, `SMTP_FROM=TREK <you@example.com>`. Env vars override Admin→Notifications DB values. Verified end-to-end: `POST /api/notifications/test-smtp` sends to the admin account's own email; delivery confirmed via Mailgun events API.
- **Admin:** seeded on first boot as `admin@trek.local` with a random password printed to the journal; email since updated to `you@example.com` via `PUT /api/auth/me/settings`. No open registration — new users join via one-time invite links from Admin → Users.

## phosphor (Local-Managed)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:3410` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/phosphor.yml`)
- **Tunnel ID:** `1446f900-69f1-417d-b656-425ceef420cb`
- **Systemd units:** `phosphor.service` (app) + `cloudflared-phosphor.service` — installed and active. Unit files also committed in repo `~/projects/phosphor/deploy/`.

## ntfy (Local-Managed, 2026-10-28)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8495` |

- **Tunnel ID:** `980d24e7-9920-4e72-9cea-59a25ad93bf1`, config `~/.cloudflared/ntfy.yml`, unit `cloudflared-ntfy.service`.
- **Backend:** self-hosted ntfy (UnifiedPush distributor server for the Flare fork / Jason's phone ntfy app) — quadlet `~/.config/containers/systemd/ntfy.container` (`ntfy.service`, image `binwiederhier/ntfy`, `Exec=serve`), config `~/ntfy/server.yml` (`behind-proxy: true`, `auth-default-access: deny-all`), data `~/ntfy/data` (cache.db, user.db). ACL: `everyone` read-write on `up*` only (`podman exec ntfy ntfy access everyone 'up*' read-write`); any other topic 403.
- Why: the home IP cannot reach ntfy.sh at all (v4+v6 time out past NTT hop; VPS reaches it fine), so your-instance.example/GTS (also on this box) could not deliver Web Push there. Mastodon's push sidekiq reaches your-instance.example via Cloudflare hairpin (verified from `dmv-sidekiq-push`).

## beszel (Local-Managed, 2026-10-31)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8090` |

- **Tunnel ID:** `13fede61-f770-4843-bb58-1c15c72bcb0a`, config `~/.cloudflared/beszel.yml`, unit `cloudflared-beszel.service`.
- **Backend:** Beszel system monitor — hub in quadlet `~/.config/containers/systemd/beszel.container` (`beszel.service`, image `henrygd/beszel`, PublishPort `127.0.0.1:8090:8090`, data `~/beszel/data:Z`, no healthcheck — see SKILL.md Pitfall on distroless images). Admin `you@example.com`; password in Hermes vault (not on disk).
- **Agent:** binary install at `~/.local/bin/beszel-agent`, running as systemd **user** unit `beszel-agent.service` (sudo needs a password on Aurora; user service still reports host CPU/mem/disk/net/temps). Key + PORT in `~/.config/beszel/agent.env` mode 600. Agent->hub over a 127.0.0.1 websocket, so remote dashboards work even when the home IP is unreachable.
- `APP_URL=https://your-instance.example` is set on the hub so generated links use the public URL.

## hermes-inbox (Local-Managed, 2026-11-02)

| Hostname | Backend |
|----------|---------|
| your-instance.example | `127.0.0.1:8941` (token auth by the app) |

- **Tunnel ID:** `b04395ae-dc5f-421b-9981-9b7a22781c8f`, config `~/.cloudflared/hermes-inbox.yml` (`protocol: http2`), unit `cloudflared-hermes-inbox.service`.
- **Backend:** Hermes Inbox (`hermes-inbox.service`, stdlib Python from `~/projects/hermes-inbox`). Details in the `hermes-inbox` skill.

## Fleet binary

- `/usr/local/bin/cloudflared` is ONE shared binary for all local tunnel units (fleet version 2026.10.5 after the last fleet upgrade). One upgrade covers all; every unit still needs an individual restart. Procedure: `references/cloudflared-fleet-upgrade.md`.
- `/etc/systemd/system/cloudflared-update.service` + `.timer` exist but the timer is disabled and ExecStart points at a linuxbrew Cellar path — the binary does not auto-update; upgrades are manual.
- The VPS (107.150.1.236) runs no cloudflared.
- `ha-test` tunnel exists in the account with zero connections (no connector installed anywhere).

## Other active units (backend detail lives in each unit/config file)

| Unit | Verified hostname(s) |
|------|----------------------|
| cloudflared-agentmail-hook | your-instance.example |
| cloudflared-budget | your-instance.example |
| cloudflared-dmv | your-instance.example |
| cloudflared-dynacat | your-instance.example |
| cloudflared-feedecho | your-instance.example |
| cloudflared-home-assistant | your-instance.example, your-instance.example |
| cloudflared-lastfm | your-instance.example |
| cloudflared-memdash | your-instance.example |
| cloudflared-ohmypi | your-instance.example |
| cloudflared-pebble-index | your-instance.example |
| cloudflared-rss-cache | your-instance.example |
| cloudflared-shelfdj | your-instance.example |
| cloudflared-startpage | your-instance.example |

`grep -h hostname ~/.cloudflared/*.yml` is the authoritative hostname source when a mapping is missing here.

## Notes

- All tunnel configs use `127.0.0.1` (not `localhost`) to avoid the IPv6/IPv4 mismatch issue with Podman pasta networking.
- `your-instance.example` (no hyphen) → hermes-webui tunnel → `:8642`. `your-instance.example` (with hyphen) pointed at the retired audiomuse-tunnel; it still resolves (currently 404), so check the DNS CNAME target before relying on it.
- To list all tunnels: `cloudflared tunnel list`
- To check which UUID a hostname routes to: `cloudflared tunnel info <name>` or check Cloudflare dashboard DNS records.
- To determine if a tunnel is local or remote managed: check cloudflared logs for `"Updated to new configuration"` — if the JSON doesn't match your local config file, it's remote-managed. Or GET `https://api.cloudflare.com/client/v4/accounts/{id}/cfd_tunnel/{id}/configurations` and check the `source` field (`cloudflare` = remote, `local` = file).
