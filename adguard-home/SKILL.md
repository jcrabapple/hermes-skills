---
name: adguard-home
description: >
  Use when working on AdGuard Home or its DoH endpoint.
version: 1.0.0
author: damien
license: private
tags: [dns, adguard, doh, self-hosted]
related_skills: [expose-local-service]
---

# AdGuard Home (aurora)

## When to Use

Use when: exposing, testing, or debugging the AGH DoH endpoint (`your-instance.example/dns-query`); adding or removing filter lists or allowlists; investigating an app that broke after DNS filtering started; configuring a client (AdGuard for Android or any DoH client) against the endpoint; or redeploying/moving the instance (e.g. to the Plex VPS).

Live instance: rootless podman quadlet `~/.config/containers/systemd/adguard-home.container`, data in `~/.local/share/adguardhome`, config `~/.config/adguard-home/AdGuardHome.yaml`, admin password in `~/.config/adguard-home/admin-password` (mode 600; read it when the user needs it).

| Port | Binding | Purpose |
|------|---------|---------|
| 3001 (host) | 127.0.0.1 | Admin UI + API (tunnel forwards only `^/dns-query`) |
| 3000 (container) | — | AGH web |
| 5353 (host) | 127.0.0.1 | Plain DNS for local `dig` tests (rootless cannot bind 53) |

Public endpoint: `https://your-instance.example/dns-query` via dedicated tunnel `cloudflared-adguard` (see the expose-local-service skill for the tunnel procedure and its AGH-specific DoH pitfalls).

## Deploy (or redeploy) a fresh instance

1. Quadlet: image `docker.io/adguard/adguardhome:latest`, `PublishPort=127.0.0.1:3001:3000` and `PublishPort=127.0.0.1:5353:53`, volumes for the config dir and workdir with `:Z`. No `AutoUpdate` on purpose: a silent DNS-filter update can change blocking behavior mid-day; update by explicit `podman pull` + `systemctl --user restart adguard-home`.
2. First-run install can be scripted instead of walked through in a browser:
   `POST /control/install/configure` with `{"web":{"ip":"0.0.0.0","port":3000,"status":"","can_auth":true},"dns":{"ip":"0.0.0.0","port":53},"username":"admin","password":"<pw>"}`.
3. Structural config (upstreams, trusted_proxies, `http.doh.insecure_enabled`) is easiest changed by editing `AdGuardHome.yaml` with the container stopped — AGH rewrites the file on shutdown, so stop first, edit, start. Runtime-safe changes (filters) can go through the API.
4. Upstreams: two DoH providers in `load_balance` mode with DNSSEC (`bootstrap` set). This is the user's accepted default; do not add resolvers that are not encrypted.

## Filter list management (API)

```
POST /control/filtering/add_url   {"name":"Hagezi Multi Pro","url":"https://...","whitelist":false}
GET  /control/filtering/status
```

- Returns 400 if the URL is already in the list; treat that as idempotent success.
- Stacked defaults that work: AdGuard DNS filter + Hagezi Multi Pro + Hagezi Threat Intelligence (~2.3M rules, ~47MB data, ~276MB RSS). Do not add more without checking memory; the box is memory-constrained.
- Blocking policy lives ONLY here. Client apps must have their own filters disabled (see Client config) — two layers means two query logs and un-debuggable blocks.

## Allowlist / unblock a domain

Custom filtering rule in the admin UI (Filters → Custom filtering rules) or `POST /control/filtering/set_rules`. Known-aggressive-on-mobile blocks from Hagezi Pro: `crashlytics.com`, `firebaselogging.googleapis.com`. Exception syntax: `@@||crashlytics.com^`. Suspect these FIRST when an app hangs at launch, refuses sign-in, or misbehaves after the endpoint is live; verify in the query log before touching rules.

## Verify (real queries, not status codes)

```bash
dig +short @127.0.0.1 -p 5353 doubleclick.net            # expect 0.0.0.0 (sinkhole)
curl -sS --doh-url https://your-instance.example/dns-query -o /dev/null -w '%{http_code}\n' https://example.com
```

Then confirm in `/control/querylog` that tunneled queries carry the real client IP (requires the host LAN IP in `dns.trusted_proxies`, see pitfalls) and that the admin UI 404s from the internet (`curl https://your-instance.example/` → 404 is healthy).

## Client config: AdGuard for Android

Must-do, in order of consequence:

