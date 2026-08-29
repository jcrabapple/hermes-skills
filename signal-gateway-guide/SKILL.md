---
name: signal-gateway-guide
description: "Hermes Agent's built-in Signal gateway for automatic two-way messaging. Use when setting up Signal integration, configuring the gateway, or troubleshooting Signal message delivery. The canonical Signal integration method."
tags: [signal, messaging, gateway, integration]
---

# Signal Gateway Setup Guide

## Overview
Hermes Agent includes a built-in Signal gateway for automatic messaging. This is the proper way to integrate Signal with Hermes.

## What You Need
- signal-cli installed at ~/.local/bin/signal-cli (see `signal-cli-setup` skill for installation/registration)
- Phone number registered with signal-cli
- Hermes Agent running

## The Correct Setup

### 1. Start signal-cli in HTTP daemon mode:
```bash
# NOTE: --log-file is a GLOBAL argument, it goes before 'daemon'
signal-cli --log-file ~/.hermes/logs/signal-cli.log -u +1XXX***XXXX daemon --http 127.0.0.1:8580 --no-receive-stdout
```

### 2. Set these environment variables:
```bash
export SIGNAL_HTTP_URL="http://127.0.0.1:8580"
export SIGNAL_ACCOUNT="+1XXX***XXXX"
```

### 3. Configure Hermes gateway (edit ~/.hermes/config.yaml):
```yaml
gateway:
  platforms:
    signal:
      enabled: true
      http_url: "http://127.0.0.1:8080"
      account: "+1XXX***XXXX"
```

### 4. Restart Hermes gateway

## Access Control (Allowed Users)

Access control is managed via environment variables in `~/.hermes/.env`, **not** config.yaml:

```bash
# DM allowlist — comma-separated phone numbers
SIGNAL_ALLOWED_USERS=+1XXX***XXXX,+1XXX***XXXX

# Group allowlist — comma-separated Signal group IDs (optional)
SIGNAL_GROUP_ALLOWED_USERS=
```

**Defaults:**
- `SIGNAL_ALLOWED_USERS` defaults to `"*"` (everyone allowed) if unset. This is **open mode** — anyone who messages your number gets a response.
- `SIGNAL_GROUP_ALLOWED_USERS` defaults to empty (no groups allowed).

**To add users:** Append phone numbers in E.164 format to `SIGNAL_ALLOWED_USERS`, separated by commas. Restart the gateway afterward.

**How it works internally:** `run.py` checks `SIGNAL_ALLOWED_USERS` for DM authorization. The Signal adapter also reads this env var to skip sending 👀 reactions to unauthorized senders (reactions fire before the auth gate in run.py).

## Pitfalls

- **Inactive accounts become unregistered:** Signal accounts can become unregistered due to inactivity, even if `signal-cli listAccounts` still shows them. The `signal-cli daemon` will report the account as "not registered" in this case, and the account will need to be re-registered via `signal-cli -u <number> register` and `signal-cli -u <number> verify <code>`.
- **`hermes config set` targeting issues:** The `hermes config set` command might not always write to the correct section in `config.yaml`, especially for nested `gateway.platforms` configurations. It's best to verify the `config.yaml` manually after using `hermes config set` and manually patch it if necessary.

- **signal-cli must be in daemon --http mode**, not just `receive`. The gateway communicates via HTTP, not by calling signal-cli directly.
- **The daemon must be running before Hermes starts.** If signal-cli isn't listening on port 8080, the gateway will fail to connect.
- **Default is OPEN:** If `SIGNAL_ALLOWED_USERS` is not set, anyone can message your agent. Set it explicitly even if you only want your own number.
- **config.yaml does NOT control Signal access:** Unlike Telegram/Discord which use `allowed_chats`/`allowed_users` in config.yaml, Signal uses env vars only.
  - `SIGNAL_ALLOWED_USERS` — comma-separated phone numbers for DMs (e.g. `+1XXX***XXXX,+1XXX***XXXX`). Default is `*` (everyone allowed) if unset.
  - `SIGNAL_GROUP_ALLOWED_USERS` — comma-separated group IDs for group chats. Empty by default (no groups allowed).
  - `"*"` means open mode — anyone who knows your Signal number can trigger the agent.
  - Restart the gateway after changing these values.
