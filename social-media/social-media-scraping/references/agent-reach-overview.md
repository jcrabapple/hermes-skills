# Agent Reach & Social Media Scraping Alternatives

## Overview

Agent Reach (`Panniantong/Agent-Reach`) is an open-source CLI and routing framework covering 15 platforms (Twitter/X, Reddit, Facebook, Instagram, YouTube, GitHub, Bilibili, XiaoHongShu, Xiaoyuzhou, LinkedIn, V2EX, Xueqiu, RSS, Exa, Jina Reader).

## Comparison: Agent Reach vs NanoGPT Tool Gateway

| Feature / Platform | Agent Reach | NanoGPT Tool Gateway | Key Advantage |
|--------------------|-------------|----------------------|---------------|
| **Twitter/X** | Free via `twitter-cli`/`opencli` | ~$1.38/search via API | **Agent Reach** saves ~$1.38/call |
| **YouTube** | Free & local via `yt-dlp` | $0.01/video | **Agent Reach** |
| **Reddit** | Free via `rdt-cli`/`opencli` | Bugged schema (`searchTerms` error) | **Agent Reach** |
| **Instagram** | Free via `opencli` session | Paygo API | **Agent Reach** for session; NanoGPT for API |
| **LinkedIn** | Free via `mcp-server-linkedin` / `opencli` | Not available | **Agent Reach** |
| **Facebook** | Free via `opencli` session | Not available | **Agent Reach** |
| **TikTok** | Not available | ~$0.60/call via NanoGPT API | **NanoGPT** |
| **Google Maps** | Not available | ~$0.60/call via NanoGPT API | **NanoGPT** |

## Agent Reach Installation Rules & Quirks

1. **PyPI Package Confusion**:
   Running `pip install agent-reach` installs `agent-reach` v0.1.0 from PyPI, which is an unrelated mini-tool containing only RSS and YouTube functions.
   Always install the genuine repository directly from GitHub:
   ```bash
   pipx install https://github.com/Panniantong/agent-reach/archive/main.zip
   ```

2. **Fedora Immutable / Symlink Trap**:
   On Fedora Silverblue/Aurora where `/home` is a symlink to `/var/home`, `agent-reach` throws a security error:
   `agent_reach.utils.paths.PrivatePathError: 配置目录不能经过符号链接：/home`.
   Workaround: Set `HOME=/var/home/jason` explicitly in the command execution environment:
   ```bash
   HOME=/var/home/jason agent-reach install --env=auto --system --channels=opencli,facebook,instagram,linkedin
   ```

3. **Install Execution Flag (`--system`)**:
   By default, `agent-reach install` runs with `--safe` mode (a dry-run check). You MUST pass `--system` to perform actual software installation.

4. **OpenCLI Extension Requirement**:
   OpenCLI daemon runs on localhost port 19825. For browser-session channels (Instagram, Facebook, LinkedIn, XiaoHongShu), the user must install the Chrome Extension:
   https://chromewebstore.google.com/detail/opencli/ildkmabpimmkaediidaifkhjpohdnifk
   Verify status with `opencli doctor`.

5. **PYTHONPATH Environment Leakage Trap**:
   In Hermes Agent subagent/terminal tool sessions, `PYTHONPATH` is set to the main gateway virtualenv (`~/.hermes/hermes-agent/venv/...`). This pollutes global `pipx` tools like `mcp-server-linkedin` or `blessed`/`wcwidth` dependencies, causing `ImportError: cannot import name 'TextSizing' from 'wcwidth'`.
   Workaround: Prefix commands with `PYTHONPATH=`:
   ```bash
   HOME=/var/home/jason PYTHONPATH= mcp-server-linkedin --help
   ```

6. **Wayland Desktop Capture Limitation with `computer_use`**:
   On Wayland compositors (e.g. Fedora Aurora/KDE/GNOME), `computer_use` with `action='capture'` cannot capture pop-up Chromium/Patchright windows created by `mcp-server-linkedin --login --no-headless` because Wayland isolates X11/native windows from background SOM captures unless `OZONE_PLATFORM=x11 DISPLAY=:0` or native window bindings match.
   **Pattern**: Trigger the login browser window via background terminal task (`PYTHONPATH= HOME=/var/home/jason mcp-server-linkedin --login --no-headless`), then inform the user to complete the manual login on their visible desktop screen.

7. **Pre-Commit Leak Prevention for Shared Skill Repos**:
   When committing skills to shared repositories (e.g. `hermes-skills`), always install a pre-commit hook (`scripts/pre-commit`) that scans staged diffs for leaks (API keys, personal emails, AgentMail inboxes, flight numbers, personal instance URLs, personal filesystem paths).
   - If educational/documentation files intentionally reference past leaks, bypass with `SKIP_AUDIT=1 git commit`.



