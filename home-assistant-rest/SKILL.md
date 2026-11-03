---
name: home-assistant-rest
description: "Use when controlling Home Assistant devices via REST API."
version: 1.0.0
author: jason
license: MIT
tags: [home-assistant, smart-home, rest-api]
metadata:
  hermes:
    tags: [home-assistant, smart-home, rest-api]
    related_skills: [home-assistant-hermes-voice-pipeline]
---

# Home Assistant REST control from Hermes

## When to Use

Any ad-hoc smart-home command from a session: turn lights on/off, check a sensor or media player state, call a service. For the voice pipeline itself use `home-assistant-hermes-voice-pipeline`.

## Procedure

1. Source the token — it is not in the environment or config.yaml:

   ```
   HASS_TOKEN=$(grep HASS_TOKEN ~/.hermes/profiles/voice/.env | cut -d= -f2)
   HASS_URL="http://127.0.0.1:8123"
   ```

2. Find the entity: `GET $HASS_URL/api/states`, filter by room/keyword in Python. Room lights have a group entity `light.<room>_<room>` that fans out to every lamp in the room — prefer it over individual `light.<room>_<room>_lamp_N` entities.
3. Call the service: `POST $HASS_URL/api/services/light/turn_on` with JSON `{"entity_id": ...}` and `Authorization: Bearer $HASS_TOKEN`.
4. Verify: `GET $HASS_URL/api/states/<entity>` and check `state` is what you expect.

## Fallback when no HASS_TOKEN works: Hue Bridge v1 API directly

If the token from `profiles/voice/.env` is missing or 401s, and the target is a Hue light, skip HA auth entirely: read the bridge key HA already stores.

```bash
python3 -c 'import json; e=[x for x in json.load(open("~/home-assistant/config/.storage/core.config_entries"))["data"]["entries"] if x["domain"]=="hue"][0]; print(e["data"]["host"], e["data"]["api_key"])'
curl -s http://<bridge-ip>/api/<api_key>/groups   # rooms match HA room names
```

Judge success by the group's `any_on`/`all_on`, not by per-bulb `reachable` (unreachable bulbs are switched off at the wall, not broken). Endpoint quick reference: references/bridge-v1-api.md.

## Pitfalls

- **Never scrape tokens from `~/home-assistant/config/.storage/auth`.** Those entries are refresh-token records, not access tokens; using them as a Bearer header returns 401 and burns several tool calls. The `.env` token is the only working one.
- **A service POST returning an empty body is success, not failure** — HA sends no JSON back. Always confirm via a state GET afterward instead of judging by response body.
- **HA runs in podman with `--network host`**, so `127.0.0.1:8123` works from the host without any port mapping.
