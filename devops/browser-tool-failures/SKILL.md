---
name: browser-tool-failures
description: Diagnose and fix browser_navigate / browser_snapshot / browser_click failures in Hermes Agent on Aurora Linux. Use when browser tools fail with "Chrome exited early", "Auto-launch failed", "DevTools URL" errors, "app/com.google.Chrome/x86_64/master not installed", or return empty content. Covers Camofox routing, Flatpak Chrome, and the cicada toolbox Chromium fallback.
tags: [browser, debug, aurora, hermes, troubleshooting, devops]
---

# Browser Tool Failures on Aurora

## Quick diagnosis (run in order)

1. **Test the local Chrome shim:**
   ```bash
   google-chrome --version 2>&1
   ```
   If you see `error: app/com.google.Chrome/x86_64/master not installed`, the Flatpak shim at `~/.local/bin/google-chrome` is broken (the Chrome Flatpak ref isn't installed even though `flatpak` itself is).

2. **Test Camofox (preferred path):**
   ```bash
   curl -s -w "%{http_code}\n" -o /dev/null --max-time 3 http://localhost:9377/health
   ```
   Should return `200`. Server runs as `camofox-browser.service` (systemd user unit) on **port 9377**, not 9382. Health endpoint at `/health`, tabs at `/tabs`.

3. **Test Chromium in cicada toolbox (cron jobs run here):**
   ```bash
   toolbox run --container cicada /usr/bin/chromium-browser --version
   ```
   Should return something like `Chromium 148.0.7778.96 Built from source for Fedora release 42 (Adams)`.

4. **Check the active browser routing:**
   ```bash
   grep -E "CAMOFOX_URL|AGENT_BROWSER_EXECUTABLE_PATH" ~/.hermes/.env
   ```
   The browser tool checks in this order (`browser_tool.py:3603+`):
   1. `AGENT_BROWSER_EXECUTABLE_PATH` env var — explicit binary override
   2. `CAMOFOX_URL` env var — routes through Camofox REST API
   3. `shutil.which("google-chrome")` then `chromium` then `chromium-browser` then `chrome` — local binary

## Common causes and fixes

### Symptom: "Auto-launch failed: Chrome exited early... app/com.google.Chrome/x86_64/master not installed"

**Cause:** The shim at `~/.local/bin/google-chrome` is a 2-line bash script (`exec flatpak run com.google.Chrome "$@"`). It needs the Chrome Flatpak installed. Without it, the shim silently fails.

**Fix options (in order of preference):**

- **Switch to Camofox** (preferred — no Chrome needed):
  ```
  # Add to ~/.hermes/.env
  CAMOFOX_URL=http://localhost:9377
  ```
  Restart session to take effect (.env is read at session start, not per-turn).

- **Install Chrome Flatpak** (the original intent of the shim):
  ```bash
  flatpak install flathub com.google.Chrome
  ```
  ~1GB download. Takes effect immediately.

- **Point at Chromium binary explicitly:**
  ```
  AGENT_BROWSER_EXECUTABLE_PATH=/usr/bin/chromium-browser
  ```
  This works inside the `cicada` toolbox where the binary exists. On the host Aurora, the file doesn't exist → the env var is a no-op and the code falls through to the next check.

### Symptom: Browser works in interactive TUI but cron jobs fail

**Cause:** Cron jobs run inside the `cicada` toolbox. The broken `google-chrome` shim is bind-mounted from the host and fails in the toolbox too. Camofox server (port 9377) IS reachable from inside the toolbox via `localhost`.

**Fix:** Make sure `CAMOFOX_URL=http://localhost:9377` is in `~/.hermes/.env` (the bind-mounted file is the same in both envs). Verify with:
```bash
toolbox run --container cicada curl -s -o /dev/null -w "%{http_code}\n" http://localhost:9377/health
```

### Symptom: "userId and sessionKey required" (testing Camofox directly with curl)

**Cause:** Camofox requires both fields in the POST body when opening a tab. The browser tool auto-generates them — see `browser_camofox.py:328` for the format.

**Fix for manual testing:** Mimic the auto-generation:
```bash
USER_ID="hermes_$(python3 -c 'import uuid; print(uuid.uuid4().hex[:10])')"
SESSION_KEY="task_smoketest_$(date +%s)"
curl -X POST "http://localhost:9377/tabs" \
  -H "Content-Type: application/json" \
  -d "{\"userId\":\"$USER_ID\",\"sessionKey\":\"$SESSION_KEY\",\"url\":\"https://example.com\"}"
```

### Symptom: Navigation returns HTTP 500 "Version information not found at ~/.cache/camoufox/version.json"

**Cause:** The Camoufox browser binary was never downloaded. The Node `camoufox-js` server reads `~/.cache/camoufox/version.json` to know the installed browser version; when that file is absent, every tab launch fails with 500. The health endpoint shows `{"ok":true,"browserConnected":false,"browserRunning":false}` and the server log repeats `FileNotFoundError: Version information not found... Please run `camoufox fetch` to install.`

**Diagnosis:**
```bash
curl -s http://localhost:9377/health   # browserConnected:false, browserRunning:false
ls ~/.cache/camoufox/version.json      # missing
```

**Fix (use the Node CLI, NOT the Python `camoufox` CLI):**
```bash
cd ~/camofox-browser
node node_modules/.bin/camoufox-js fetch     # downloads the browser + writes version.json
systemctl --user restart camofox-browser.service
curl -s http://localhost:9377/health          # should show browserRunning:true
```

**Why the Python CLI doesn't fix it:** The `camoufox` Python package (`~/.local/bin/camoufox`, v0.5.4) uses a *different* install marker (`.0.5_FLAG` + `config.json`) than the Node `camoufox-js` server (v0.8.x, which reads `version.json`). They share `~/.cache/camoufox/` but have incompatible versioning schemes. The error's suggestion to run "`camoufox fetch`" refers to the Node package's own fetch, not the Python binary. Always run the fetch from inside `~/camofox-browser` via `node node_modules/.bin/camoufox-js fetch`.

## Camofox cannot execute JavaScript

**Symptom:** SvelteKit/React/Vue app loads but stays on the SSR-rendered loading screen. `browser_snapshot` shows minimal content. No console errors visible.

**Root cause:** The Camofox browser tool renders SSR HTML but does not execute client-side JavaScript. SvelteKit hydration, React hydration, Vue mounting — none of these run. The page appears frozen in its server-rendered state.

**This is a tool limitation, not an app bug.** Do NOT disable SSR or change app code to work around it.

**Verification alternative:** Use `curl` to verify HTML is served and scripts are present:
```bash
curl -s http://localhost:PORT/ | grep '<script'
curl -s -o /dev/null -w "%http_code}" http://localhost:PORT/
```

Then have the user test in a real browser (Chrome, Firefox, Safari). This is the only way to verify JS hydration and interactive app functionality.

## Fallback chain on Aurora

1. **Camofox** (Firefox with anti-fingerprinting) — active when `CAMOFOX_URL` is set. Best for bot-detection-heavy sites.
2. **Chrome 149 Flatpak** at `~/.local/bin/google-chrome` — only if Chrome Flatpak is installed.
3. **Chromium 148** in `cicada` toolbox at `/usr/bin/chromium-browser` — only inside the toolbox.
4. **`web_extract` / `curl`** — last resort. No JS rendering, no fingerprint evasion.

`.env` env vars are read at **session start**, not per-turn. Restart the session after changes.

## Key file locations

- `~/.hermes/.env` — `CAMOFOX_URL` and `AGENT_BROWSER_EXECUTABLE_PATH` live here
- `~/.local/bin/google-chrome` — 2-line Flatpak shim; harmless once Chrome Flatpak is installed
- `~/camofox-browser/server.js` — Camofox server source (Node + camoufox-js + playwright-core)
- `~/.config/systemd/user/camofox-browser.service` — Camofox systemd unit
- `~/.hermes/hermes-agent/tools/browser_tool.py:3603+` — the routing logic
- `~/.hermes/hermes-agent/tools/browser_camofox.py:328` — auto-generated `userId` format (`hermes_<uuid10>`)
