---
name: tech-news-digest
description: Generate a twice-weekly tech news digest covering the last 48-72 hours across five categories. Uses OpenRouter Fusion API for multi-model research (preferred) or web_search multi-round strategy. Delivered via Telegram (or configured cron delivery target).
trigger: User asks for a tech news digest, newsletter, or briefing covering recent stories.
---

# Tech News Digest Skill

Generate and deliver a curated tech news digest. When used as a cron job, the system handles delivery via the configured target (Telegram recommended). When used interactively, deliver via AgentMail.

## Cron Job Setup

The canonical cron configuration uses OpenRouter Fusion and Telegram delivery:

```yaml
schedule: "0 19 * * 1,5"   # Mon/Fri 7pm ET
deliver: telegram
enabled_toolsets: [web, terminal]
```

The cron prompt MUST include `{run_date}` for date anchoring (see Pitfalls).

## Constraints (from user preference)
- **Prefer OpenRouter Fusion** (`fusion_query.py`) for multi-model research in cron jobs. Fall back to `web_search` multi-round if Fusion fails.
- Target stories from the **last 48-72 hours**.
- Include explicit year filters in search queries (e.g., "July 2026") to prevent stale results.

## Categories to Cover
1. AI / ML / LLM (model releases, research, OpenAI, Anthropic, Google DeepMind, open-source)
2. Hardware & Chips (GPUs, consumer electronics, chip manufacturing)
3. Security (breaches, vulnerabilities, patches)
4. Space & Science
5. Software & Open Source

## Research Method: OpenRouter Fusion (preferred for cron)

```bash
python3 ~/.hermes/scripts/fusion_query.py "Research the most important technology news stories from the last 72 hours. Today is {run_date}. The year is 2026. Cover: AI/ML developments, hardware and chips, software and open source, cybersecurity, space tech, and any major industry moves. For each story, provide: what happened, who is involved, why it matters, and the source. Focus on stories that are genuinely NEW — from 2026, not from earlier years. If search results return stories from the wrong year, discard them and search again with explicit year filters. Aim for 5-8 stories."
```

## Fallback: Multi-Round web_search

### Round 1 — Broad Category Sweeps
Run 5 broad searches using current month/year and general keywords.

### Round 2 — Targeted Recent Stories
Pick 2-3 promising threads per category. Search exact dates.

### Round 3 — Gap Fill
Fill thin categories with targeted queries.

## Story Selection Criteria
Pick the top 3-4 most significant stories per category based on:
- Impact (affects many users, major platforms, or critical infrastructure)
- Recency (published within last 48-72 hours)
- Credibility (major outlet, official company blog, or verified source)
- Diversity (avoid covering the same company 3 times in one category)

## Writing Summaries
- 2-3 sentences per story.
- Lead with the "what" and "why it matters."
- Include a source link.
- Bold key product names / numbers for scannability.

## Output Format

```
# Tech News Digest — [Month Day-Day, 2026]

## 🤖 AI & Machine Learning
[story summaries]

## 💻 Hardware & Chips
[story summaries]

## 🔒 Security
[story summaries]

## 🚀 Space & Science
[story summaries]

## 📦 Software & Open Source
[story summaries]
```

## Pitfalls
- **CRITICAL: Date anchoring.** The LLM WILL hallucinate the year if the prompt only says "last 48-72 hours" without an explicit anchor. The cron prompt MUST include `{run_date}` (the cron runner expands it to the actual date). Add explicit reminders: "The year is 2026. Do NOT write 2025." The Fusion search query must also reference `{run_date}` and the current year. Without this, you get subjects like "July 9-11, 2025" a year later.
- **Let the system handle delivery.** In cron jobs, instruct the LLM: "Your final response will be automatically delivered — do NOT try to deliver the output yourself." Having the LLM call AgentMail while the system also archives output locally creates duplicate delivery paths and bypasses the configured delivery target.
- Do NOT rely on a single round of searches. The first round rarely yields enough recent, specific stories.
- Do NOT skip categories if they seem slow—run targeted gap-fill searches instead.
- Weekend/holiday news often drops on Friday or Monday; search exact dates to catch it.
