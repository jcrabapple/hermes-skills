# Container Networking for Dynacat Custom-API Widgets

## Problem

Dynacat runs in a container (Podman/Docker). A `custom-api` widget needs to reach a local API server on the host. The default setup fails because:

- The host service binds to `127.0.0.1` (loopback is per-namespace)
- The widget URL uses `localhost` (resolves to the container's own loopback)

## Solution

### Host service: bind to `0.0.0.0`

```python
# ❌ Invisible to container
server = HTTPServer(("127.0.0.1", 8099), Handler)

# ✅ Reachable from container
server = HTTPServer(("0.0.0.0", 8099), Handler)
```

For a systemd service, pass the bind address as an argument:
```ini
ExecStart=/usr/bin/python3 /path/to/api.py 8099 0.0.0.0
```

### Dynacat config: use `host.containers.internal`

```yaml
- type: custom-api
  url: http://host.containers.internal:8099/health/summary
  cache: 5m
  update-interval: 5m
  template: |
    <div>{{ .JSON.Int "steps" }}</div>
```

`host.containers.internal` is a special DNS name that resolves to the host machine from inside Podman/Docker containers. Works with both pasta (rootless Podman default) and slirp4netns networking.

## Networking Modes

### Podman pasta (rootless default on Fedora/Aurora)

- Container gets its own network namespace
- `pasta` creates a tunnel between host and container
- Port mappings (`-p 8081:8080`) work normally
- `host.containers.internal` resolves to the host
- `127.0.0.1` inside the container = container's own loopback (NOT the host)

### Docker bridge (default)

- Standard bridge networking
- `host.docker.internal` is the Docker equivalent of `host.containers.internal`
- Same principle: host service must bind to `0.0.0.0`

### Host networking (`--network host`)

- Container shares the host network namespace
- `127.0.0.1` inside the container = host's loopback
- No need for `host.containers.internal`, just use `127.0.0.1`

## Verification

### Check container networking mode
```bash
podman inspect <container> --format '{{.HostConfig.NetworkMode}}'
```

### Test connectivity from inside the container
```bash
# Using nc (available in minimal images)
podman exec <container> /bin/sh -c \
  'printf "GET /health/summary HTTP/1.1\r\nHost: host.containers.internal\r\n\r\n" | nc -w 3 host.containers.internal 8099'

# Using wget (if available)
podman exec <container> wget -q -O - --timeout=3 http://host.containers.internal:8099/health/summary
```

### Check what the container can resolve
```bash
podman exec <container> /bin/sh -c 'getent hosts host.containers.internal'
```

## Common Patterns

### Local Python API → Dynacat widget

1. Write a Python HTTP server using `http.server` (stdlib, no deps)
2. Bind to `0.0.0.0:<port>`
3. Serve JSON endpoints
4. Create a systemd user service to keep it running
5. Reference from Dynacat as `http://host.containers.internal:<port>/<endpoint>`

### systemd service template

```ini
[Unit]
Description=Local API for Dynacat
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /path/to/api.py PORT 0.0.0.0
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now <service-name>.service
```

## the user's Setup

- Dynacat: Podman container `dynacat` on port 8081, pasta networking
- Health API: Python stdlib HTTP server on port 8099, systemd user service `google-health-api.service`
- URL from Dynacat: `http://host.containers.internal:8099/health/...`
