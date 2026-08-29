# Cloudflare Temporary Deploy Reference

## Static Assets Configuration (wrangler.jsonc)

When deploying static assets via `wrangler deploy --temporary`, Cloudflare Workers support static asset hosting natively:

```jsonc
{
  "name": "pixelmark-web",
  "compatibility_date": "2025-01-01",
  "assets": {
    "directory": ".",
    "not_found_handling": "single-page-application"
  }
}
```

### Options for `not_found_handling`:
- `"single-page-application"`: Serves `index.html` for 404s (SPA routing).
- `"404-page"`: Serves `404.html` if available.
- `"none"`: Returns standard 404 response.

## Output Parsing

Wrangler temporary deployment output includes:
- `Account: <name> (created)` or `(reused)`
- `Claim URL: https://dash.cloudflare.com/claim-preview?claimToken=...`
- `https://<name>.<account>.workers.dev`

## Security Scanning Considerations
Tool execution environments with automated pattern scanners (such as Tirith or internal proxy rules) may flag `.dev` TLDs when executing raw `curl` commands due to lookalike domain heuristics. When evaluating or testing deployed temporary workers:
1. Use browser tools (`browser_navigate`) to test end-to-end rendering and functionality.
2. If using `curl` programmatically, handle security approval triggers gracefully or fall back to browser validation.
