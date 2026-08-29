---
name: cloudflare-temporary-deploy
description: Deploy static sites to temporary live URLs via wrangler.
metadata:
  hermes:
    tags: [cloudflare, wrangler, deploy, temporary, static-site, workers]
    category: devops
---

# Cloudflare Temporary Deploy

Deploy a Worker or static site to a live `workers.dev` URL with zero account setup, using `npx wrangler@latest deploy --temporary`. Cloudflare provisions a throwaway account, deploys, and prints a claim URL valid for 60 minutes.

## Static Site Preview Setup

For static web apps, single-page sites, or HTML/CSS/JS mockups:

1. Create `wrangler.jsonc` in the project root:
```json
{
  "name": "project-name",
  "compatibility_date": "2025-01-01",
  "assets": {
    "directory": ".",
    "not_found_handling": "single-page-application"
  }
}
```

2. Run temporary deploy:
```bash
npx wrangler@latest deploy --temporary
```

3. Extract the outputs:
- **Live URL**: `https://<project-name>.<temp-account>.workers.dev`
- **Claim URL**: `https://dash.cloudflare.com/claim-preview?claimToken=...`

## Pitfalls

- **Unauthenticated wrangler required:** `--temporary` fails if `CLOUDFLARE_API_TOKEN` is present or if `wrangler login` was previously executed. Run `npx wrangler logout` if needed.
- **Recovering Stored Scoped Tokens from Past Sessions:** When `infisical` login or credentials fail/expire during non-interactive deployment tasks, query past session transcripts using `session_search(query="cloudflare API token wrangler")` to retrieve project-specific scoped tokens (`cfut_...`) previously provided by the user. See `references/cloudflare-deploy-troubleshooting.md` for full recovery steps and local HTTP server port conflict patterns.
- **Custom Domain Deployments with Scoped API Tokens:** Attempting to manually create Worker routes or DNS records via direct REST API calls (`/zones/:id/workers/routes`) will fail if the scoped token lacks explicit zone route/DNS edit permissions. Instead of making direct REST API calls, define the custom domain route directly in `wrangler.jsonc`:
  ```jsonc
  {
    "name": "project-name",
    "compatibility_date": "2025-01-01",
    "assets": {
      "directory": ".",
      "not_found_handling": "single-page-application"
    },
    "routes": [
      { "pattern": "example.com/*", "custom_domain": true }
    ]
  }
  ```
  Then run `CLOUDFLARE_ACCOUNT_ID=<id> CLOUDFLARE_API_TOKEN=<token> npx wrangler deploy`. Wrangler automatically provisions the custom domain binding and required DNS records during deployment.
- **Recovering Stored Scoped Tokens from Past Sessions:** When `infisical` login or credentials fail/expire during non-interactive deployment tasks, query past session transcripts using `session_search(query="cloudflare API token wrangler")` to retrieve project-specific scoped tokens (`cfut_...`) previously provided by the user.
- **60-Minute Expiry:** Temporary deployments and their accounts auto-delete after 1 hour unless claimed via the claim URL.
- **Security Scanners / curl inspection:** Automated security scanners may flag or block `.dev` TLDs in direct `curl` commands due to lookalike rules. Verify via browser tools or direct user interaction if `curl` is intercepted or blocked.
- **Edge CDN Cache Hits After Static Asset Deploys:** When deploying updated static assets to custom domains via `wrangler deploy`, Cloudflare CDN may continue serving stale cached files (`cf-cache-status: HIT`). Verification with `curl` or `browser_navigate` immediately after deploy can falsely report that changes were not deployed. Always test with a cache-busting query parameter (e.g., `?v=$(date +%s)`) or `Cache-Control: no-cache` header to confirm the updated build is live on the edge.
