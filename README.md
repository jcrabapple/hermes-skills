# Hermes Skills 🧠⚡

**Reusable skills and tools for [Hermes Agent](https://hermes-agent.nousresearch.com/) — your AI's procedural memory.**

Hermes Agent is an open-source AI assistant framework that can use tools, run code, and persist context across sessions. This repo is a collection of **skills**: packaged expertise that gives Hermes domain-specific capabilities on demand.

## What is a Skill?

A skill is a reusable knowledge module — the AI equivalent of a plugin. Each skill includes:

- **SKILL.md** — structured instructions with when-to-use/not-use guidance, exact commands, workflows, and common pitfalls
- **Scripts** — CLI tools or Python code the agent executes
- **References** — API docs, config templates, and supporting material

When you ask Hermes to do something, it scans its available skills and loads the relevant ones. A skilled agent doesn't just answer — it has a battle-tested playbook for that specific task.

## Skills in This Repo

### Job Search & Career Development (21 skills)

All resume and career skills are organized under [`job-search/`](job-search/) for easy installation as a complete career toolkit.

| Skill | What it does |
|-------|-------------|
| [`job-search/resume-workflow-orchestrator`](job-search/resume-workflow-orchestrator/) | Meta-skill that routes to the right resume skill and chains workflows together |
| [`job-search/tailored-resume-generator`](job-search/tailored-resume-generator/) | Analyzes job descriptions and generates tailored resumes with DOCX conversion |
| [`job-search/job-description-analyzer`](job-search/job-description-analyzer/) | Analyze job postings, calculate match scores, identify gaps, create application strategy |
| [`job-search/cover-letter-generator`](job-search/cover-letter-generator/) | Create personalized, compelling cover letters from resume + job description |
| [`job-search/resume-ats-optimizer`](job-search/resume-ats-optimizer/) | Optimize resumes for Applicant Tracking Systems, check ATS compatibility, analyze keyword match |
| [`job-search/resume-bullet-writer`](job-search/resume-bullet-writer/) | Transform weak bullets into achievement-focused statements with metrics and impact |
| [`job-search/resume-quantifier`](job-search/resume-quantifier/) | Find opportunities to add metrics and estimate numbers when exact data unavailable |
| [`job-search/resume-formatter`](job-search/resume-formatter/) | Ensure ATS-friendly formatting and create clean, scannable layouts |
| [`job-search/tech-resume-optimizer`](job-search/tech-resume-optimizer/) | Optimize resumes for software engineering, PM, and technical roles |
| [`job-search/career-changer-translator`](job-search/career-changer-translator/) | Translate skills from one industry to another, identify transferable skills |
| [`job-search/executive-resume-writer`](job-search/executive-resume-writer/) | Create C-suite and VP level resumes emphasizing strategic leadership |
| [`job-search/academic-cv-builder`](job-search/academic-cv-builder/) | Format CVs for academic positions with publications, grants, teaching |
| [`job-search/creative-portfolio-resume`](job-search/creative-portfolio-resume/) | Balance visual design with ATS compatibility for creative roles |
| [`job-search/resume-section-builder`](job-search/resume-section-builder/) | Create targeted sections optimized for different experience levels and roles |
| [`job-search/salary-negotiation-prep`](job-search/salary-negotiation-prep/) | Research market rates, build negotiation strategy, create counter-offer scripts |
| [`job-search/interview-prep-generator`](job-search/interview-prep-generator/) | Generate STAR stories, practice questions, talking points from resume |
| [`job-search/offer-comparison-analyzer`](job-search/offer-comparison-analyzer/) | Compare multiple job offers side-by-side with total compensation analysis |
| [`job-search/resume-version-manager`](job-search/resume-version-manager/) | Track different resume versions, maintain master resume, manage tailored versions |
| [`job-search/portfolio-case-study-writer`](job-search/portfolio-case-study-writer/) | Transform resume bullets into detailed portfolio case studies |
| [`job-search/reference-list-builder`](job-search/reference-list-builder/) | Format professional references properly and prepare reference materials |
| [`job-search/linkedin-profile-optimizer`](job-search/linkedin-profile-optimizer/) | Sync resume with LinkedIn, optimize for searchability and engagement |

### Social Media & Content

| Skill | What it does |
|-------|-------------|
| [`mastodon`](mastodon/) | Post to Mastodon via API — text statuses, media attachments, polls, scheduled posts, visibility control, threads |
| [`mastodon-admin`](mastodon-admin/) | Administer a Mastodon instance — view/manage reports, suspend/silence accounts, resolve reports, welcome new users |
| [`social-media-post-drafting`](social-media-post-drafting/) | Draft short-form posts for Mastodon, X, LinkedIn, Bluesky, Threads — platform identification, char-limit verification, topic research |
| [`tiktok-research`](tiktok-research/) | Research TikTok content — scrape URLs, extract transcripts, analyze trends, draft Mastodon share posts from findings |
| [`nanogpt-tiktok`](nanogpt-tiktok/) | Scrape TikTok hashtags, profiles, keyword searches, and video URLs with ASR transcripts via NanoGPT API |
| [`nanogpt-instagram`](nanogpt-instagram/) | Scrape Instagram posts (captions, metrics, media, comments) via NanoGPT API |
| [`nanogpt-linkedin`](nanogpt-linkedin/) | Scrape LinkedIn profile data (name, title, company, email, education) via NanoGPT API |
| [`article-writing`](article-writing/) | Write articles, guides, blog posts, tutorials, newsletters, and research reports in a distinctive voice from supplied examples |

### Research & Information

| Skill | What it does |
|-------|-------------|
| [`deep-research`](deep-research/) | Systematic multi-source methodology for comprehensive reports and complex, multi-faceted investigations |
| [`answer-engine`](answer-engine/) | Research-focused query handling with multi-source synthesis, citations, and Obsidian persistence — like a self-hosted Perplexity |
| [`hackernews-scraper`](hackernews-scraper/) | Scrape top Hacker News stories, filter by topic or keyword, return structured JSON with titles, URLs, scores, comment counts |
| [`stock-recommendations`](stock-recommendations/) | Weekly stock recommendation digest using mixed signals — technical, fundamental, and sentiment analysis |
| [`domain-intel`](domain-intel/) | Passive domain reconnaissance — subdomain discovery, SSL certs, WHOIS, DNS records, domain availability. No API keys needed |
| [`repo-discovery`](repo-discovery/) | Automated GitHub repository discovery and monitoring — scraping, scoring, and integration patterns |
| [`product-feature-availability`](product-feature-availability/) | Investigate whether a documented product feature is actually available for a specific user context (region, plan, platform) |
| [`consumer-durables-research`](consumer-durables-research/) | Systematic research for major purchases (appliances, HVAC, power tools) — reliability data, failure modes, head-to-head comparisons |
| [`cross-border-shopping`](cross-border-shopping/) | Research and evaluate gray-market / cross-border products — carrier compatibility, ROM verification, retailer vetting, pricing benchmarks |
| [`llm-performance-benchmark`](llm-performance-benchmark/) | Find LLM tokens-per-second, latency, and throughput metrics with fallback to published third-party benchmarks |
| [`llm-prompt-analysis`](llm-prompt-analysis/) | Analyze external LLM system prompts (leaked, published, or competitor-released) to extract transferable patterns |
| [`kagi-tools-guide`](kagi-tools-guide/) | Guide for using the kagi-tools Hermes plugin — which tool for what, auth requirements, fallback patterns, known quirks |
| [`feynman-research-agent`](feynman-research-agent/) | Install and operate the external Feynman CLI for paper reading, literature reviews, audits, and replication |
| [`agent-reach-setup`](agent-reach-setup/) | Set up Agent Reach for free Instagram, LinkedIn, Reddit, and YouTube scraping via local CLI |
| [`ai-context-generation`](ai-context-generation/) | Generate compact AI-readable context maps from codebases for feeding to LLMs |
| [`wiki-ingestion`](wiki-ingestion/) | Ingest research outputs into an interlinked markdown knowledge base for LLM querying |
| [`parallel-cli`](parallel-cli/) | Agent-native web research using Parallel CLI — multi-page extraction, structured data, screenshots |
| [`valyu`](valyu/) | Search web + 36+ proprietary data sources (arXiv, PubMed, SEC filings, clinical trials, patents, financial data) via Valyu API |
| [`github-trending`](github-trending/) | Weekly top 10 trending GitHub repos, ranked by stars gained — vision-based extraction, English-only filter, formatted email report |
| [`contribscout`](contribscout/) | Discover open-source contribution opportunities — GitHub search, enrichment, and LLM analysis to find repos where you can create visible value before they get crowded |

### Automation & Publishing

| Skill | What it does |
|-------|-------------|
| [`weekly-blog`](weekly-blog/) | Automated research-to-blog pipeline — deep research → Obsidian → humanized blog post → publish via SSH/rsync |
| [`tech-news-digest`](tech-news-digest/) | Twice-weekly tech news digest — 5 categories, 3-round web search, multi-source synthesis, HTML email via AgentMail |
| [`fastmail-imap-newsletter-digest`](fastmail-imap-newsletter-digest/) | Read emails from Fastmail via IMAP, extract newsletter content, summarize via NanoGPT, deliver digest via AgentMail |
| [`concert-monitor`](concert-monitor/) | Weekly concert digest for any metro area — configurable venues, multi-platform search, email/Telegram/Discord delivery |
| [`new-music-digest`](new-music-digest/) | Weekly new releases for your Last.fm top artists — MusicBrainz dates + Deezer cover art/genres, HTML email with inline covers |
| [`deezer-playlist-creator`](deezer-playlist-creator/) | Create Deezer playlists from any query — similar artists, genre mixes, festival lineups. Three-tier pipeline: public API discovery → GQL search → playlist creation via ARL auth |
| [`here-now`](here-now/) | Publish any file or folder to a live URL instantly. Static hosting, anonymous (24h) or authenticated (permanent), custom domains. Maintained upstream at [heredotnow/skill](https://github.com/heredotnow/skill) |
| [`overseerr`](overseerr/) | Search, request, and manage media through Overseerr (movies/TV via Radarr/Sonarr) |
| [`karakeep-bookmarks`](karakeep-bookmarks/) | Interact with Karakeep (Hoarder) self-hosted bookmarks via REST API — search, list, add, manage |
| [`monid`](monid/) | Work with Monid, the data layer for AI agents — discover, inspect, and run structured data endpoints across the web |
| [`dynacat-config`](dynacat-config/) | Troubleshoot, configure, and customize Dynacat dashboards — pages, columns, widgets, data sources |

### Health, Home & Personal

| Skill | What it does |
|-------|-------------|
| [`health-research`](health-research/) | Evidence-based health research, symptom triage, and doctor-visit preparation |
| [`home-mead-making`](home-mead-making/) | Home mead making — fermentation science, BJCP mead styles, recipes, troubleshooting, and step-by-step process guidance |
| [`ebay-listing-evaluation`](ebay-listing-evaluation/) | Evaluate whether an eBay listing or product purchase is a good deal — market research, price comparison, red flags |

### Engineering Methodology

| Skill | What it does |
|-------|-------------|
| [`backend-engineering`](backend-engineering/) | Backend engineering methodology — API implementation patterns, service architecture, data modeling, testing strategy |
| [`frontend-engineering`](frontend-engineering/) | Frontend engineering methodology — component architecture, state management, API integration, responsive layout |
| [`impeccable-design`](impeccable-design/) | Production-grade frontend design guidance for AI agents — typography, color, layout, motion, and UX writing |
| [`product-design-and-ux`](product-design-and-ux/) | Define user-facing product behavior from validated evidence — information architecture, task flows, UX writing |
| [`web-accessibility`](web-accessibility/) | Design, build, and review accessible web interfaces — WCAG patterns, ARIA, keyboard navigation, screen readers |

### Learning & Education

| Skill | What it does |
|-------|-------------|
| [`teaching-workspace`](teaching-workspace/) | Stateful teaching system with a structured workspace — MISSION.md, lessons, reference docs, and learning records. Fluency vs storage strength, zone of proximal development, cross-session continuity |
| [`skill-factory`](skill-factory/) | Create, evaluate, improve, benchmark, and publish Hermes Agent skills — includes skill-cluster consolidation |
| [`skill-friction-detector`](skill-friction-detector/) | Evaluate existing skills against recent session transcripts for friction, errors, and missed patterns |

### Travel

| Skill | What it does |
|-------|-------------|
| [`flight-tracker`](flight-tracker/) | Real-time flight tracking via AviationStack — status, gates, delays, baggage. Auto-discovers flights from forwarded booking emails; cron monitoring on travel days |
| [`travelogue`](travelogue/) | Log trip experiences into a structured Obsidian journal — text and photos via Discord/Telegram, daily entries with emoji sections, end-of-trip recaps |

### Software Development & Agent Workflows

| Skill | What it does |
|-------|-------------|
| [`session-handoff`](session-handoff/) | Compact a session into a structured handoff document for delegate_task subagents or cross-session continuity. State not instructions, capture the "why", reference don't duplicate |
| [`subagent-driven-development`](subagent-driven-development/) | Execute implementation plans via delegate_task subagents with 2-stage review (spec then quality). Includes the 5-part contract for autonomous loops with reward-hacking prohibition |
| [`hermes-agent-skill-authoring`](hermes-agent-skill-authoring/) | Author in-repo SKILL.md files — frontmatter validation, directory placement, design philosophy, anti-patterns, ship checklist, cross-ecosystem import, and pre-publish audit scripts |
| [`yolo-dev`](yolo-dev/) | Run AI coding agents on disposable repo clones. Clone → delegate → diff → review → apply. Optional container isolation (Podman/Docker). You're always the gatekeeper |

### DevOps & System Administration (34 skills)

Operational playbooks for immutable Linux (Aurora/Fedora), services, tunnels, secrets, and troubleshooting. The same skills are also mirrored under category subdirectories (`devops/`, `smart-home/`, etc.) for users who prefer categorized layouts.

| Skill | What it does |
|-------|-------------|
| [`devops/aurora`](devops/aurora/) | Operating on Aurora Linux (Fedora immutable) with Flatpak, Podman, and Toolbox |
| [`devops/podman-helper`](devops/podman-helper/) | Podman container management on immutable Linux systems |
| [`devops/immutable-gui-install`](devops/immutable-gui-install/) | Install non-Flatpak GUI applications on Fedora Silverblue/Kinoite/Aurora |
| [`devops/waydroid-force-remove`](devops/waydroid-force-remove/) | Force removal of a stuck Waydroid Android container |
| [`devops/systemd-service-crash-loop-fix`](devops/systemd-service-crash-loop-fix/) | Fix systemd user service crash loops where the binary can't find its runtime |
| [`devops/systemd-service-fd-exhaustion`](devops/systemd-service-fd-exhaustion/) | Diagnose systemd services hitting Errno 24 (too many open files) |
| [`devops/expose-local-service`](devops/expose-local-service/) | Run a local web service, persist it with systemd, and expose it via a Cloudflare tunnel |
| [`devops/cloudflare-temporary-deploy`](devops/cloudflare-temporary-deploy/) | Deploy static sites to temporary live URLs via wrangler |
| [`devops/ngrok-tunnels`](devops/ngrok-tunnels/) | Configure and manage ngrok tunnels, including TCP tunnels for game servers |
| [`devops/domain-registration`](devops/domain-registration/) | Check domain availability via registrar APIs |
| [`devops/porkbun-domain-api`](devops/porkbun-domain-api/) | Register and manage domains via Porkbun's API |
| [`devops/git-forge-migration`](devops/git-forge-migration/) | Migrate repos between git forges (GitHub/Gitea/Codeberg) |
| [`devops/nixos-packaging`](devops/nixos-packaging/) | Package apps with Nix flakes, derivations, and modules |
| [`devops/vps-provisioning`](devops/vps-provisioning/) | Provision and harden a new Linux VPS |
| [`devops/fly-io`](devops/fly-io/) | Deploy, manage, and debug applications on fly.io |
| [`devops/infisical-secrets`](devops/infisical-secrets/) | Infisical self-hosted secrets management — CLI auth, secrets sync, service setup |
| [`devops/mattermost-gateway-setup`](devops/mattermost-gateway-setup/) | Set up a Mattermost gateway or server |
| [`devops/discord-not-responding`](devops/discord-not-responding/) | Diagnose Hermes Agent Discord gateway not responding to messages |
| [`devops/platform-config-audit`](devops/platform-config-audit/) | Audit Telegram, Discord, Signal, and other messaging platform configurations |
| [`signal-gateway-guide`](signal-gateway-guide/) | Hermes Agent's built-in Signal gateway for automatic two-way messaging (top-level skill) |
| [`devops/kagi-web-backend`](devops/kagi-web-backend/) | Add or maintain Kagi CLI as a web search/extract backend |
| [`devops/kimi-k3-openrouter`](devops/kimi-k3-openrouter/) | Consult Kimi K3 via OpenRouter for code review or feedback |
| [`devops/moonshot-balance-check`](devops/moonshot-balance-check/) | Check Moonshot API account balance and send a Telegram notification |
| [`devops/webhook-subscriptions`](devops/webhook-subscriptions/) | Webhook subscriptions: event-driven agent runs |
| [`devops/cron-llm-wrapper-audit`](devops/cron-llm-wrapper-audit/) | Detect and fix the "LLM-wrapping-cron-job" anti-pattern |
| [`devops/nightly-system-log-review`](devops/nightly-system-log-review/) | Review system/app logs for errors over the last 24 hours, filter noise, deliver a consolidated report |
| [`devops/web-asset-cache-troubleshooting`](devops/web-asset-cache-troubleshooting/) | Fix stale PWA service worker cache or Docker build cache |
| [`devops/service-stale-code-after-upgrade`](devops/service-stale-code-after-upgrade/) | Diagnose service crashes with TypeError after code upgrades |
| [`devops/transcript-persistence-debugging`](devops/transcript-persistence-debugging/) | Diagnose transcript lag or FTS history warnings |
| [`devops/mobile-viewport-fit`](devops/mobile-viewport-fit/) | Make full-screen web apps fit mobile screens (fixed header + flexible content patterns) |
| [`devops/browser-tool-failures`](devops/browser-tool-failures/) | Diagnose browser_navigate / browser_snapshot / browser_click failures on Aurora Linux |
| [`devops/avoid-path-confusion`](devops/avoid-path-confusion/) | Never confuse API endpoint paths with filesystem paths when patching files |
| [`devops/sdlc-review`](devops/sdlc-review/) | Review Kanban handoffs and route verified outcomes |
| [`cron-debugging`](cron-debugging/) | Systematic diagnosis of Hermes Agent cron job issues (top-level skill) |

### Smart Home

| Skill | What it does |
|-------|-------------|
| [`smart-home/home-assistant-setup`](smart-home/home-assistant-setup/) | Install or reverse-proxy Home Assistant |
| [`smart-home/home-assistant-hermes-voice-pipeline`](smart-home/home-assistant-hermes-voice-pipeline/) | Debug the Hermes + Harper HA voice pipeline |
| [`smart-home/home-assistant-music-integration`](smart-home/home-assistant-music-integration/) | Set up Music Assistant and HA streaming music |

### GitHub & Agent Tooling

| Skill | What it does |
|-------|-------------|
| [`gh-cli`](gh-cli/) | GitHub CLI (gh) comprehensive reference — repos, issues, PRs, Actions, releases, gists, codespaces |
| [`github-workflow`](github-workflow/) | GitHub agent workflows — auth setup, PR lifecycle, code review, issues, releases |
| [`computer-use`](computer-use/) | Drive the user's desktop in the background — clicking, typing, scrolling, dragging — without stealing focus |
| [`coding-agent-cli`](coding-agent-cli/) | Delegate coding tasks to external CLI agents — Claude Code, Codex, OpenCode, Gemini CLI |
| [`hermes-backup-pipeline`](hermes-backup-pipeline/) | Nightly backup pipeline using `hermes backup -q` + skills/ copy + git push |
| [`hermes-desktop-plugins`](hermes-desktop-plugins/) | Write desktop app plugins that add UI panes and commands |
| [`hermes-kanban-workflow`](hermes-kanban-workflow/) | Hermes Kanban workflow playbook for orchestrator and worker roles |
| [`hermes-themes`](hermes-themes/) | Author a Hermes color theme that skins every surface |
| [`openrouter-advisor-pattern`](openrouter-advisor-pattern/) | Primary model delegates ambiguous decisions to a senior advisor model mid-inference |
| [`spend-dashboard`](spend-dashboard/) | Hermes cost & usage analytics — dashboard, CLI, pricing overrides, unpriced-model diagnosis |

### Social Media Tooling (category layout)

| Skill | What it does |
|-------|-------------|
| [`social-media/praw-subreddit-listings`](social-media/praw-subreddit-listings/) | List and search subreddits via PRAW's Subreddits class |
| [`social-media/social-media-scraping`](social-media/social-media-scraping/) | Scrape social media (Twitter/X, Reddit, Instagram) — tool selection and etiquette |

### Hermes Ecosystem

| Skill | What it does |
|-------|-------------|
| [`hermes-community-registry`](hermes-community-registry/) | Search, filter, evaluate, and install community skills/plugins/tools from the babylondreams.de registry — 490+ entries synced from Discord, bundled Python search script, evaluation checklist |
| [`dogfood/hermes-agent-setup`](dogfood/hermes-agent-setup/) | Help users configure Hermes Agent — setup wizard, models/providers, tools, skills, voice, gateways |
| [`dogfood/hermes-audit`](dogfood/hermes-audit/) | Audit Hermes Agent tools, skills, cron jobs, model routing, config, memory, and disk usage |
| [`dogfood/hermes-optional-skills`](dogfood/hermes-optional-skills/) | Discover, inspect, evaluate, and install optional Hermes Agent skills not bundled by default |

### Career (beyond job search)

| Skill | What it does |
|-------|-------------|
| [`career/acquisition-offer-evaluation`](career/acquisition-offer-evaluation/) | Evaluate an offer received when your company is acquired — equity, retention, negotiation |
| [`career/hiring-manager-prep`](career/hiring-manager-prep/) | Prepare for a specific meeting with a named interviewer — company and person research, talking points |
| [`career/job-listing-investigation`](career/job-listing-investigation/) | Investigate job listings to identify the hiring company and find free alternative application channels |

### Privacy & Security

| Skill | What it does |
|---|---|
| [`unbroker`](unbroker/) | Remove a consenting person's info from data brokers and people-search sites. Fork of the upstream Hermes optional skill (by SHL0MS, MIT) with a field-verified FastPeopleSearch/TruePeopleSearch/SearchPeopleFree/CyberBackgroundChecks/USPhoneBook playbook and real-Chrome CDP helpers |

### Recommended External Skills

Skills not maintained here but worth installing alongside Hermes:

| Skill | What it does | Source |
|-------|-------------|--------|
| `last30days` | Multi-source "what are people saying about X" research across Reddit, X, YouTube, HN, TikTok, Polymarket, GitHub, and the web | [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill) |

## Quick Start

```bash
# Clone all skills
git clone https://github.com/jcrabapple/hermes-skills.git ~/.hermes/skills/custom/

# Or install just the job search toolkit
git clone https://github.com/jcrabapple/hermes-skills.git
cp -r hermes-skills/job-search ~/.hermes/skills/
```

Each skill's directory is self-contained with its own README and usage docs.

## How Skills Work in Hermes Agent

Hermes Agent discovers skills from `~/.hermes/skills/`. When an agent encounters a task matching a skill's domain, it loads the SKILL.md automatically — giving it expert-level instructions, code, and gotchas without manual prompting.

Skills are:

- **Reusable** — use the same skill across sessions and tasks
- **Composable** — load multiple skills for complex workflows
- **Versionable** — each skill is a directory tracked by git
- **Shareable** — drop a skill directory into any Hermes setup

## Contributing

PRs welcome! To add a skill:

1. Create a new directory with `SKILL.md` (see existing skills for format)
2. Include any scripts, templates, or references needed
3. Add an entry to this README
4. Submit a pull request

## License

MIT — use freely, share widely.