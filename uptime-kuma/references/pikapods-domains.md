# PikaPods Custom Domains

- Mapping: CNAME `<subdomain>` → `<pod>.pikapod.net` (ALIAS for apex). One custom domain per pod.
- Order: DNS record first (Cloudflare: DNS-only), then enable Custom Domain in Pod Settings → Domain. Cert is issued at that step; flip to proxied + SSL/TLS Full (strict) afterward if desired.
- CAA: if the zone has CAA records, add `sectigo.com` AND `letsencrypt.org` (issue and issuewild) or ACME fails.
- Cloudflare WAF note for proxied mode: ensure a skip rule for path `/.well-known/*` (all managed rules) so ACME renewals and PikaPods monitoring aren't blocked.
- Verify with `dig +short <subdomain>` and `curl -sS -o /dev/null -w '%{http_code}' https://<subdomain>`.

Docs: https://docs.pikapods.com/manage/custom-domains
