# Hue Bridge v1 (classic) REST API quick reference

Base: `http://<bridge-ip>/api/<api_key>` — no auth headers, key in the path.

## Endpoints

- `GET /lights` — all bulbs: `name`, `state.on`, `state.bri` (1-254), `state.reachable`, `type`
- `PUT /lights/<id>/state` with `{"on": true, "bri": 200}` — control one bulb
- `GET /groups` — rooms/zones: `name`, `lights` (id list), `state.any_on`, `state.all_on`
- `GET /groups/<gid>` — full group state
- `PUT /groups/<gid>/action` with `{"on": true}` — control whole room
- `GET /scenes` — scene list per group

## Retrieving credentials

Home Assistant stores them once the Hue integration is configured: `~/home-assistant/config/.storage/core.config_entries` → entries where `domain == "hue"` → `data.host` (bridge IP) and `data.api_key`.

## Gotchas

- `reachable: false` bulbs ignore commands silently; the group PUT still returns success. Check group `any_on` after writing.
- Brightness is 1-254 (`bri`), not percent.
- No pairing ceremony needed when a key already exists — do not fall back to openhue's button-press setup while this path works.