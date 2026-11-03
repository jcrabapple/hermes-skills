---
name: social-media-scraping
description: "Use when scraping or reading social media (X, Reddit, Mastodon, Instagram)."
metadata:
  tags: [scraping, social-media, agent-reach, opencli, reddit, twitter, instagram, linkedin, tiktok]
---

# Social Media Scraping Workflows

Guide to scraping social media platforms for research, sentiment analysis, and content extraction using open-source tools (Agent Reach, OpenCLI, rdt-cli) and paid API backups (NanoGPT tools).

## Tool Landscape & Selection

| Platform | Primary Tool | Authentication / Requirements | Cost |
|----------|--------------|-------------------------------|------|
| **Twitter / X** | `twitter-cli` / `opencli` | Cookie header or Chrome session | Free (vs ~$1.38/search on NanoGPT API) |
| **Fediverse / Mastodon** | instance REST API via plain `curl` | None for public statuses (anonymous) | Free |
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



## Reading a shared post (Mastodon / fediverse)

When the user drops a social link and asks what it means, never paraphrase the sentence back. Pull the status JSON from the instance API, read the author's recent timeline (posts, replies and boosts) and the thread context, find their earlier public statements on the topic, and ground project-specific claims in the project's own primary artifacts. Endpoints, parsing pitfalls and the required answer shape: `references/fediverse-post-reading.md`.

## Brand / product mention sweep ("is anyone talking about X?")

Per-platform endpoints, control-term probes, and the reporting shape live in
`references/brand-mention-sweep.md`. The rules below govern every sweep.

1. **Verify the premise before you search.** When the user states why they think
there is chatter ("it was in <newsletter> today", "someone posted it on
<forum>"), fetch that exact source first and grep for the name. A stated premise
is a claim to check, not context to build on. Lead the answer with the
correction, in one line, before any of the good news.
2. **A zero is only a finding if the source actually answered.** Check the HTTP
status of every source you cite as empty. A 403, WAF challenge page, or timeout
is *unverified*, never *absent*. Report confirmed-zero and unverified sources as
separate columns and name the reason each is unverified; collapsing the two
columns into "nothing out there" is the one failure that makes a sweep worthless.
3. **Never claim absence from a platform whose API is block-shaped.** Retrying
from another egress (second host, worker relay, reader proxy) does not fix a
block the provider applies to datacenter IPs — recognize the block page and stop
retrying, then either use an authenticated session or declare the platform
unverified.
4. **One file per source when looping editions/pages.** A `for` loop that writes
every fetch to the same path overwrites each one, so later `grep -c` counts read
as zero and look like clean negatives. Name files per date/page, and print a
count per fetch.
5. **Separate the user's own content from third-party content.** The user's own
posts, boosts, and reply threads are not evidence of external traction, and
engagement counts on their own posts measure their audience, not sentiment.
Quote third-party posts with handle and engagement counts instead.
6. **Filter self-referential and collision noise explicitly.** Exclude the user's
own domains/handles from web searches (`-site:` operators), and drop same-name
hits from unrelated fields (an identically named student project, a different
company). Say which hits you discarded and why; silence about dropped noise
reads like you missed them.

## Reference Guides

See detailed platform-specific notes and tool comparisons in `references/`:
- `references/agent-reach-overview.md` — Agent Reach installation, channel matrix, and setup details.
- `references/fediverse-post-reading.md` — Mastodon instance API endpoints, thread/author context gathering, and the workflow for explaining a shared post.
- `references/brand-mention-sweep.md` — per-platform endpoints for finding mentions of a brand/product, what each platform can and cannot answer anonymously, and the report shape.
