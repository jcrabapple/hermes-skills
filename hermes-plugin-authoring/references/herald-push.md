# herald-push plugin + Herald Android client

Third-party plugin (Giton22/hermes-herald-push) that pairs the Hermes gateway with the Herald Android
client (Giton22/herald) for push notifications and phone tools.

## What it does

- **Push (g2p):** bot messages, cron-run summaries, and pings pushed to the phone over ntfy when the
  phone cannot reach the gateway. Every envelope is E2E-encrypted (ECDH P-256 + AES-256-GCM) and signed;
  the ntfy server sees only opaque blobs. Default server `https://ntfy.sh`; the phone supplies the server
  at registration and the plugin validates it as an https origin only.
- **Phone tools (p2g-adjacent):** 12 `phone_*` tools (battery, network, sound/DND, alarm, screen time,
  open URL, clipboard, location, geofence, calendar, contacts, health). All OFF until the user enables
  them per-tool in Herald; state-changing tools ask on the phone first. Tools the phone has off are not
  even offered to the agent.
- **Approvals from push: NOT supported.** Reply/approve still needs the live dashboard socket
  (reply_topic is reserved in the protocol, unimplemented).

## Install / pairing flow

- Herald installs/updates the plugin itself via `plugins.manage` at a pinned commit when the user turns
  on Settings → Notifications anywhere. A manual path works too: `hermes plugins install` from the git
  URL or plain clone + adopt.
- Registration happens ONLY over the authenticated dashboard socket: Herald calls the plugin's
  `herald-push` slash command with `register <json>` (device_id, name, server, topics, key pubs). The
  command fails closed outside the dashboard process and refuses messaging-platform sessions.
- The plugin's watcher polls each profile's `state.db` for new final bot replies (replies older than
  15 min and silence tokens are not pushed) and reads cron output files, so cron jobs keep their own
  delivery targets — push is additive to Telegram/Discord delivery.

## Pitfalls

- `phone.py` patches `tools.registry.registry._generation` in-process so new tools appear without a
  restart. Legitimate, but re-check after Hermes core upgrades that touch tool registration.
- One phone identity serves one gateway; switching gateways retires the keys/topics.
- Keys live under `<hermes-home>/plugin-data/herald-push/`, mode 0600, guarded by a file lock so only
  the dashboard/messaging-gateway process runs the watcher — never a one-shot chat.
