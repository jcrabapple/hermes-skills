# Hermes Browser Tool on Aurora — Flatpak Shim Failure Mode

The Hermes browser tool (`browser_navigate`, `browser_snapshot`, etc.) auto-launches a
local Chrome/Chromium binary by searching `PATH` for `google-chrome`, `chromium`,
`chromium-browser`, or `chrome` in that order. On Aurora the first match is
**always** `~/.local/bin/google-chrome`, which is a 2-line Flatpak shim:

```bash
#!/bin/bash
exec flatpak run com.google.Chrome "$@"
```

If the `com.google.Chrome` Flatpak ref is **not** installed, the shim fails with:

```
Auto-launch failed: Chrome exited early (exit code: 1) without writing DevToolsActivePort
(also tried parsing stderr) Chrome exited before providing DevTools URL
Chrome stderr:
  error: app/com.google.Chrome/x86_64/master not installed
```

This is **silent infrastructure failure** — no `command not found`, just a
process exit. The agent reports it as "Chrome exited" and the user sees
"browser tool errors" in cron reports.

## Why this happens

Aurora ships the `google-chrome` shim expecting users to install the
`com.google.Chrome` Flatpak from Flathub. If you never ran
`flatpak install flathub com.google.Chrome`, the shim dangles. The browser
tool's auto-detection (`browser_tool.py:3611-3616`) finds the shim first
because it comes before `chromium-browser` in `shutil.which()` order.

## Cron jobs are the main victim

`new-ai-models-monitor`, `topic-monitor`, and most other web-scraping crons
default to `browser_navigate` first. They handle the failure by falling back
to `web_extract` / `curl`, but each failed `browser_navigate` wastes one
tool call + ~30s of timeout.

Observed failure pattern (recurring since at least May 2026):
- `browser_navigate` → Chrome launch error
- Agent retries with `web_extract` → succeeds
- Net cost: ~30s + 1 extra tool call per job

## Diagnostic recipe (run these in order)

```bash
# 1. Confirm the shim is what's being found
which google-chrome chromium chromium-browser
# Expect: ~/.local/bin/google-chrome (the broken shim)

# 2. See the actual error
google-chrome --version
# Expect: error: app/com.google.Chrome/x86_64/master not installed
# (or: "Google Chrome <ver>" if the flatpak is installed)

# 3. Check the shim source — it should be 2 lines
cat ~/.local/bin/google-chrome
# Expect:
#   #!/bin/bash
#   exec flatpak run com.google.Chrome "$@"

# 4. Check what's in the toolbox(es) where cron jobs actually run
toolbox run --container cicada bash -c \
  'which chromium-browser; /usr/bin/chromium-browser --version'
# Cicada has Chromium 148.x — fully working alternative

# 5. Check what's installed
flatpak list | grep -i chrome
# If empty → fix is "install Chrome flatpak"
# If shows "Google Chrome com.google.Chrome ..." → shim should work
```

## Three fixes (try in this order)

### Option A — Route through Camofox (PREFERRED)

Camofox is a Firefox-based browser server with anti-fingerprinting that
the user prefers over local Chrome. It's already running as a systemd user
unit; you just need to tell the Hermes browser tool about it.

```bash
# Verify the server is up
systemctl --user status camofox-browser
curl -s http://localhost:9377/health  # → HTTP 200
```

Add to `~/.hermes/.env`:

```bash
# Camofox browser server (Firefox with anti-fingerprinting) — preferred over local Chrome
CAMOFOX_URL=http://localhost:9377
```

The browser tool's routing check (`browser_tool.py:3603+`) walks through:
`AGENT_BROWSER_EXECUTABLE_PATH` → `CAMOFOX_URL` → `shutil.which()`. With
`CAMOFOX_URL` set, the tool routes all `browser_navigate` / `browser_snapshot`
calls through Camofox's REST API. The `browser.camofox` block in
`config.yaml` only controls **session persistence** (user_id, session_key,
adopt_existing_tab) — leave it empty and the tool auto-generates
`userId=hermes_<uuid10>` per session.

