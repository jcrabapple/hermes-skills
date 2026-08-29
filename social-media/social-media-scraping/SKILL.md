---
name: social-media-scraping
description: "Use when scraping social media (Twitter, Reddit, Instagram)."
metadata:
  tags: [scraping, social-media, agent-reach, opencli, reddit, twitter, instagram, linkedin, tiktok]
---

# Social Media Scraping Workflows

Guide to scraping social media platforms for research, sentiment analysis, and content extraction using open-source tools (Agent Reach, OpenCLI, rdt-cli) and paid API backups (NanoGPT tools).

## Tool Landscape & Selection

| Platform | Primary Tool | Authentication / Requirements | Cost |
|----------|--------------|-------------------------------|------|
| **Twitter / X** | `twitter-cli` / `opencli` | Cookie header or Chrome session | Free (vs ~$1.38/search on NanoGPT API) |
| **Reddit** | `opencli` / `rdt-cli` | Chrome session (OpenCLI) or Cookie (rdt-cli) | Free |
| **Instagram** | `opencli` / `nanogpt_instagram_scraper` | OpenCLI Chrome extension connected | Free via session / Paygo via NanoGPT |
| **Facebook** | `opencli` | OpenCLI Chrome extension connected | Free via session |
| **LinkedIn** | `mcp-server-linkedin` / Jina Reader | `PYTHONPATH= mcp-server-linkedin --login --no-headless` (requires GUI desktop login window; note Wayland SOM computer_use capture won't capture raw Wayland popups, user must complete login manually) or `opencli` | Free |
| **YouTube** | `yt-dlp` | None (zero-config) | Free |
| **Bilibili** | `bili-cli` / `opencli` | None for search; OpenCLI for subtitles | Free |
| **XiaoHongShu** | `opencli` / `xiaohongshu-mcp` | Chrome extension (OpenCLI) or Cookie-Editor | Free |
| **TikTok** | `nanogpt_tiktok_scraper` / `tiktok-research` CLI | NanoGPT API Key or local CLI script | Paygo / Free CLI |

## Framework: Agent Reach

[Agent Reach](https://github.com/Panniantong/Agent-Reach) is an open-source router that wires 15 platforms into CLI-accessible upstream tools (`OpenCLI`, `twitter-cli`, `bili-cli`, `rdt-cli`, `yt-dlp`, `mcporter`, `gh`, etc.).

### Installation Guidelines & Pitfalls

1. **PyPI Warning**: Never run `pip install agent-reach` — PyPI version 0.1.0 is an unrelated mini-package with only RSS/YouTube. Install directly from GitHub:
   ```bash
   pipx install https://github.com/Panniantong/agent-reach/archive/main.zip
   ```

2. **Fedora Immutable / Symlink Fix**:
   Agent Reach rejects paths passing through symlinks (e.g. `/home` → `/var/home` on Fedora Silverblue/Aurora/Kinoite).
   **Fix**: Pass explicit `HOME`:
   ```bash
   HOME=/var/home/jason agent-reach install --env=auto --system --channels=opencli,facebook,instagram,linkedin
   ```

3. **Install Flags (`--system`)**:
   `agent-reach install` defaults to `--safe` (dry-run check only). Pass `--system` to perform actual installations.

4. **OpenCLI Setup**:
   Session-backed channels (Instagram, Facebook, LinkedIn, XiaoHongShu) rely on the local OpenCLI daemon (port 19825).
   - Verify connection: `opencli doctor`
   - Requires the [OpenCLI Chrome Extension](https://chromewebstore.google.com/detail/opencli/ildkmabpimmkaediidaifkhjpohdnifk) installed in the browser.

5. **Python Environment Leakage**:
   When running global pipx packages or tools like `mcp-server-linkedin` or `linkedin-scraper-mcp` from within HermesAgent sessions, unset `PYTHONPATH` (`PYTHONPATH=`) to prevent path conflicts with Hermes gateway Python 3.11 virtualenv (which can cause module import errors like `wcwidth` / `blessed`).

6. **Pre-Commit Leak Prevention**:
   When committing/pushing skills to shared repositories (e.g. `hermes-skills`), ensure `.git/hooks/pre-commit` is linked to `scripts/pre-commit` to prevent committing hardcoded API keys, personal emails, AgentMail inboxes, flight numbers, or instance URLs. Bypass only with `SKIP_AUDIT=1 git commit` when documentation intentionally cites leak examples.



## Reference Guides

See detailed platform-specific notes and tool comparisons in `references/`:
- `references/agent-reach-overview.md` — Agent Reach installation, channel matrix, and setup details.
