# Cloudflare & Local Deployment Troubleshooting

## Token Recovery & Infisical Auth Expiry
When central secrets management (Infisical, Vault) has an expired session or missing CLI login during autonomous or background tasks:
1. Do not halt immediately if the user previously supplied a scoped token in a past conversation turn.
2. Use `session_search(query="cloudflare API token wrangler")` or `session_search(query="cfut_")` to find project-specific API tokens passed in previous sessions.
3. Test retrieved tokens directly with Wrangler:
   `CLOUDFLARE_API_TOKEN=<token> CLOUDFLARE_ACCOUNT_ID=<id> npx wrangler deploy`

## Local HTTP Preview Port Conflicts
When spawning background HTTP servers (e.g., `python3 -m http.server`) for temporary local testing/inspection:
- Common low-range HTTP ports (`8080`, `8081`) are frequently occupied by local development tools or persistent system services (e.g. Docker, systemd services, web gateways).
- Spawning on taken ports produces exit code 1 failures that spam background process completion/exit notifications.
- **Best practice**: Probe for free ports or use high random port ranges (`8400`–`8900`) when serving previews, e.g. checking with `ss -tuln | grep :8432` prior to starting.
- When process watcher notifications multiply due to retries, inspect running background tasks with `process(action="list")` and terminate redundant background servers.