**Why this is the right default:**
- Reachable from both host and `cicada` toolbox (`http://localhost:9377`
  works in both — toolbox sees host services via the loopback bridge)
- Firefox with anti-fingerprinting evades Cloudflare/bot detection that
  Chrome triggers
- Uses Firefox that ships with `camofox-browser`; no host Chrome install
  needed
- Active service: 1+ week uptime, healthy

**Troubleshooting:**

```bash
# Restart if a tab is stuck
systemctl --user restart camofox-browser

# Confirm /tabs responds
curl -s http://localhost:9377/tabs
# Expect: {"running": true, "tabs": [...]}

# Clear stuck tabs
curl -s -X POST http://localhost:9377/tabs -H "Content-Type: application/json" \
  -d '{"userId":"hermes_0000000000","sessionKey":"clear","url":"about:blank"}' \
  >/dev/null && curl -s -X DELETE http://localhost:9377/tabs/hermes_0000000000
```

### Option B — Install the Chrome Flatpak (fallback)

Restores the original design intent — the shim then works as the Flatpak
runner. Use this as a fallback if Camofox is down.

```bash
flatpak install --user --noninteractive flathub com.google.Chrome
google-chrome --version
# Should print: Google Chrome 149.0.x.x
```

Side effects:
- Adds ~300 MB to `~/.local/share/flatpak/`
- Chrome's Optimization Guide leaks `model.tflite` files into
  `/run/user/1000/.flatpak/com.google.Chrome/tmp/` (see main `aurora` SKILL.md
  pitfall #4). Plan to disable at `chrome://flags` or schedule a cleanup cron.

### Option C — Set `AGENT_BROWSER_EXECUTABLE_PATH` (cicada-only fix)

The browser tool's official escape hatch (`browser_tool.py:3603-3608`) — an
env var checked **before** `shutil.which()`. The trick is picking a path that
exists in **both** the host and every toolbox the agent runs in.

Add to `~/.hermes/.env`:

```bash
# Browser tool: prefer working Chromium in cicada toolbox
AGENT_BROWSER_EXECUTABLE_PATH=/usr/bin/chromium-browser
```

Behavior:
- **Cicada toolbox (where cron jobs run)**: file exists → uses Chromium 148
- **Host Aurora**: file doesn't exist → falls through to `shutil.which()` →
  finds the broken shim → still broken on host

So Option C alone only fixes cron jobs. Combine with Option B (or default
to Option A) for a complete fix.

## Why "just replace the shim" is risky

`~/.local/bin/google-chrome` is in `PATH` ahead of system binaries. Pointing
it at `/usr/bin/chromium-browser` (host path) breaks cron jobs that run
inside `cicada` (different mount namespace, different binaries). Pointing it
at a host path also creates confusion when debugging — `which google-chrome`
no longer means what it says.

## Verification (run after either fix)

```bash
# Confirm the shim now works
google-chrome --version
# Expect: Google Chrome 149.0.x.x

# Confirm the env var takes effect inside cicada
toolbox run --container cicada bash -c \
  'AGENT_BROWSER_EXECUTABLE_PATH=/usr/bin/chromium-browser \
   python3 -c "import os; \
   assert os.path.isfile(os.environ[\"AGENT_BROWSER_EXECUTABLE_PATH\"]), \
   print(\"env var points to real file\")"'

# End-to-end headless render test
toolbox run --container cicada /usr/bin/chromium-browser \
  --headless --disable-gpu --no-sandbox --dump-dom https://example.com \
  2>/dev/null | grep -o '<title>[^<]*</title>'
# Expect: <title>Example Domain</title>
```

Browser tool recovery takes effect on the **next session start** (`.env` is
read at agent boot, not per-turn).

## Related pitfalls in this skill

- See main SKILL.md "Common Pitfalls" #4 — Flatpak tmpfs leaks from Chrome
  Optimization Guide. Becomes more relevant after Option A above.
- See main SKILL.md "Flatpak apps are sandboxed" — Chrome flatpak needs
  Flatpak portal permissions for filesystem access if used by the agent
  on private URLs.