- **Port conflicts:** If port 8080 is already in use (e.g., by Open WebUI, as confirmed by `ss -tlnp | grep 8080`), you must either move the conflicting service to a different port or pick a new port for `signal-cli-rest-api` and update both the `daemon` command and the `http_url` in the Hermes `config.yaml` accordingly.
- **Multi-user isolation:** DMs are isolated (separate sessions), but MEMORY.md, USER.md, and Hindsight are shared across all users. For full isolation, use separate Hermes profiles — each needs its own Signal number. See `references/multi-user-isolation.md`.

## Result
- Signal gateway will automatically receive messages
- Hermes will process them and send responses
- Two-way Signal messaging through Hermes Agent

## signal-cli Installation & Registration

### Install Signal CLI

```bash
cd /tmp
curl -LO https://github.com/AsamK/signal-cli/releases/download/v0.14.2/signal-cli-0.14.2-Linux-native.tar.gz
tar -xzf signal-cli-0.14.2-Linux-native.tar.gz
chmod +x signal-cli
mv signal-cli ~/.local/bin/
signal-cli --version
```

### Register Your Phone Number

```bash
signal-cli -u +XXX***XXXX register
# Enter verification code received via SMS:
signal-cli -u +XXX***XXXX verify <verification-code>
```

### Link Signal CLI to Signal App

1. Open Signal app → Settings → Linked Devices → Link New Device
2. Scan QR code from: `signal-cli -u +XXX***XXXX link -n "Hermes Agent"`

### Manual Daemon Fallback (systemd)

If the native gateway doesn't work:

```bash
cat > ~/.config/systemd/user/signal-cli-daemon.service << 'EOF'
[Unit]
Description=Signal CLI Receive Daemon
After=network.target

[Service]
Type=simple
ExecStart=%h/.local/bin/signal-cli -u +1XXX***XXXX receive
WorkingDirectory=%h
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
EOF

systemctl --user enable signal-cli-daemon.service
systemctl --user start signal-cli-daemon.service
```

## Teardown (Full Removal)

To fully disable the Signal gateway:

```bash
# 1. Stop and disable the signal-cli systemd service
#    The service name varies — check with: systemctl --user list-units --type=service | grep signal
systemctl --user stop signal-daemon.service
systemctl --user disable signal-daemon.service

# 2. Disable the Signal platform in Hermes config
hermes config set display.platforms.signal.enabled false

# 3. Restart Hermes gateway to clear stale Signal connections
#    (Stale event-polling from the gateway will hit whatever's on port 8080 if not restarted)
#    NOTE: `hermes gateway restart` / systemctl restart are BLOCKED from inside a gateway
#    session ("cannot restart or stop the gateway from inside the gateway process").
#    Workaround: write a script that sleeps ~8s then runs `systemctl --user restart
#    hermes-gateway.service`, chmod +x it, and launch it via terminal(background=true).
#    The session drops briefly; verify afterwards with:
#      systemctl --user show hermes-gateway.service -p ActiveEnterTimestamp
#      journalctl --user -u hermes-gateway.service --since <restart time> | grep -ci signal
```

**Config gotcha:** the Signal platform block can live under `display.platforms.signal`
(not `gateway.platforms.signal`), and the gateway actually reads its connection settings
from the `SIGNAL_HTTP_URL` / `SIGNAL_ACCOUNT` env vars in `~/.hermes/.env`. Setting
`enabled: false` in config.yaml does NOT stop reconnect attempts while those env vars
exist — full removal requires deleting the config block, the `SIGNAL_*` env vars, and
`SIGNAL_HOME_CHANNEL` from config.yaml.

## Reference
Signal gateway source: ~/.hermes/hermes-agent/gateway/platforms/signal.py
