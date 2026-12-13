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
| [`lead-scorer-weekly-review`](lead-scorer-weekly-review/) | Review the LinkedIn editorial calendar and selected B2B prospect lists from a Lead Scorer workspace through MCP |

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


### Recent Additions (updated 2026-11-03)

| Skill | What it does |
|---|---|
| [`add-vinyl-to-catalog`](add-vinyl-to-catalog/) | Identify a vinyl record from a photo and add it to the vinyl catalog website. Works with photos of the album sleeve, barcode, or record itself. Load when the user sends a photo of a vinyl record. |
| [`addy-agent-skills`](addy-agent-skills/) | Apply Define-to-Ship engineering workflows and QA gates. |
| [`adguard-home`](adguard-home/) | > |
| [`adhd-response-shaping`](adhd-response-shaping/) | Action-first, numbered replies for readers with ADHD. |
| [`ai-native-ui-patterns`](ai-native-ui-patterns/) | UI patterns for AI-native agent interfaces. |
| [`ai-steering-layer`](ai-steering-layer/) | Steer AI agent output to brand and code guidelines. |
| [`alpn-edge-proxy-drop`](alpn-edge-proxy-drop/) | Use when a FeedEcho feed fetch dies where curl succeeds. |
| [`ambitious-model-use`](ambitious-model-use/) | Elevate AI tasks with altitude, depth, and range. |
| [`android-build-test`](android-build-test/) | Build, lint, test, install, and verify Android projects on this machine. Use for Gradle/JDK/toolbox selection, APK discovery, ADB deployment, logcat crash checks, and post-build verification. Project- |
| [`android-device-deploy`](android-device-deploy/) | Use when sideloading an APK to Jason's Android devices. |
| [`android-tv-diagnostics`](android-tv-diagnostics/) | Use when diagnosing an Android TV / smart TV on the LAN. |
| [`antigravity-cli-pitfalls`](antigravity-cli-pitfalls/) | Pitfalls and headless fixes for Antigravity CLI (agy). |
| [`apple-platform`](apple-platform/) | > |
| [`ascii-art`](ascii-art/) | ASCII art: pyfiglet, cowsay, boxes, image-to-ascii. |
| [`bash-slow-prompt-diagnostic`](bash-slow-prompt-diagnostic/) | Diagnose and resolve slow bash prompt/login shell issues (10+ second delays) |
| [`bot-room-discussion`](bot-room-discussion/) | Use when joining a Hermes bot-room multi-agent discussion. |
| [`brand-extract`](brand-extract/) | | |
| [`brand-mark-design`](brand-mark-design/) | Use when designing or revising a logo, favicon, or icon. |
| [`browser-harness-app-debugging`](browser-harness-app-debugging/) | Use when a harness-tested web app looks frozen or empty. |
| [`browser-jev`](browser-jev/) | Use when a simple browser task should run fast via Jev. |
| [`build-your-own-x`](build-your-own-x/) | Build tech from scratch using build-your-own-x tutorials. |
| [`camofox-browser`](camofox-browser/) | Use when using or debugging the local Camofox browser. |
| [`campsnap-import`](campsnap-import/) | Fix Camp Snap photos' bogus 2026 EXIF dates on import. |
| [`changedetection`](changedetection/) | Interact with a self-hosted ChangeDetection.io instance via REST API. Use when you need to check for website changes, create new watch URLs, view change history, or integrate change detection into Her |
| [`chrome-extensions`](chrome-extensions/) | Build Chrome/Chromium Manifest V3 extensions — omnibox, content scripts, service workers, host_permissions patterns, and proxy patterns for integrating API-only services (AI search, custom backends) a |
| [`code-review-routing`](code-review-routing/) | Use when reviewing code. Route to reviewer, not OpenRouter. |
| [`codebase-knowledge-graph`](codebase-knowledge-graph/) | Build a searchable knowledge graph of a codebase. |
| [`craft-anything`](craft-anything/) | Study any app, site, or game and rebuild it. |
| [`css-grid-lanes`](css-grid-lanes/) | Build native masonry layouts with CSS Grid Lanes. |
| [`cube-css`](cube-css/) | Apply the CUBE CSS methodology to styling web UIs. |
| [`curatorr-setup`](curatorr-setup/) | Set up Curatorr (Plex music discovery and smart playlists) on a VPS with Docker and NGINX Proxy Manager reverse proxy |
| [`damien-drums`](damien-drums/) | Use when working on the Damien Drums web drum machine. |
| [`debugging-frozen-ui`](debugging-frozen-ui/) | Use when a web UI freezes on skeletons with a clean console. |
| [`deezer`](deezer/) | Interact with the Deezer music service via their public REST API and create/manage playlists via ARL cookie auth. Search tracks/albums/artists, browse charts and new releases, explore discographies, g |
| [`design-critique-workflow`](design-critique-workflow/) | Use when critiquing, auditing, or polishing a web app UI. |
| [`document-conversion`](document-conversion/) | Convert documents between various formats including DOC, DOCX, TXT, MD, PDF, HTML, and more |
| [`egui`](egui/) | Build native and web GUIs in Rust using immediate-mode UI. |
| [`eikon-create`](eikon-create/) | Create, edit, and tune a herm sidebar avatar (eikon). Load when the user mentions "eikon", "sidebar avatar", "Studio", "Eikon tab", or any of the six states (idle/listening/thinking/speaking/working/e |
| [`event-listing-sources`](event-listing-sources/) | Use when pulling dated event listings for a metro area. |
| [`excalidraw`](excalidraw/) | Hand-drawn Excalidraw JSON diagrams (arch, flow, seq). |
| [`external-review-triage`](external-review-triage/) | Use when triaging review findings or dispatching/receiving a plan re-review. |
| [`fastmail-caldav`](fastmail-caldav/) | Use when adding or updating events on a Fastmail calendar. |
| [`fediverse-client-building`](fediverse-client-building/) | Use when building a web client for a fediverse instance. |
| [`feed-syndication-service`](feed-syndication-service/) | Build RSS/Atom/JSON feed cross-posting services. |
| [`find-nearby`](find-nearby/) | Find nearby places (restaurants, cafes, bars, pharmacies) from Telegram location pins or inline place mentions — the weekend-planner cron entry point. Overpass with a Nominatim fallback; exit 2 means  |
| [`flutter-android-native`](flutter-android-native/) | Flutter Android: native, Dart UI pitfalls, build/test gate. |
| [`gemini-cli`](gemini-cli/) | Delegate coding tasks to Gemini CLI (Google's open-source AI agent). Use for building features, refactoring, code review, and task automation. **⚠️ Free tier OAuth was sunsetted July 2026 — requires G |
| [`github-repo-beautifier`](github-repo-beautifier/) | Make GitHub repositories look premium: hero banner, shields, SVG assets, and landing-page rhythm. |
| [`gitradar-rate`](gitradar-rate/) | Rate a GitRadar-discovered repo as useful, noise, or duplicate to train the scoring system |
| [`gtm-lead-research`](gtm-lead-research/) | Find GTM leads and contact info for local SMBs and trades. |
| [`heartmula`](heartmula/) | HeartMuLa: Suno-like song generation from lyrics + tags. |
| [`hermes-atropos-environments`](hermes-atropos-environments/) | Build, test, and debug Hermes Agent RL environments for Atropos training. Covers the HermesAgentBaseEnv interface, reward functions, agent loop integration, evaluation with tools, wandb logging, and t |
| [`hermes-config-editing`](hermes-config-editing/) | Edit Hermes config.yaml (model routing, providers). |
| [`hermes-peer-agents`](hermes-peer-agents/) | Use when tasking another Hermes agent via `hermes peer`. |
| [`hermes-personalities`](hermes-personalities/) | Create and manage custom Hermes agent personalities. |
| [`hermes-plugin-authoring`](hermes-plugin-authoring/) | Create, structure, and publish Hermes Agent plugins — custom tools, image gen backends, memory providers, and other extensions. Covers plugin.yaml, register(), sub-module organization, check_fn, after |
| [`home-assistant-rest`](home-assistant-rest/) | Use when controlling Home Assistant devices via REST API. |
| [`home-assistant-whole-home`](home-assistant-whole-home/) | Build a fully self-hosted, locally-controlled whole-home smart home with Home Assistant. Covers server hardware, Zigbee/Thread networking, smart lights, door locks, cameras (Frigate + Reolink), local  |
| [`home-maintenance-reference`](home-maintenance-reference/) | Reference home maintenance topics in the Dummies guide PDF. |
| [`html-visual-artifacts`](html-visual-artifacts/) | Create self-contained HTML/CSS visual artifacts (infographics, diagrams, banners, cards) with pixel-perfect text. Use when image generation produces garbled text, or when text legibility is the primar |
| [`http-integration-testing`](http-integration-testing/) | HTTP integration tests: redirects, header encoding, mocks. |
| [`hybrid-mobile-app-development`](hybrid-mobile-app-development/) | Use when choosing or building WebView-based mobile apps. |
| [`instalanding`](instalanding/) | Find and adapt proven one-shot landing page briefs. |
| [`interactive-project-building`](interactive-project-building/) | Scaffold a new project from scratch and set up bounded cron-driven iterative improvement. Use when the user says 'build something creative', 'keep improving X for N hours/days', 'start a project and i |
| [`jev-integration`](jev-integration/) | Use when integrating or debugging Jev decisions in Hermes. |
| [`jupyter-live-kernel`](jupyter-live-kernel/) | Iterative Python via live Jupyter kernel (hamelnb). |
| [`kde-krunner-plugin`](kde-krunner-plugin/) | Create KDE Plasma Krunner plugins (Plasma 6) that integrate custom commands/services via DBus |
| [`kitchen-sink-garbage-disposal`](kitchen-sink-garbage-disposal/) | Troubleshoot, repair, and maintain kitchen sinks and garbage disposals — common problems, DIY fixes, safety, and when to call a pro. |
| [`lastfm`](lastfm/) | >- |
| [`linear`](linear/) | Linear: manage issues, projects, teams via GraphQL + curl. |
| [`link-verification`](link-verification/) | Verify external links before publishing pages or sites. |
| [`mastodon-ops`](mastodon-ops/) | Use when operating or debugging your-instance.example Mastodon. |
| [`merge-reconciler`](merge-reconciler/) | Neutral third-party resolution of agent merge conflicts. |
| [`microsoft-office`](microsoft-office/) | Create, read, and edit Word, PowerPoint, and Excel files. |
| [`minecraft-modpack-server`](minecraft-modpack-server/) | Host modded Minecraft servers (CurseForge, Modrinth). |
| [`miniflux`](miniflux/) | Interact with a self-hosted Miniflux RSS reader instance via REST API. Use when you need to query RSS feeds, fetch entries, manage categories, or build RSS-driven cron workflows. |
| [`minimal-change-discipline`](minimal-change-discipline/) | Smallest complete change, plus review/audit/debt passes: ladder, YAGNI, shortcut ledger. |
| [`mnemosyne-memory-management`](mnemosyne-memory-management/) | >- |
| [`mobile-web-layout`](mobile-web-layout/) | Use when mobile layouts look broken or cramped on a phone. |
| [`modern-web-guidance`](modern-web-guidance/) | Use when building or modifying web UI (HTML/CSS/JS). |
| [`music-scene-curation`](music-scene-curation/) | >- |
| [`nanogpt-tool-gateway`](nanogpt-tool-gateway/) | Complete NanoGPT tool gateway setup for Hermes Agent — replaces Nous Tool Gateway with NanoGPT-backed tools for image/video gen, TTS/STT, embeddings, reranking, image editing, web search & research, s |
| [`native-mcp`](native-mcp/) | MCP client: connect servers, register tools (stdio/HTTP). |
| [`obliteratus`](obliteratus/) | OBLITERATUS: abliterate LLM refusals (diff-in-means). |
| [`obsidian`](obsidian/) | > |
| [`obsidian-vault-formatting`](obsidian-vault-formatting/) | > |
| [`ocr-and-documents`](ocr-and-documents/) | Extract text from PDFs/scans (pymupdf, marker-pdf). |
| [`ollama-rocm-diagnostics`](ollama-rocm-diagnostics/) | Diagnose Ollama AMD GPU/ROCm setup and verify local GPU acceleration is working |
| [`open-source-project-evaluation`](open-source-project-evaluation/) | Holistic evaluation of open-source projects shared by the user — assess architecture, code quality, maturity, safety, and provide a balanced critique with specific strengths and weaknesses. |
| [`openrouter-tts`](openrouter-tts/) | Use when changing Hermes TTS via OpenRouter. |
| [`openui`](openui/) | Build streaming generative UI apps for agent chat surfaces. |
| [`pc-hardware-upgrade-research`](pc-hardware-upgrade-research/) | Use for questions about Jason's installed PC hardware. |
| [`phosphor-bbs`](phosphor-bbs/) | Use when working on Phosphor BBS (your-instance.example). |
| [`pico-sh`](pico-sh/) | >- |
| [`pinafore-v3-dev`](pinafore-v3-dev/) | Pinafore v3 Mastodon web client development — SvelteKit 2 + Svelte 5 + Vite 8 + TypeScript 6. Dev server setup, gotchas, and known fixes. |
| [`pixelmark-client-design`](pixelmark-client-design/) | Build distinct demo websites for PixelMark prospects. |
| [`pretext`](pretext/) | Build creative browser demos with DOM-free text layout. |
| [`product-recommendation-research`](product-recommendation-research/) | Use when researching or comparing products to buy. |
| [`prompt-enhancer`](prompt-enhancer/) | Rewrite vague requests with expert-level framing. |
| [`ptv-rotation`](ptv-rotation/) | Use when updating the PunkTV rotation (your-instance.example). |
| [`pwa`](pwa/) | Use when making a web app installable as a PWA. |
| [`regression-witness`](regression-witness/) | Use when protecting documented bug fixes from silent regression during refactors: cryptographic witness manifests (SHA-256 + marker substring + Ed25519) and monotone-decreasing baseline audit gates, p |
| [`remix`](remix/) | Build full-stack TypeScript web apps without a bundler. |
| [`reverse-engineer-anything`](reverse-engineer-anything/) | Reverse engineer native, managed, Electron/JavaScript, packaged, firmware, and browser targets with REA. Use shipped-artifact or requested runtime evidence to explain features, compare versions, decom |
| [`rfeed`](rfeed/) | Use when editing r/Feed, Jason's subreddit RSS reader. |
| [`rss-to-static-site`](rss-to-static-site/) | Turn RSS/Atom feeds into a static site with reader popups. |
| [`rss-universe`](rss-universe/) | Update Jason's RSS Universe directory site. |
| [`self-review`](self-review/) | Review your own diff critically, or delegate the read. |
| [`self-tending-wiki`](self-tending-wiki/) | Tend an Obsidian wiki automatically via agent cron passes. |
| [`session-cleanup`](session-cleanup/) | Safely archive and prune Hermes sessions through the supported Hermes CLI. Use for scheduled retention, state.db cleanup, session exports, or diagnosing session-storage growth. Never deletes database  |
| [`sidewinder`](sidewinder/) | Use when working on Sidewinder, the Preact/Mastodon client. |
| [`sketch`](sketch/) | Throwaway HTML mockups: 2-3 design variants to compare. |
| [`skill-repo-publication`](skill-repo-publication/) | Use when syncing hermes-skills repo: audit, sanitize, push. |
| [`spanish-teacher`](spanish-teacher/) | Daily Spanish language lessons covering basic to intermediate grammar, vocabulary, conversation patterns, and practical phrases. Each lesson builds on previous topics and includes examples, exercises, |
| [`spotify`](spotify/) | Spotify: play, search, queue, manage playlists and devices. |
| [`spotify-playlist-building`](spotify-playlist-building/) | Use when a Spotify playlist is requested. |
| [`static-startpage-dashboard`](static-startpage-dashboard/) | Use when editing Jason's custom your-instance.example. |
| [`stripe-subscription-billing-ops`](stripe-subscription-billing-ops/) | Use when operating Stripe subscriptions and promo codes. |
| [`thunderbolt-deployment`](thunderbolt-deployment/) | Deploy Mozilla Thunderbolt AI client on Aurora/Podman. Multi-service stack with Keycloak auth, PowerSync, PostgreSQL, MongoDB. |
| [`tokio`](tokio/) | Build async Rust applications on the Tokio runtime. |
| [`tool-creation`](tool-creation/) | Build custom CLI tools in Rust when existing tools don't cover a need. Covers project setup, implementation, compilation, installation, testing, and skill documentation. |
| [`tui-widgets`](tui-widgets/) | Author live widget apps for the Hermes TUI dock. |
| [`uptime-kuma`](uptime-kuma/) | Use when configuring Uptime Kuma monitors or status pages. |
| [`vehicle-diagnostics`](vehicle-diagnostics/) | Use when Jason asks to diagnose or repair a family car. |
| [`vue-core`](vue-core/) | Map vuejs/core packages, APIs, and dev workflow. |
| [`weather-report`](weather-report/) | Fetch detailed weather conditions for any US location using NWS data. Returns current conditions, today's forecast, and 5-day outlook with weather alerts. |
| [`web-app-design-remediation`](web-app-design-remediation/) | Use when applying design review fixes to a web app. |
| [`web-app-security-hardening`](web-app-security-hardening/) | Use when auditing or implementing web app backend security. |
| [`web-content-extraction`](web-content-extraction/) | Optimize web content retrieval by choosing the right tool - web_extract for small pages, browser tools for large pages |
| [`web-game-build`](web-game-build/) | Use when building a playable browser game. |
| [`web-nfc-barcode-phone-apps`](web-nfc-barcode-phone-apps/) | Use when a phone web app reads NFC tags or barcodes. |
| [`weekend-planner`](weekend-planner/) | Proactive weekend planning digest — weather, local events, media watchlist, and in-progress projects. Runs as a Thursday afternoon cron job to give Jason time to plan Friday-Sunday. Use when asked abo |
| [`wordle-clone-word-lists`](wordle-clone-word-lists/) | Fix or set up proper answer and valid-guess word lists for a Wordle clone using official Wordle word sources. |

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