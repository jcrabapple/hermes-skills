# Mattermost API Helper Snippets

Useful Python snippets for managing Mattermost via REST API v4.

## Bot Account & Token Creation

```python
import json, urllib.request

base = "http://localhost:8065/api/v4"

def mm_api_call(endpoint, data=None, token=None, method="GET"):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(f"{base}{endpoint}", data=body, headers=headers, method=method)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read()) if r.status != 204 else None

# Login as admin
admin_resp = mm_api_call("/users/login", data={"login_id": "jason", "password": "<admin_pass>"}, method="POST")

# Create Bot
bot = mm_api_call("/bots", data={"username": "hermes", "display_name": "Hermes Agent"}, token=admin_token, method="POST")

# Generate Token
token_info = mm_api_call(f"/users/{bot['user_id']}/tokens", data={"description": "Hermes Gateway"}, token=admin_token, method="POST")
print("Bot Token:", token_info["token"])
```
