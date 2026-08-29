# Cloudflare Tunnel — Verified Services (this system)

Active tunnels and their configurations on aurora (as of 2026-07-03).

## audiomuse-tunnel (Remote-Managed)

| Hostname | Backend | Notes |
|----------|---------|-------|
| hermes.snakepit.us | `127.0.0.1:5173` | Hermes webchat (path `/gw/*` routes to `:8643`) |
| hermes-api.snakepit.us | `127.0.0.1:8644` | Hermes API |
| audiomuse.snakepit.us | `127.0.0.1:8000` | Audiomuse |
| mead.snakepit.us | `127.0.0.1:8789` | Mead tracker |
| promptly.snakepit.us | `127.0.0.1:8087` | Promptly AI chat platform |

- **Config source:** `cloudflare` (remote/dashboard-managed)
- **Tunnel ID:** `1b557317-fd28-46fa-8dd6-afc01de82d88`
- **Systemd unit:** `cloudflared.service` (uses `~/.cloudflared/config.yml` but remote config overrides it)
- **Local config file exists but is ignored.** Manage ingress rules via the Cloudflare API — see `references/cloudflare-api-tunnel-config.md`.

## hermes-webui (Remote-Managed)

| Hostname | Backend |
|----------|---------|
| hermes-webui.snakepit.us | `127.0.0.1:8787` |
| hermesapi.snakepit.us | `127.0.0.1:8642` |

- **Config source:** `cloudflare` (remote/dashboard-managed)
- **Tunnel ID:** `acc8b05f-9902-4de2-8d2e-83b384f3102e`
- **Systemd unit:** `cloudflared-hermes-webui.service`
- **Local config:** `~/.cloudflared/hermes-webui.yml` (but remote config overrides it)

## openwebui (Local-Managed)

| Hostname | Backend |
|----------|---------|
| openwebui.snakepit.us | `127.0.0.1:3000` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/openwebui.yml`)
- **Tunnel ID:** `4f5fbe70-087d-4d0e-801a-01e264946281`
- **Systemd unit:** `cloudflared-openwebui.service`

## gotosocial (Local-Managed)

| Hostname | Backend |
|----------|---------|
| gts.snakepit.us | `127.0.0.1:8080` |

- **Config source:** `local` (CLI-managed via `~/.cloudflared/gotosocial.yml`)
- **Tunnel ID:** `6f042e62-3782-445f-a5c1-10125be744a9`
- **Systemd unit:** `cloudflared-gotosocial.service`
- **Backend:** GoToSocial container (`gotosocial.service`, podman, SQLite in volume `gotosocial-storage`, config `~/gotosocial/config.yaml`, admin creds `~/gotosocial/admin.env` mode 600)

## Notes

- All tunnel configs use `127.0.0.1` (not `localhost`) to avoid the IPv6/IPv4 mismatch issue with Podman pasta networking.
- `hermes-api.snakepit.us` and `hermesapi.snakepit.us` route to DIFFERENT tunnels. `hermes-api` (with hyphen) → audiomuse-tunnel → `:8644`. `hermesapi` (no hyphen) → hermes-webui tunnel → `:8642`.
- To list all tunnels: `cloudflared tunnel list`
- To check which UUID a hostname routes to: `cloudflared tunnel info <name>` or check Cloudflare dashboard DNS records.
- To determine if a tunnel is local or remote managed: check cloudflared logs for `"Updated to new configuration"` — if the JSON doesn't match your local config file, it's remote-managed. Or GET `https://api.cloudflare.com/client/v4/accounts/{id}/cfd_tunnel/{id}/configurations` and check the `source` field (`cloudflare` = remote, `local` = file).