1. **Fallback DNS** (Low-level settings): Custom DNS `9.9.9.9` + `1.1.1.1`, apply fallback to all domains, timeout 2000ms. This is what turns "desktop reboot = phone has no internet" into "phone degrades to unfiltered DNS".
2. **Samsung battery**: app battery → Unrestricted; excluded from Sleeping/Deep-sleeping apps (or in Never auto sleeping); Adaptive battery off; lock in Recents. These revert on One UI updates — recheck after every update.
3. **System Private DNS off** (Connections → More connection settings) — it fights the app's resolver and produces confusing failures.
4. **App's own DNS filters disabled** — blocking policy lives in AGH only.
5. **Bootstrap DNS**: Custom `1.1.1.1` + `9.9.9.9` — the app must resolve the endpoint hostname before it can use it; Automatic depends on the (possibly broken) system resolver.
6. **Filter DNS-over-HTTPS requests** → Redirect to DNS proxy (on-the-fly mode lets Chrome use its own DoH and bypass filtering entirely).
7. After configuring: Settings → General → Export settings, keep the file.

Do NOT enable: HTTPS filtering (MITM cert) — on modern Android most apps ignore user CAs so coverage is partial and cert-pinned apps break; hiding the persistent notification — it keeps the foreground VPN service alive.

Structural constraint to state to the user: the app occupies the device's only VPN slot — WireGuard/Tailscale/work VPNs cannot coexist. Android's built-in Private DNS cannot use this endpoint (DoT vs DoH).

## Browser ad-blocker test pages (adblock.turtlecute.org and similar)

When the user tests the resolver with a browser ad-blocker test site:

- **Disable browser content blockers (uBO etc.) first.** These tests fire `fetch(..., {mode:"no-cors"})` and count a REJECTED promise as blocked; a content blocker that answers a blocked request with a synthetic empty response makes the fetch RESOLVE, so the blocker reads as "nothing blocked". The blocker doesn't fail the test — it inverts it, and it also hides the DNS layer by never letting the requests reach the resolver.
- **Expect a ~97% ceiling for DNS-only** — the score is dominated by host checks (dozens to 128 real ad/tracker domains); cosmetic-filter and script-load checks are unreachable by DNS. Treat a single-digit score as a bypass or an aborted run, never as "DNS can't do better".
- **Blocking mode must be NULL (0.0.0.0) or NXDOMAIN, not a block page** — tests count a block page as not blocked. The instance already sinks to 0.0.0.0; don't change it.
- **Verify the run from the query log, not the score**: a real run shows a burst of several hundred queries in one minute with the test's ad/OEM-telemetry domains sinkholed. If the test page's own domains appear in the log but no burst follows, the browser resolved elsewhere — check the browser's own DoH setting (Firefox: Settings → Privacy and security → DNS over HTTPS) and that the client app's "Filter DNS-over-HTTPS → Redirect to DNS proxy" is on.

## Pitfalls

- **AGH behind a reverse proxy needs `http.doh.insecure_enabled: true`** — AGH serves DoH on its web port and treats tunneled/plain-HTTP DoH as untrusted; without it every `/dns-query` request 404s and looks like a routing problem.
- **Restrict tunnel ingress to `path: ^/dns-query` with a 404 catch-all** — the admin UI and API must never be publicly reachable; verify by curling the root from outside.
- **Rootless podman cannot bind port 53** (`ip_unprivileged_port_start=1024`) — publish plain DNS on a high host port for tests, and expect the public product to be DoH only, unless sudo becomes available for a LAN resolver.
- **pasta SNATs the client IP to the host LAN address** — add the host LAN IP (e.g. `192.168.1.67/32`) to `dns.trusted_proxies` or X-Forwarded-For is ignored, all DoH clients share one rate-limit bucket, and the query log shows one client for every phone in the house.
- **Cloudflare bot protection intermittently 403s UA-less DoH clients** — test several UAs before calling an endpoint healthy; if a client is blocked, add a WAF skip for the hostname/path or disable Bot Fight Mode for the zone.
- **AGH API shape**: `/control/dns_info` is GET for resolver settings; `/control/dns_config` is POST and rejects partial/unknown fields with 400 — prefer YAML edits for structural keys.
- **Latency lever if the endpoint feels slow**: upstream mode `load_balance` has worse tail latency than `parallel`; switch before blaming the tunnel.
