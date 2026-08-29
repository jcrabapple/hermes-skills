# Original ContribScout Evaluation

Analysis of [Sworntech-dev/contribscout](https://github.com/Sworntech-dev/contribscout) — the project that inspired this skill. Evaluated June 2026.

## What the original does

Next.js app deployed on Vercel. TypeScript (95%) + Python skill layer. Searches GitHub for contribution opportunities, scores them with a "Role Opportunity Score", and produces contribution briefs + PR readiness kits. Has a Stripe test-mode integration and a "Judge Demo Package" for hackathon presentation.

70 commits, 0 stars, single contributor, ~3 weeks old at time of evaluation. Hackathon project.

## What's worth keeping

- **Scoring dimensions are right.** Freshness, docs gaps, issue quality, saturation risk, contribution paths — these are the correct things to measure. The original just measures them with arbitrary weights instead of judgment.
- **Noise filtering logic** is genuinely well-engineered. Keyword stuffing penalties, fork ratio checks, noise term lists — ported to this skill's enrichment phase.
- **Multi-tier fallback** (strict → relaxed → minimal) for live data fetching — smart engineering for handling API failures gracefully.
- **The "Role Opportunity Score" concept** — ranking repos by where a contributor can create visible value, not by popularity — is the correct framing and is preserved in this skill's discovery phase (sort by stars ascending).
- **Proof Vault concept** (tracking your contributions) — preserved as `data/contributions.json`.

## What was discarded

- **Next.js app, Vercel deployment, Stripe integration** — hackathon theater. A scheduled Hermes skill delivering to Discord is more useful for the actual use case.
- **Arbitrary scoring weights** (`roleOpportunityScore * 0.62`, `+12` for freshness, `-22` for no contribution path) — replaced by LLM analysis that reads actual repo content.
- **Hardcoded Web3/crypto search terms** — half the default keywords were defi/wallet/zk/onchain. Irrelevant for general use.
- **The `contribscout_skill.py`** — was just an API client that fetched JSON and formatted it as markdown. Not a real skill.
- **"Agent" branding** — `runContribScoutAgent` is a pure TypeScript scoring pipeline with hardcoded weights and template-based output. No LLM, no reasoning, no agency. Calling it an "agent" was generous.

## Key design difference

The original has a **heuristic engine with nice formatting**. This skill has a **mechanical pipeline (discovery + enrichment) feeding an LLM analysis phase**. The LLM reads actual README content, issue titles, and commit messages to produce specific, contextual analysis — something no scoring weight can replicate.

The trade-off: the original gives you a browsable dashboard. This skill gives you a curated report that arrives on schedule. For someone who wants to opportunistically build visibility without actively browsing, the report model fits better.

## Origin

Born from the user asking "What do you think about this?" about the original repo, then saying "We could fork it, improve it, and run our own version." Decision was to skip the fork and write clean from scratch — the reusable parts (noise filtering, search strategies) were small enough that porting was faster than maintaining a fork relationship.
