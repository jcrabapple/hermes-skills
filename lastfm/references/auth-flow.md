# Last.fm Auth Flow — Setting Up Write Operations

Write operations (scrobble, love, now-playing, unlove) require a session key. This is a one-time setup per user.

## Prerequisites

You need:
- `LASTFM_API_KEY` — your API key (already in Infisical)
- `LASTFM_API_SECRET` — your shared secret (add to Infisical)

If `LASTFM_API_SECRET` is not yet in Infisical, add it:
```bash
eval "$(infisical-login)"
TOKEN="$INFISICAL_TOKEN"
curl -s -X POST "https://app.infisical.com/api/v3/secrets/raw/LASTFM_API_SECRET" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"workspaceId":"af3b8a09-35ab-4acc-b0ea-c4ef2201eb29","environment":"dev","secretValue":"YOUR_SECRET_HERE","type":"shared"}'
```

Get your shared secret from https://www.last.fm/api/accounts (the "Shared Secret" column).

## Step 1 — Get a token

```python
import os, requests, hashlib

API_KEY = os.environ["LASTFM_API_KEY"]
API_SECRET = os.environ["LASTFM_API_SECRET"]
BASE_URL = "https://ws.audioscrobbler.com/2.0/"

# Get a token (valid for 60 minutes)
r = requests.get(BASE_URL, params={
    "method": "auth.gettoken",
    "api_key": API_KEY,
    "format": "json"
})
token = r.json()["token"]
print(f"Token: {token}")
```

## Step 2 — User authorizes the token

The user must visit this URL in a browser and approve:

```
https://www.last.fm/api/auth/?api_key=YOUR_API_KEY&token=YOUR_TOKEN
```

Wait for the user to confirm they've approved it before proceeding.

## Step 3 — Exchange token for session key

```python
def sign(params, secret):
    sorted_items = sorted(params.items())
    sig_str = "".join(f"{k}{v}" for k, v in sorted_items) + secret
    return hashlib.md5(sig_str.encode("utf-8")).hexdigest()

params = {
    "method": "auth.getsession",
    "api_key": API_KEY,
    "token": token,
}
params["api_sig"] = sign(params, API_SECRET)
params["format"] = "json"

r = requests.get(BASE_URL, params=params)
session_key = r.json()["session"]["key"]
print(f"Session key: {session_key}")
```

## Step 4 — Store the session key in Infisical

```bash
eval "$(infisical-login)"
TOKEN="$INFISICAL_TOKEN"
curl -s -X POST "https://app.infisical.com/api/v3/secrets/raw/LASTFM_SESSION_KEY" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"workspaceId\":\"af3b8a09-35ab-4acc-b0ea-c4ef2201eb29\",\"environment\":\"dev\",\"secretValue\":\"$SESSION_KEY\",\"type\":\"shared\"}"
```

The session key is non-expiring. You only need to do this flow once unless you revoke it.

## Alternative: Mobile session (username + password)

If the user provides their Last.fm password, you can skip the browser authorization:

```python
params = {
    "method": "auth.getmobilesession",
    "api_key": API_KEY,
    "username": "<your-lastfm-username>",
    "password": "their_password",
}
params["api_sig"] = sign(params, API_SECRET)
params["format"] = "json"

r = requests.post(BASE_URL, data=params)
session_key = r.json()["session"]["key"]
```

This is less secure (password in transit) but works for automated setups. Prefer the token flow unless automation requires it.

## Verifying the session key works

```python
# Test with a now-playing update (non-destructive)
result = lastfm_post("track.updatenowplaying",
    artist="Test Artist",
    track="Test Track"
)
print(result)  # Should return {"nowplaying": {"artist": ..., "track": ...}}
```

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| Token unauthorized (14) | User hasn't approved the token yet | Have user visit the auth URL |
| Token expired (15) | More than 60 minutes since step 1 | Get a new token |
| Invalid session key (9) | Session key is wrong or revoked | Redo the full auth flow |
| Invalid signature (4) | api_sig is incorrect | Check the signing algorithm — sorted params, concatenated, + secret, MD5 |
| Suspended API key (26) | API key banned | Get a new key |
