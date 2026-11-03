# Service Exposure Audit (which snakepit.us services are public?)

How to answer "what's running on my domain that isn't behind a login?" — classify every hostname by what an anonymous visitor actually gets.

## 1. Enumerate hostnames from ALL sources, not just one

- Cloudflare tunnels: `ls ~/.cloudflared/*.yml` and grep `hostname:` from each config (covers dedicated CLI-managed tunnels).
- Dashboard-managed tunnels have NO local config; grep cloudflared logs or query the Cloudflare API (see `cloudflare-api-tunnel-config.md` pattern).
- Non-tunnel hosts: pico.sh (`prose.sh` pages), here.now slugs, and anything on the VPS itself — these never appear in `~/.cloudflared` and are the ones most often forgotten.
- VPS side: `ss -tulpn | grep LISTEN` to map ports to processes; a tunnel pointing at a port tells you which local service answers.

## 2. Probe each hostname anonymously and classify

`curl -s -i https://<host>/` (use `-sL` sparingly — the FIRST response classifies; following redirects hides the login wall):

| Signal | Classification |
|---|---|
| 200 with real content (dashboards, BBS boards, public posts) | **Public** — readable without auth |
| 200 with `Access token` / login form in body | Login-gated |
| 401/403 (often JSON `detail`) | Token/header-gated API |
| 303/302 → `/login` or `/auth` | Login-gated |
| 530 / 1016 / tunnel error | Dead tunnel (DNS exists, backend gone) |
| 404 plain text | Route exists, path wrong — check the app's real root |

## 3. Confirm ambiguous 200-blank pages in a real browser

Some SPAs return 200 with an empty body and render their login wall only after JS runs. If a curl gives a bare or blank 200, open it in the browser (`new_tab`, `wait_for_load`, then `document.body.innerText`) and wait a beat for redirects — e.g. an OpenWebUI-style `/auth?redirect=` wall or a HA `/auth/authorize` chain only appears after load. Do not classify a blank 200 as "public dashboard" from curl alone.

## 4. Report by exposure, not alphabetically

Group results: (a) public dashboards/tools anyone can read, (b) publicly readable apps where only posting is gated, (c) token/API-gated, (d) login portals, (e) dead/retired. For each public item name the concrete data leaked (site IDs, energy numbers, bookmarks, scrobbles) — that's what makes the audit actionable. If the user wants something unlisted, the fix lives in `expose-local-service`: add auth at the app, or move the tunnel behind Cloudflare Access.

## Pitfalls

- Grep `~/.cloudflared` for the full inventory and you'll miss pico.sh, here.now, and dashboard-managed tunnels — they have no local config file.
- A 200 from curl is not proof of "public": SPA login walls render client-side. Verify blank 200s in the browser before classifying.
- Don't follow redirects when probing (`curl -sL`): a 303 → `/login` is the classification; the redirect target's 200 is not.
