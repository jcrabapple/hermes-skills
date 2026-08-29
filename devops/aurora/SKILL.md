---
name: aurora
description: Operating on Aurora Linux (Fedora Immutable) with Flatpak, Podman, and Toolbox
---

# Aurora OS Operations

## Overview
Aurora is an immutable Fedora-based Linux distro with specific patterns for software management. Built on **Kinoite BootC images**, it emphasizes "zero-touch" maintenance with image-based updates.

## Key Principles

1. **Always prefer Flatpak for GUI apps** - Use Flathub via Bazaar (GUI) or Flatpak CLI
2. **Use Homebrew for CLI tools** - `brew install` for terminal applications
3. **Use Podman for services and dev workloads** - Full Docker compatibility. For Docker Compose projects with `depends_on` health conditions, install Docker Compose v2 binary (podman-compose doesn't support them). See the **podman-helper** skill → `references/docker-compose-v2-on-podman.md` for the full workflow.
4. **Never install directly to host** - Immutable filesystem with rpm-ostree
5. **Use Toolbox for development** - `toolbox enter` drops you into a mutable Fedora container for pip installs, dnf packages, and compilation. This is the primary Python dev pattern.

## Installation Patterns

### GUI Applications (KDE Plasma, etc.)
```bash
flatpak install flathub org.app.name
```

### Terminal Tools
```bash
# Install via Homebrew (not Toolbox)
brew install package-name

# Verify
brew list | grep package-name
```

### Standalone CLI Binaries (Go/Rust, no Homebrew package)

When a CLI tool isn't in Homebrew (or the Homebrew formula is macOS-only), download
the pre-built binary from GitHub releases and install to `~/.local/bin/`:

```bash
# 1. Find the correct release repo (often different from the main app repo)
gh api repos/<org>/<cli-repo>/releases/latest --jq '.tag_name'

# 2. Download the linux_amd64 tarball
curl -fsSL -o /tmp/tool.tar.gz \
  "https://github.com/<org>/<cli-repo>/releases/download/<tag>/cli_<version>_linux_amd64.tar.gz"

# 3. Extract and install
tar -xzf /tmp/tool.tar.gz -C /tmp/tool-extract
install -m 0755 /tmp/tool-extract/<binary> ~/.local/bin/<binary>

# 4. Verify
~/.local/bin/<binary> --version
```

**Pitfall: Don't use rpm-ostree for CLI-only tools.** `rpm-ostree install foo.rpm` works
but triggers a full image rebuild + reboot. For a tool you'll use 50 times a day from
cron scripts, `~/.local/bin/` is faster to install, update, and remove. Reserve rpm-ostree
for system libraries that GUI apps depend on.

**Pitfall: Check the binary's repo name.** Many projects split the CLI into a separate
repo (e.g., `Infisical/cli` vs `Infisical/infisical`, `grafana/k6` vs `k6io/k6`). The
main app repo often has ZERO release assets — always check `gh api repos/.../releases/latest`
for assets before downloading.

### Services
```bash
# Create podman container
podman run -d --name service-name -p host_port:container_port image:tag

# Or use podman-compose for multi-container setups
podman-compose up -d

# For persistent services, create systemd unit
# podman run --name service -d ... && podman generate systemd --name service > ~/.config/systemd/user/service.service
```

### Ostree Package Layering Updates (via rpm-ostree)
Aurora and Fedora Silverblue/Kinoite use `rpm-ostree` for packaging layered system binaries. Many background tools update their layered software by downloading `.rpm` files and committing them to the ostree deployment.
* **Lock/Transaction Pitfalls:** Ostree lock state (`rpm-ostreed.service`) allows only one sequential transaction. When background updaters trigger updates via `rpm-ostree install /tmp/package.rpm`, any overlapping activity (package queries, desktop update checks, active software-center syncs, or network delay locks) will trigger:
  `error: Updating deployment: Timeout was reached`
* **Resolution Workflow & Cleanups:** 
  1. Check ostree locking state/journal: `journalctl -u rpm-ostreed` or `rpm-ostree status`
  2. Kill standard locks or wait for systemd-locked transactions to finish.
  3. Manually stage the updater script or binary installation if timed out: `rpm-ostree install --staged /tmp/package.rpm` (staged installation defers the apply phase safely without blocking foreground locks).
  4. Perform package removals by stopping, disabling, and deleting any custom update systemd triggers before executing: `rpm-ostree uninstall <package-name>`
  5. Reboot to apply or finalize ostree layers.

## Development with Toolbox

Toolbox provides a mutable Fedora container for development. Unlike the host, you can use `sudo dnf install`, `pip install`, and compile native extensions freely.

### Basic Workflow

```bash
# Enter toolbox (auto-creates if doesn't exist)
toolbox enter

# Inside toolbox: install system packages for Python dev
sudo dnf install python3-tkinter kernel-headers gcc python3-devel portaudio

# Install Python tools/packages
pip install --user -e ~/src/project_name

# Run your app inside toolbox
cicada

# Exit toolbox when done
exit
```

### When to Use Toolbox vs rpm-ostree vs Host pip

| Layer | Use for | Caveats |
|-------|---------|---------|
| **Toolbox** | Python development, compilation, testing | No direct access to host display for GUI apps (unless X11 forwarded); tray icons may not work; global hotkeys won't be visible to host |
| **rpm-ostree** | Host-level packages needed by GUI apps (`python3-tkinter`) | Requires reboot; layers persist across updates |
| **Host pip** (`pip install --user`) | CLI tools that need to run outside toolbox | Must avoid compilation-heavy packages (wheels only) |
| **Homebrew** (`brew install`) | CLI tools on host | Pre-built binaries, no compilation |

### Common Toolbox Pitfalls

- **Host pip packages are NOT visible inside toolbox** — toolbox has its own Python. Run `pip install -e .` again inside.
- **GUI apps inside toolbox need the DISPLAY env var** — toolbox auto-sets this for X11/Wayland forwarding, but `customtkinter`/`tkinter` won't work if no display server is available (e.g., headless shell).
- **`python3-tkinter` is a system package** — `pip install tk` does NOT provide tkinter. Must use `sudo dnf install python3-tkinter` inside toolbox, or `rpm-ostree install` on host.
- **`kernel-headers` needed for evdev/pynput compilation** — `sudo dnf install kernel-headers` inside toolbox to build `evdev` (dependency of `pynput`).
- **`gcc` needed to compile C extensions** — many pip packages require a C compiler. Install with `sudo dnf install gcc`.
- **`python3-devel` needed for Python.h** — C extensions that #include `<Python.h>` (like `evdev`) need the Python dev headers: `sudo dnf install python3-devel`.
- **`portaudio` needed for sounddevice** — audio capture/playback requires the PortAudio shared library at runtime: `sudo dnf install portaudio`.
- **Missing kernel-headers** → `evdev` build fails with "linux/input.h include files missing"
- **Missing gcc** → `evdev` build fails with "command 'gcc' failed: No such file or directory"
- **Missing python3-devel** → `evdev` build fails with "fatal error: Python.h: No such file or directory"
- **Missing portaudio** → `sounddevice` raises `OSError: PortAudio library not found`
- **Systemd services don't run inside toolbox** — no systemd. Use host + `rpm-ostree` for persistent services.
- **Global hotkeys (pynput) inside toolbox may not reach host** — the key listener runs in the container and may not capture keys when the host window manager has focus.
- **Tray icons (pystray) won't connect to host X display** — even with DISPLAY forwarded, X11 auth (.Xauthority / xhost) usually fails inside toolbox. Tray-dependent apps must run on the host, layered via `rpm-ostree` for any missing system packages.
- **`gh` CLI and `git push` from toolbox** — `gh` can be installed inside a toolbox (`sudo dnf install gh`) and authenticates via the shared keyring. But `git push` can't read the keyring from inside the container. Workaround: extract the token with `gh auth token` and embed it in the remote URL for the push, then clean the URL. Full pattern in the `github-auth` skill under "Toolbox + Keyring Pitfall".

### Full Dependency Chain for Python Audio/GUI Projects on Fedora

When building Python applications that use audio (sounddevice/PortAudio), GUI (customtkinter/tkinter), and global hotkeys (pynput/evdev), you will need ALL of these system packages:

```bash
# Inside toolbox:
sudo dnf install python3-tkinter kernel-headers gcc python3-devel portaudio
```

If you hit an error during `pip install`, the sequence is predictable — install the missing dependency and retry:

| Error | Missing package |
|-------|----------------|
| `No module named 'tkinter'` when importing customtkinter | `python3-tkinter` |
| `linux/input.h include files are missing` | `kernel-headers` |
| `command 'gcc' failed: No such file or directory` | `gcc` |
| `fatal error: Python.h: No such file or directory` | `python3-devel` |
| `PortAudio library not found` | `portaudio` |

### Python Package Wheel Availability on Fedora (Python 3.14+)

Fedora ships the latest Python version (e.g., Fedora 42 = Python 3.14). Many packages don't have pre-built wheels for new Python versions, forcing compilation from source. This table captures known status:

| Package | Python 3.14 Wheel | Notes |
|---------|-------------------|-------|
| `faster-whisper` | ✅ (via `ctranslate2` wheel) | CTranslate2 publishes 3.14 wheels; this is the safest STT choice |
| `piper-tts` | ✅ (via `onnxruntime` wheel) | ONNX Runtime publishes 3.14 wheels; safest TTS choice |
| `sounddevice` | ✅ | Pure CFFI wrapper, PortAudio needed at runtime |
| `soundfile` | ✅ | libsndfile wrapper, pure Python fallback available |
| `silero-vad` | ✅ | Pulls in `torch` which has 3.14 wheels |
| `pynput` | ✅ | But its dep `evdev` needs compilation (gcc + kernel-headers + python3-devel) |
| `customtkinter` | ✅ | Pure Python, but needs system `tkinter` |
| `pystray` | ✅ | Pure Python, needs system display access |
| `httpx` | ✅ | Pure Python |
| `playsound` | ❌ | Broken on 3.14; use `sounddevice` directly instead |
| `whisper-cpp-python` | ❌ | No pre-built wheel; C++ compilation from source usually fails |
| `kokoro` (via `spacy`→`thinc`→`blis`) | ❌ | `blis` C compilation fails with `-march=knl` flags on modern GCC |
| `openai-whisper` | ⚠️ | Needs PyTorch (has 3.14 wheel) but the package itself may lag |

**Rule of thumb for Python 3.14+ on Fedora:** Prefer packages that use ONNX Runtime, CTranslate2, or PyTorch for ML — they publish the widest wheel coverage. Avoid packages that compile native code via setuptools (blis, whisper-cpp-python) unless you verify wheels exist for the Python version first.

See `references/python-package-availability.md` for the detailed matrix.

There is also a reference file at `references/cicada-voice-assistant.md` covering the full Cicada voice assistant project built on Aurora — the dependency chain, Piper TTS config quirks, hotkey implementation details, and common pitfalls.

## File Operations

### Read/Modify Configuration
- Host filesystems are read-only at `/usr`
- User configs live in `~/.config/` and `~/.local/`
- Shell customizations: Edit files under `/etc/profile.d/`
- For system-level changes: Use `rpm-ostree override` (rarely needed)

### Mounting and Access
- Standard user data accessible via `/home/username`
- Use `podman run --privileged` for special mounts if needed
- Data directories accessible via standard Linux paths

## Rebasing Across Major Versions

Aurora tracks Fedora via image tags: `stable` (current GA), `latest` (next), `beta`, etc. To jump major versions (e.g., F43 → F44):

```bash
# 1. Check what's available
skopeo list-tags docker://ghcr.io/ublue-os/aurora | python3 -c "import sys,json; [print(t) for t in sorted(json.load(sys.stdin)['Tags'])]"

# 2. Check what the target tag actually points to
skopeo inspect docker://ghcr.io/ublue-os/aurora:latest | grep -i version

# 3. Remove layered packages that may not exist in target repos (see pitfalls)
rpm-ostree uninstall <problematic-package>

# 4. Rebase (this pulls ~3-4 GB, takes 5-10 min)
rpm-ostree rebase ostree-image-signed:docker://ghcr.io/ublue-os/aurora:latest

# 5. Reboot
systemctl reboot

# 6. Re-layer packages after confirming they exist in new repos
dnf search <package>  # verify name in new Fedora version
rpm-ostree install <package>
```

### Diagnosing rebase failures

The `rpm-ostree rebase` CLI often just hangs or times out without a useful error. The real error is in the journal:

```bash
journalctl -u rpm-ostreed --no-pager -n 50
```

Look for lines like `Txn Rebase ... failed: Packages not found: <name>`.

## Common Pitfalls

1. **Don't try to `dnf install` to host** - This will fail
2. **Don't use Docker** - Podman is the OCI container runtime (Docker alias works though)
3. **Flatpak apps are sandboxed** - They need explicit permission for host access
4. **Homebrew** - This is the CLI package manager, not Toolbox
5. **podman-compose can't handle health-conditioned depends_on** — The `podman-compose` Python script (v1.x) doesn't support `depends_on` with `condition: service_healthy` / `service_started`. Install Docker Compose v2 binary and use it against the Podman socket instead. See **podman-helper** skill → `references/docker-compose-v2-on-podman.md` for the full workflow.

### Flatpak tmpfs leaks in `/run/user/1000`

When apps fail to launch with `service not found` errors in journalctl from plasmashell, the real cause is often a **full `/run/user/1000` tmpfs**. Flatpak's sandbox instances (`bwrap`) use `/run/user/1000/.flatpak/<app-id>/tmp/` as working directory, and some apps leak large files there:

**Symptoms:**
- `journalctl --user` shows: `Failed to launch process as service: "app-<id>@<hash>.service" "NoSuchUnit" "Unit ... not found"`
- Multiple different Flatpak apps failing to launch
- `flatpak run <app>` fails with `write() failed: No space left on device`

**Root cause:** Chrome Flatpak's `agent-browser-chrome` sandbox (AI optimization guide) downloads ~35 MB `model.tflite` files into `/run/user/1000/.flatpak/com.google.Chrome/tmp/` for each new sandbox instance and never cleans them. Hundreds of leaked files fill the 3.2 GB tmpfs.

**Diagnosis:**
```bash
df -h /run/user/1000          # check usage
find /run/user/1000 -name "model.tflite" -type f | wc -l  # count leaks
du -sh /run/user/1000/.flatpak/*/tmp/ 2>/dev/null  # which app
```

**Fix:**
```bash
find /run/user/1000/.flatpak/com.google.Chrome/tmp/ -name "model.tflite" -type f -delete
```

**Prevention:** Disable Chrome's Optimization Guide at `chrome://flags` → search "Optimization Guide" → disable. Or add a cron cleanup: `find /run/user/1000/.flatpak/com.google.Chrome/tmp/ -name "model.tflite" -type f -mtime +1 -delete`
5. **Starship prompt** - By default enabled, override `/etc/profile.d/90-aurora-starship.sh` if needed
6. **Layered packages break cross-version rebases** — rpm-ostree re-applies all layered packages against the target image's repos. If a package doesn't exist (renamed, removed, or not yet built for the new Fedora version), the entire rebase fails silently from the CLI. Check the journal for the specific package name, `rpm-ostree uninstall` it, rebase, then re-install after reboot.
7. **Rebase pulls are large and slow** — Expect 3-4 GB and 5-10 minutes. The CLI may appear to hang after downloading chunks during the "syncfs" and file-trigger phase. Don't kill it; check `rpm-ostree status` (State: busy) and `journalctl -u rpm-ostreed` to confirm progress.
8. **`xdg-mime default` errors with `qtpaths: command not found` on KDE Plasma 6** — xdg-utils still calls `qtpaths` (Qt5) but KDE Plasma 6 only ships `qtpaths6`. The error is cosmetic: xdg-mime writes the association to `~/.config/mimeapps.list` *before* it tries to call qtpaths, so the default is actually set correctly. Verify with `xdg-mime query default x-scheme-handler/tg`. If you need to suppress the error, symlink `qtpaths` → `qtpaths6`, but it's not necessary for functionality.
9. **Portable binary apps lack mimetype handlers after flatpak removal** — when migrating from flatpak to portable binary (e.g. Telegram Desktop), the flatpak registered the `x-scheme-handler/tg` mimetype. After uninstalling the flatpak, `xdg-mime query default x-scheme-handler/tg` may still show a stale `org.app.name._hash.desktop` reference. Add `MimeType=x-scheme-handler/tg;` to the new .desktop file and run `xdg-mime default appname.desktop x-scheme-handler/tg` to register it (the qtpaths error is safe to ignore per pitfall #8).
10. **Hermes browser tool fails on the Flatpak-shim pattern** — `~/.local/bin/google-chrome` is a 2-line shim (`exec flatpak run com.google.Chrome "$@"`). If the Chrome flatpak isn't installed, every `browser_navigate` call dies with `error: app/com.google.Chrome/x86_64/master not installed` and cron jobs silently waste a retry falling back to `web_extract`. **Preferred fix: route through Camofox** — set `CAMOFOX_URL=http://localhost:9377` in `~/.hermes/.env` (systemd unit `camofox-browser.service`, Firefox with anti-fingerprinting, reachable from both host and `cicada` toolbox). Browser tool auto-generates `userId=hermes_<uuid10>`; no need to populate `browser.camofox.user_id` in `config.yaml`. Fallbacks if Camofox is down: install the flatpak (`flatpak install --user --noninteractive flathub com.google.Chrome`) or set `AGENT_BROWSER_EXECUTABLE_PATH=/usr/bin/chromium-browser` (only effective in cicada). Full diagnostic recipe, all three fix paths, and why "just replace the shim" is risky: `references/hermes-browser-tool.md`.

## System Info

- **Base**: Kinoite BootC images
- **Container tools**: Podman (Docker compatible), DistroShelf for env management
- **Homebrew** - This is the CLI package manager on Aurora, NOT Toolbox
- **Peripherals**: Logitech (Solaar, libratbagd), Razer (OpenRazer) supported
- **Terminal**: Ptyxis optimized for container workflows

## Community Ports of macOS-Only Apps

Some desktop apps (Codex Desktop, etc.) are macOS-only but have community Linux ports.
- `references/codex-desktop-community-ports.md` — covers the two main ports for Codex Desktop
- General pattern: most macOS-only Electron apps get picked up by community port projects on GitHub within weeks of release

## Fingerprint Readers (libfprint / fprintd)

Many laptops (especially Lenovo ThinkPads) ship fingerprint sensors that are **not** in upstream `libfprint`. The two most common on ThinkPads are the Goodix `27c6:550a` and FPC `10a5:9800`. Both require vendor-provided or Copr-packaged TOD (Table of Drivers) plugins.

- **Goodix 27c6:550a** — Fedora Copr: `antiderivative/libfprint-tod-goodix-0.0.9`. On Workstation use `--allowerasing` to swap stock libfprint. On rpm-ostree use `override replace` or `override remove` + `install`. Works on E14/E16 Gen 1-2.
- **FPC 10a5:9800** — Requires proprietary `libfpcbep.so` blob from Lenovo PC Support. Copy to `/usr/lib64/` and TOD plugin to `/usr/lib64/libfprint-2/tod-1/`. Lock libfprint with `dnf versionlock`.
- **Enrollment**: `fprintd-enroll`, then `sudo authselect enable-feature with-fingerprintd && sudo authselect apply-changes` for login/sudo.

See `references/linux-fingerprint-reader.md` for full step-by-step instructions, sensor identification, and troubleshooting. (Reference file pending creation — inline instructions above cover the common cases.)

## Verification Steps

After any installation:
- GUI: Check Activities/launch menu or `flatpak list | grep app-name`
- CLI: `brew list | grep package-name`
- Service: `podman ps && curl localhost:port`

## When to Use What

- **KDE GUI app** → Flatpak (use Bazaar for GUI discovery)
- **Developer CLI tool** → Homebrew (`brew install`)
- **Self-hosted service** → Podman
- **Development environment** → Toolbox (`toolbox enter`)
- **Python project with native deps** → Toolbox + `sudo dnf install python3-tkinter kernel-headers` + `pip install -e .`
- **System config change** → Usually not needed (immutable), but `/etc/profile.d/` for shell customizations