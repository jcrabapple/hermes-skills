---
name: uptime-kuma
description: Use when configuring Uptime Kuma monitors or status pages.
---

# Uptime Kuma on PikaPods

## When to Use

Uptime Kuma UI (typically PikaPods-hosted) needs monitors added, a public status page built, a custom domain wired, or the status-page API checked. Also when the user asks for a status page for a site (your-instance.example or otherwise). See references/pikapods-domains.md for custom-domain details.

## Procedure

1. Log into the pod's Uptime Kuma UI. If a login wall appears, use the browser vault (list first; never type credentials into chat).
2. Add monitors: Dashboard → Add New Monitor. HTTP(s) type, friendly name, URL. Set `maxRetries` to 2 so a single blip doesn't page the status page. Save.
3. Build the public page: Status Pages → New Status Page. Name = service name, slug = `default` (the default slug serves `/status/` root and is what the PikaPods custom domain maps to).
4. On the edit page: set Description and Footer Text (markdown), add custom domains via the **Domain Names + button**, add monitors via the "Add a monitor" multiselect, then **Save**.
5. Verify externally: `curl -sS -o /dev/null -w '%{http_code}' https://<pod>.pikapod.net/api/status-page/<slug>` must return 200 before claiming the page is live.
6. Custom domain (PikaPods): user adds a CNAME at their DNS provider pointing `<subdomain>` → `<pod>.pikapod.net`, then enables Custom Domain in PikaPods Pod Settings → Domain. Check the zone's CAA records first with `dig +short CAA <domain>` — PikaPods issues via Sectigo (plus Let's Encrypt); if CAA exists it must include `sectigo.com` and `letsencrypt.org` or issuance silently fails.
7. Advise DNS-only (grey cloud) on Cloudflare until the cert is issued, then optional proxied mode with SSL/TLS Full (strict).

## Pitfalls

- The monitor/status-page forms are Vue apps: drive them with `fill_input('#fieldId')` and `js(...)` DOM reads, not raw element indices — the index listing is noisy and duplicates hidden modals. Custom-domain inputs have no id; target `.domain-input` class instead.
- The "Add a monitor" field is a vue-multiselect: click it, then click the first `li[role=option] .multiselect__option`; plain fill_input does not register a selection.
- Save buttons are not unique (many hidden modals contain one); filter candidates by `x.offsetParent !== null` before clicking.
- Verify monitor creation by reading the dashboard DOM (heartbeat row, "200 - OK"), not the toast — the toast lingers across pages.
