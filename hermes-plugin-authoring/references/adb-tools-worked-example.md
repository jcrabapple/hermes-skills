# ADB Tools Plugin — Worked Example

The `~/projects/hermes-adb/` plugin is a reference example of a subprocess-based
(local binary) plugin, distinct from the HTTP-API pattern in the NanoGPT example.

## Structure

```
hermes-adb/
├── plugin.yaml          ← name: hermes-adb, kind: standalone
├── __init__.py          ← register() — wires 7 ADB tools
├── after-install.md     ← Post-install setup guide
└── .env.example         ← ANDROID_HOME + ADB_PATH overrides
```

## Key Pattern Differences from HTTP-API Plugins

### 1. Local binary discovery (`_get_adb()`)

Instead of injecting an API key into HTTP headers, this plugin resolves the
`adb` binary path from env vars with a fallback chain:

```python
def _get_adb() -> str:
    explicit = os.getenv("ADB_PATH")
    if explicit and os.path.isfile(explicit):
        return explicit
    android_home = os.getenv("ANDROID_HOME", os.path.expanduser("~/Android/Sdk"))
    default = os.path.join(android_home, "platform-tools", "adb")
    if os.path.isfile(default):
        return default
    return "adb"  # Last resort: hope it's on PATH
```

`check_fn` gates on whether the binary actually exists on disk:

```python
def _check_fn() -> bool:
    return os.path.isfile(_get_adb())
```

### 2. Subprocess-based tool handlers

Tools call `subprocess.run()` against the resolved adb binary rather than
`requests.post()`. The `_run_adb()` helper centralizes device targeting,
timeout handling, and error capture:

```python
def _run_adb(args, device=None, timeout=30, capture=True):
    cmd = [_get_adb()] + _adb_device_arg(device) + args
    result = subprocess.run(cmd, capture_output=capture, text=True, timeout=timeout)
    return result.returncode, result.stdout.strip(), result.stderr.strip()
```

All seven handlers return `json.dumps({"success": bool, ...})` — same contract
as HTTP-API tools, so the agent can't tell the difference.

### 3. Optional device targeting

Every tool accepts an optional `device` serial parameter. When omitted, tools
auto-detect the single connected device via `_get_default_device()`:

```python
def _get_default_device() -> str | None:
    code, out, _ = _run_adb(["devices"])
    lines = out.split("\n")[1:]
    devices = [l.split("\t")[0] for l in lines if l.strip() and "\tdevice" in l]
    return devices[0] if len(devices) == 1 else None
```

If 0 or 2+ devices are connected, tools return an error telling the user to
specify a device explicitly.

### 4. File-producing tools

`adb_screenshot` captures to the device's sdcard, pulls to a local temp file,
and cleans up the remote copy. It returns the local path so Hermes can feed it
to `vision_analyze`:

```python
remote_path = "/sdcard/hermes_screenshot.png"
_run_adb(["shell", "screencap", "-p", remote_path], device=device)
_run_adb(["pull", remote_path, local_path], device=device)
_run_adb(["shell", "rm", remote_path], device=device)  # cleanup
```

### 5. Logcat with filter expressions

`adb_logcat` supports standard logcat filter syntax (e.g., `AndroidRuntime:E *:S`
for crash stacktraces). The filter string is shell-split with `shlex.split()` so
multi-word filters work correctly:

```python
args = ["logcat", "-d", "-t", str(lines)]
if filter:
    args.extend(shlex.split(filter))
```

## Tools Registered

| Tool | Key Parameters |
|------|---------------|
| `adb_devices` | (none) |
| `adb_install` | `apk_path`, `device?`, `reinstall?`, `grant_permissions?` |
| `adb_screenshot` | `device?`, `output_path?` |
| `adb_logcat` | `device?`, `lines?`, `filter?`, `clear?` |
| `adb_shell` | `command`, `device?` |
| `adb_uninstall` | `package`, `device?`, `keep_data?` |
| `adb_packages` | `device?`, `filter?`, `third_party_only?` |

## Canonical Workflow

```
Build → Install → Screenshot → Vision-verify

1. terminal("./gradlew assembleDebug", workdir="~/projects/hermes-android")
2. adb_install(apk_path="app/build/outputs/apk/debug/app-debug.apk")
3. adb_screenshot()  → returns {"screenshot_path": "/tmp/hermes_screenshot_....png"}
4. vision_analyze(image_url="/tmp/hermes_screenshot_....png", question="Does the UI look correct?")
```

## Installation

The plugin is symlinked for local development:

```bash
ln -sf ~/projects/hermes-adb ~/.hermes/plugins/hermes-adb
hermes plugins enable hermes-adb
hermes gateway restart  # must be run from outside the gateway process
```

The `ANDROID_HOME` env var defaults to `~/Android/Sdk` — no explicit config
needed on this machine.