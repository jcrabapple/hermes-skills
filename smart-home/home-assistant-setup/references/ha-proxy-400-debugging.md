# Home Assistant Cloudflare & Reverse Proxy Debugging Log

## Discovery / Root Cause Summary
When exposing Home Assistant 2026.8+ via a reverse proxy (e.g. Cloudflare Tunnel, Nginx, Caddy), curl tests with proxy headers (`X-Forwarded-For`) return `HTTP 400 Bad Request`.

### Why configuration.yaml editing fails:
In Home Assistant 2026.8.0+, the legacy `http:` YAML block migration to UI/storage means `configuration.yaml` reverse proxy directives (`use_x_forwarded_for: true`, `trusted_proxies: [...]`) are ignored.

In container logs, HA reports:
`ERROR (MainThread) [homeassistant.components.http.forwarded] A request from a reverse proxy was received from 127.0.0.1, but your HTTP integration is not set-up for reverse proxies`

### Internal Storage Schema
The configuration lives in `.storage/http` relative to the config directory:

```json
{
    "version": 2,
    "minor_version": 2,
    "key": "http",
    "data": {
        "stable": {
            "server_port": 8123,
            "ip_ban_enabled": true,
            "ssl_profile": "modern",
            "cors_allowed_origins": [
                "https://cast.home-assistant.io"
            ],
            "login_attempts_threshold": -1,
            "use_x_frame_options": true,
            "use_x_forwarded_for": true,
            "trusted_proxies": [
                "127.0.0.1"
            ],
            "created_at": "2026-08-06T13:13:21.583038+00:00",
            "error": null,
            "error_message": null
        },
        "pending": null,
        "yaml_migration_done": true
    }
}
```
Setting `use_x_forwarded_for: true` and `trusted_proxies: ["127.0.0.1"]` inside `data.stable` fixes proxy requests immediately upon service restart.
