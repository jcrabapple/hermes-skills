# Known Optional Skills

Optional skills live in `optional-skills/<category>/<name>/` in the Hermes Agent repo.
Research each before installing — check prerequisites, credentials, and autonomy model.

## security/unbroker

- **Author**: SHL0MS (github.com/SHL0MS), open-sourced July 3 2026
- **Announced**: Teknium tweet https://x.com/Teknium/status/2073141627795992746
- **Source**: https://github.com/NousResearch/hermes-agent/tree/main/optional-skills/security/unbroker
- **Licence**: MIT
- **Version**: 1.0.0

### What it does

Finds personal info exposed on data broker / people-search sites (Spokeo, Whitepages,
Intelius, etc.) and files opt-out removals automatically. Free alternative to DeleteMe
($330/yr), Incogni, EasyOptOuts. Data can stay local if running a local model.

### Architecture

Python CLI (`scripts/pdd.py`, stdlib only) owns deterministic state: config, dossiers,
consent, broker database, tier planning, ledger, drafts, reports, email sending (SMTP),
verification-link polling (IMAP), and the autonomous action queue.

The agent does scanning and form-driving with native tools: `web_extract` and
`browser_navigate` for searching/web forms, `cronjob` for recurring re-scans.

### Key design decisions

- Consent-gated: won't act on anyone without recorded consent
- Tiered automation: T0 (automated form), T1 (cloud browser clears soft CAPTCHAs),
  T2 (human task). Hard CAPTCHAs/ID requests surface as a consolidated digest
- CA DROP portal: one request covers 500+ registered CA brokers at once
- Ownership clusters: one Intelius/PeopleConnect suppression clears Truthfinder,
  Instant Checkmate, US Search, etc.
- Encryption at rest via `age` (optional)
- Opaque IDs in filenames/logs to keep real names out
- Cron re-scans: brokers relist eventually, ledger tracks, re-files automatically

### Prerequisites

- `python3` (stdlib only for core engine)
- **Recommended**: `BROWSERBASE_API_KEY` (cloud browser, clears soft CAPTCHAs)
- Optional: `EMAIL_ADDRESS` + `EMAIL_PASSWORD` (SMTP/IMAP automation)
- Optional: Google Workspace skill (Sheets tracker)
- Optional: `scrapling` skill (stealth/Cloudflare-protected pages)

### Email modes

- **Browser mode** (no password): sends via logged-in webmail using `browser_*` tools.
  Requires operator's real Chrome over CDP, NOT a cloud browser. `$PDD cdp` launches this.
- **SMTP/IMAP** (stored creds): `EMAIL_ADDRESS` + `EMAIL_PASSWORD` (+ host vars for
  non-mainstream providers; gmail/outlook/yahoo/icloud/fastmail inferred)
- **Draft-only** (fallback): writes drafts, user sends manually

### Core commands

| Command | Purpose |
|---|---|
| `setup --auto` | Autonomous setup, detects capabilities |
| `doctor` | Readiness check |
| `cdp` | Launch/detect Chrome over CDP for browser + webmail |
| `intake --full-name "..." --consent` | Create a consenting subject |
| `next` | Autonomous loop driver (ordered actions + human digest) |
| `brokers` | List broker database |
| `plan --batch` | Reduce view: cluster, prioritize, emit playbooks |
| `fanout` | Batch brokers into parallel delegate_task subagents |
| `drop` | One-shot CA DROP request (500+ brokers) |
| `tasks` | Consolidated human-task digest |
| `due` | Cases due for re-scan (cron queue) |
| `report --sheets` | Google Sheets tracker rows |

### Two-phase operation

1. **DISCOVER** (read-only, parallel, idempotent): crawl every broker, record verdicts.
   Parent drives `web_extract` probes directly. Escalate to `browser_*` for JS-only sites.
   Do NOT hand browser-toolset subagents big broker lists (timeouts, 10x cost).
2. **REDUCE + ACT**: `plan --batch` collapses clusters, orders parents-first, emits
   tailored `parent_playbook`. Then execute removals via `next` loop until `done_for_now`.

### Run via terminal, NOT execute_code

`execute_code` sandbox scrubs env and redacts output, which breaks reading the dossier.
Always use `terminal` for `pdd.py` commands.

### Not installed as of session 2026-07-03

Hub install commands crashed on Python 3.14 (DaemonThreadPoolExecutor bug).
Manual install path: copy from repo to `~/.hermes/skills/`.

### Related skills mentioned in SKILL.md

`google-workspace`, `agentmail`, `himalaya`, `scrapling`, `osint-investigation`
