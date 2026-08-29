---
name: acquisition-offer-evaluation
description: Use when your company is acquired and you get an offer.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [career, acquisition, mna, compensation, offer, retention]
    related_skills: [salary-negotiation-prep]
---

# Acquisition Offer Evaluation

## When to Use This Skill

Use when the user's company is being acquired and they will receive (or are evaluating) an offer from the acquirer. Triggers:
- "We were just told we're being acquired" / "we'll get offers from [acquirer]"
- "What does [acquirer] pay for my role?" / "How will my comp change?"
- Offer letter from an acquiring company: retention bonus, severance, level mapping questions
- "Will they cut my pay?" / "What happens to my equity?"

This complements `salary-negotiation-prep` (external offers, counter-offer scripts). That skill is for market negotiation; this one is for the M&A transition case, where the dynamics differ: comp grandfathering, band mapping, private-company equity, and integration risk.

## Core Differences vs. a Normal Offer

1. **The offer is usually mapped, not market-priced.** The acquirer slots you into their level system based on your current title/experience. The whole game is the LEVEL, not the number.
2. **Acquirers almost always grandfather current cash comp** — your base is safe if it sits inside their band. If your base is above their band top, expect the gap to be bridged or contested.
3. **The real levers are: level mapping, location band, equity grant, and retention/severance terms** — not base haggling.
4. **M&A integration risk is part of the valuation.** Support/ops roles are the first consolidated post-integration. Read the severance language as carefully as the salary.

## Workflow

### Step 1: Map Your Role to the Acquirer's Titles

Your title at the acquired company won't exist at the acquirer. Find the equivalent:
- Search the acquirer's careers site for the role with matching responsibilities (not matching title).
- Compare job descriptions: tech support tiers, developer-facing vs. general support, scaled/ops ownership, SQL/API requirements.
- Map the tier BELOW and ABOVE yours too — the acquirer's support org usually has a ladder (e.g. Specialist → Senior Specialist → Technical Solutions Engineer). Knowing the next rung tells you the realistic stretch play.

### Step 2: Research the Acquirer's Pay for That Role

Source hierarchy (highest signal first):
1. **Official job postings** — many companies publish US base ranges with location-banding language ("may be inclusive of several career levels... narrowed based on location").
2. **H-1B DOL LCA filings** (bluedoor.sh, h1btrends.com, salarydatausa.com) — the actual legal wage range filed for that title at that company. Best anchor for the real base band; understates slightly, never inflates.
3. **Levels.fyi / Glassdoor self-reports** — good for total-comp shape (base + stock + bonus split) but skew high-COL and small samples. Treat the median as the TOP of the realistic range, not the middle.

Deliver: base band, typical total comp, and where the user's current comp sits within the band. State plainly whether they're mid-band, at the ceiling, or above it.

### Step 3: Determine the Acquisition-Specific Levers

- **Location band:** Ask which band applies (remote tier vs. metro tier). Remote-tier quotes are often tuned down. Verify what's in the letter, don't assume.
- **Level mapping:** If the user has 5+ years experience, argue for the top of the band or the senior slot. One level up beats any number negotiation.
- **Equity:** Ask grant value AND vesting schedule. Some acquirers offer short/1-year vests for acquired employees — huge if the user is unsure about staying. For private acquirers, equity is only real money if liquidity events (tenders, IPO) continue; check the latest tender valuation.
- **Grandfathering:** Get explicit confirmation current base is preserved, in writing.
- **Retention/severance:** Read for: retention bonus structure (paid over 1-2 years?), severance terms, acceleration of unvested equity on termination. In M&A, this language matters more than a few grand of base.

### Step 4: Check the Acquirer's M&A Playbook

The acquirer's recent acquisition history predicts your integration:
- **Keep-brand model** (founder stays, brand operates semi-independently, hiring continues) → lower near-term risk, gradual consolidation over 1-3 years.
- **Absorb model** (small acqui-hire, capability replicated into a native product) → the acquired product goes into maintenance mode while the acquirer builds its own version.
- Large deals (billions) almost always follow the keep-brand model; the product was the point of the purchase.
- Also check the acquirer's layoff history and performance-review culture — acquired teams usually inherit both.

## Pitfalls

- **Levels.fyi markdown endpoint geo-locates by request origin.** `/companies/<co>/salaries/<category>.md` can silently return another country's data (e.g. Ireland/EUR instead of US). Read the `Location:` header line before trusting it; the HTML page renders the US view.
- **Glassdoor blocks web_extract** (returns nothing). Use search-result snippets or other sources.
- **Self-reported medians look higher than reality.** Levels.fyi customer-service/support medians run well above the real band; always cross-check against H-1B LCA filings before telling the user a number.
- **Don't conflate "your comp is safe" with "your comp is good."** Mid-band at acquisition means no cut now, but also limited growth until re-leveling.
- **Location matters even for remote.** Remote-tier users get band-tuned offers; the letter's location line changes the number.

## References

- `references/stripe-2026-comp-and-mna.md` — Stripe comp data for Product Support Specialist (the OpenRouter Scaled Support equivalent) and Stripe's Bridge/Metronome/Lemon Squeezy acquisition pattern, from Aug 2026 research.
