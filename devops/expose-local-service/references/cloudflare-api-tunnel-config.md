# Cloudflare API — Manage Remote (Dashboard) Tunnel Config Programmatically

When a tunnel is remote-managed (dashboard-created), editing the local
`config.yml` has no effect. Instead, use the Cloudflare API to GET and PUT
the tunnel's ingress configuration directly. The tunnel connector picks up
the new config on its next heartbeat (typically within 5 seconds) — no
restart needed.

## Prerequisites

The `cert.pem` file in `~/.cloudflared/` contains an Argo Tunnel token
with the account ID and API token embedded. Extract them:

```bash
python3 -c "
import base64, json, sys
# Read the token between the BEGIN/END markers
with open('$HOME/.cloudflared/cert.pem') as f:
    lines = f.readlines()
token_body = ''.join(l.strip() for l in lines if 'BEGIN' not in l and 'END' not in l)
decoded = json.loads(base64.b64decode(token_body))
print('ACCOUNT_ID=' + decoded['accountID'])
print('API_TOKEN=' + decoded['apiToken'])
"
```

This embedded token is the reliable credential for account-level
`tunnel`/`cfd_tunnel` API calls. A narrowly-scoped `CLOUDFLARE_API_TOKEN`
exported from Infisical may authenticate yet list **zero accounts** — don't
conclude the account is empty; fall back to the cert.pem token.

## Step 1: Route DNS to the Tunnel

```bash
cloudflared tunnel route dns <tunnel-name-or-uuid> <subdomain.yourdomain.com>
```

This creates the CNAME record pointing to the tunnel's `*.cfargotunnel.com`
hostname. Safe to run even if the tunnel is remote-managed — DNS routing is
separate from the ingress config.

## Step 2: GET the Current Tunnel Config

```bash
ACCOUNT_ID="<from-cert.pem>"
TUNNEL_ID="<tunnel-uuid>"
API_TOKEN="<from-cert.pem>"

curl -s "https://api.cloudflare.com/client/v4/accounts/${ACCOUNT_ID}/cfd_tunnel/${TUNNEL_ID}/configurations" \
  -H "Authorization: Bearer ${API_TOKEN}" \
  -H "Content-Type: application/json" | python3 -m json.tool
```

The response includes a `config.ingress` array with all existing hostname →
service mappings, plus a `version` number. Note the version — it increments
on each PUT.

## Step 3: PUT the Updated Config

Add the new hostname entry **before** the `http_status:404` catch-all rule:

```bash
curl -s -X PUT "https://api.cloudflare.com/client/v4/accounts/${ACCOUNT_ID}/cfd_tunnel/${TUNNEL_ID}/configurations" \
  -H "Authorization: Bearer ${API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "ingress": [
        {"hostname": "existing1.example.com", "service": "http://127.0.0.1:5000", "originRequest": {}},
        {"hostname": "new-subdomain.example.com", "service": "http://127.0.0.1:8087"},
        {"service": "http_status:404", "originRequest": {}}
      ],
      "warp-routing": {"enabled": false}
    }
  }' | python3 -m json.tool
```

**Critical:** Include ALL existing ingress rules in the PUT body — it's a
full replacement, not a patch. Omitting an existing rule deletes it.

**Ingress rule ordering matters:** The catch-all `http_status:404` must be
last. Path-specific rules (e.g. `{"hostname": "...", "path": "/gw/*"}`)
must come before the bare hostname rule for the same domain.

## Step 4: Verify

```bash
sleep 5
curl -s -o /dev/null -w "%{http_code}" https://<subdomain.yourdomain.com>/
```

The tunnel picks up the new config automatically. Check cloudflared logs for
`"Updated to new configuration"` with the new version number to confirm.

## When to Use This vs. Creating a New Tunnel

- **Use API update** when: you already have a tunnel running on this host
  with spare capacity, and you just need to add one hostname. Fast, no new
  systemd service or tunnel credentials to manage.
- **Create new tunnel** when: the service is independent, might be moved to
  a different host, or you want isolation (taking down one tunnel doesn't
  affect the other service).

## Reference

- Cloudflare API docs: https://developers.cloudflare.com/api/resources/cloudflare_tunnel/
- Endpoint: `PUT /accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations`
