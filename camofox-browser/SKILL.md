---
name: camofox-browser
description: Use when using or debugging the local Camofox browser.
version: 1.0.0
author: damien
license: MIT
metadata:
  hermes:
    tags: [browser, camoufox, scraping]
    related_skills: [hermes-agent]
---

# Camofox browser daemon

## When to Use

Load when the task involves agentic browsing through the local Camofox daemon — checking whether it works, using its REST API directly, or routing Hermes `browser_*` tools to it.

A local service at `http://localhost:9377` (repo `~/camofox-browser/server.js`, systemd user unit `camofox-browser.service`) wraps headless Camoufox (anti-fingerprint Firefox) for agentic browsing. Hermes can route its native `browser_*` tools to it (config: `browser.cloud_provider: camofox`), but the REST API is also usable directly from `terminal`/`execute_code` when those tools are unavailable or a scripted flow is better.

**Routing check before you assume Camofox is in the loop.** `CAMOFOX_URL` being set in `~/.hermes/.env` does NOT mean native browser calls use it. As of 2026-11-02 `~/.hermes/config.yaml` carries `browser.cloud_provider: local`, and an explicit provider wins over the environment variable, so `browser_*` goes through Browser Use CLI (`browser_exec` / headless Chrome at `AGENT_BROWSER_EXECUTABLE_PATH`) with a normal headless fingerprint. Read the config value first, and state which engine you are on when answering "is Camofox being used" — the daemon can be healthy and idle at the same time. Switch to Camofox when a site actually challenges the headless fingerprint, not preemptively.

## Health check

`curl -s http://localhost:9377/health` — reports status and `browserConnected`. If the service is down: `systemctl --user status camofox-browser.service`.

## API quick reference

- `POST /tabs` — body `{userId, sessionKey, url?}`. Both `userId` and `sessionKey` are REQUIRED (a bare `{url}` returns 400). `sessionKey` groups tabs; opening a tab under a new `userId` creates the session lazily. Returns `{tabId, url}`.
- `GET /tabs/:tabId/snapshot?userId=...` — `userId` is a REQUIRED query param (missing it returns 400, not 404). Returns `{url, snapshot, refsCount, truncated, totalChars}` where `snapshot` is an accessibility-tree YAML text. `offset=N` returns a cached window of the last snapshot; `includeScreenshot=true` adds a base64 PNG.
- `DELETE /tabs/:tabId` — body `{userId}`. Returns `{ok: true}` even if the tab was already gone.
- `DELETE /sessions/:userId` — closes the whole session (all tabs) and frees the browser context.
- Per-session and global tab caps exist (HTTP 429 when hit) — close tabs/groups when done instead of opening a new `userId` per task.

## Test-drive pattern

Before declaring the service working or broken, run a full round-trip in one script: open tab → snapshot (assert non-empty content) → delete tab → delete session. Then confirm in `journalctl --user -u camofox-browser.service` that the requests landed with 200s — the service's request log distinguishes a working-but-idle daemon from one nobody is calling.

## Pitfalls

- A 400 on `/tabs` or `/snapshot` is almost always a MISSING `userId`/`sessionKey`, not a bad URL — check the body/query before suspecting the browser.
- `/health` alone does not prove browsing works; only an actual tab open+snapshot round-trip does. Report the round-trip result, not the health check, when the user asks 'does it still work'.
