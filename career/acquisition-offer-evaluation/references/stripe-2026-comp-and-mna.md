# Stripe Comp Data & M&A Pattern (researched Aug 2026)

Context: OpenRouter acquired by Stripe for $7B+ (Bloomberg, 2026-08-16; TechCrunch confirms; deal ~5x the May 2026 $1.3B Series B valuation; OpenRouter ~8M developers, 400+ models). OpenRouter "Scaled Support Specialist" was mapped to Stripe **Product Support Specialist** (dev-facing technical support tier using SQL/APIs, owning escalations to engineering, CSAT/contact-rate/SLA metrics).

## Product Support Specialist comp (US)

| Source | Base | Total comp | Notes |
|---|---|---|---|
| Levels.fyi (US median) | $114K | $163K | $29.4K stock/yr + $20.1K bonus; 5-10 yrs exp, 2-4 yrs tenure; small sample, skews high-COL |
| Levels.fyi (US customer-service category overall) | - | $164.5K median | highest reported in category $381K |
| Stripe H-1B LCA filing, NYC, FY2025 | $90,002-$110,000 | - | bluedoor.sh; the legal range Stripe actually filed |
| Stripe job posting, Singapore | S$73.6K-$110.4K | - | non-US context only |

Reality-checked band: **$85-135K base US** depending on location tier and level; typical mid-career hire lands ~$105-115K base. User's $120K sits at/slightly above band midpoint: safe from cuts (grandfathering), but at the ceiling for a standard-slot offer. Upside comes from package structure (base + ~10% bonus + RSUs ≈ $150-165K TC at $120K base) or level mapping up (Senior PSS / Technical Solutions Engineer ≈ $150-200K+ TC).

Stripe equity notes: RSUs, now issuing 1-year vest schedules (100% yr 1) alongside 4-yr (25%/yr) and 2-yr (50%/yr). Liquidity via annual tenders; Feb 2026 tender valued Stripe at $159B. Remote defined as 35+ miles from any Stripe office; pay is location-banded.

## Stripe M&A playbook (the three comparable deals)

- **Bridge ($1.1B, Oct 2024) — keep-brand success case.** Operates as "Bridge, a Stripe company," founder Zach Abrams stayed, keeps its own support org (hiring Product Support Specialists in Mexico City as Bridge). Volume 4x'd in 2025; OCC conditional trust-bank charter Feb 2026; Visa stablecoin-card partnership to 100+ countries Mar 2026; MiCA + EMI licenses in Luxembourg.
- **Metronome ($1B, Dec 2025) — positive, early.** Usage-based billing for AI cos (OpenAI, Anthropic, NVIDIA, Databricks). CEO Scott Woody stayed and active (HumanX 2026). Deal reportedly mostly cash. ~8 months in, honeymoon phase; plan is "unified roadmap" folding into Stripe Billing, so watch for absorption later.
- **Lemon Squeezy (undisclosed, Jul 2024) — friendly maintenance mode.** 13-person MoR team, mostly stayed; product still fully operational 2+ yrs later (evidence: pico.sh payment via LS Aug 2026). But feature velocity slowed and Stripe launched its own MoR (Stripe Managed Payments, Apr 2025) with a migration path being groomed. The floor of the pattern: small deals get brand-harvested.

**Pattern:** Stripe keeps brand + founder + hiring for 1-3 yrs (semi-autonomous arm), then soft-consolidates into a native product line. $7B OpenRouter sits on the Bridge/Metronome end, not the LS end. Integration risk for acquired teams is not firing, it's inheriting Stripe's performance culture (ATR/PIP cycles, intensity complaints in Blind/Glassdoor: WLB ~2.9-3.0 for engineers, management lowest-rated category ~3.0, comp highest ~4.0-4.5).

## Research path used (reproducible)

1. web_search for "<acquirer> <title> salary levels.fyi" + "<acquirer> <title variant> salary glassdoor comparably" (2 searches/turn max — results are huge).
2. web_extract on levels.fyi HTML page for the role category. NOTE: the `.md` endpoint geo-locates by request origin (returned Ireland/EUR); check `Location:` header, use the HTML page for US data.
3. Glassdoor page extract returned nothing (blocked) — fell back to search snippets + H-1B data.
4. web_search "<acquirer> <title> H-1B OR LCA filing" for bluedoor.sh / h1btrends.com anchors.
5. For M&A sentiment: search "<acquirer> <acquired-co> acquisition integration employees sentiment" + "what happened to <acquired-co> after acquisition".
