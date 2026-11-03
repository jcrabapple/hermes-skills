---
name: product-recommendation-research
description: Use when researching or comparing products to buy.
---

# Product recommendation research

## Procedure

1. **Clarify the deciding constraint only if it changes the recommendation.** For products with clear categories (single- vs two-stage, size classes), one narrowing question up front beats a generic list. For anything else, act on the obvious default interpretation and answer.
2. **Search the web for current reviews/prices** (2-3 parallel queries: 'best <product> <budget> <year> review' plus a brand/spec comparison query). Pull spec tables and price ranges from the results.
3. **Lead with a verdict**, then the reasoning. Format: a one-line pick first, then short bullets per option with the spec that decides it (e.g. intake height, not peak wattage), then caveats. Skip the research narrative.
4. **End with at most one question** that would refine the pick (driveway length, usage pattern). Not a questionnaire.

## Pitfalls

- **SEO listicles are the dominant source and they disagree.** Verify model numbers across sources before asserting: the same model appears under multiple SKUs, and sources contradict each other on fundamental specs (single- vs two-stage, included battery count, price by hundreds of dollars). Cross-check the deciding spec against the manufacturer page or a spec-dedicated site when it changes the verdict.
- **State price ranges, not point prices.** Listicle prices vary widely and are often stale. Quote 'about $X to $Y' and tell the user to check the current listing.
- **Treat third-party pricing tables as hearsay.** Competitors publish each other's plan limits (stale or inflated) and aggregator sites invent numbers; only the vendor's own pricing/checkout page counts. When that page renders blank to a text extractor (JavaScript app), fall back to its checkout/license URL or the official FAQ rather than a third-party table.
- **For 'where should this service live?' questions, recon before opining.** Measure RTT from the user's network to the candidate host (compare against a benchmark like 1.1.1.1), IP-locate it, and check ports-in-use, firewall, and what binds 80/443 (via peer agent if remote), so the recommendation cites measured numbers instead of generic latency fears (see references/dns-ad-blocking.md for the worked case).
- **Correct your own earlier errors explicitly** when new evidence contradicts an earlier turn. Name the mistake plainly ('I called X a two-stage; it's single-stage'). Hiding a reversal looks like flakiness; a flat correction looks like rigor.
- **Battery-platform ownership is a first-class spec.** If the user already owns tool batteries (Ryobi 40V, EGO 56V, DeWalt), platform compatibility can beat spec-sheet superiority. Bare-tool pricing only wins if the user already owns compatible high-capacity packs; run the tool-only + battery-pack math against the kit price before recommending bare tool (see references/battery-platforms.md).
- **Quote limiting specs, not marketing claims.** Rated throw/depth numbers are best-case; find what owners report in adverse conditions (wet vs powder) and give both. Coverage claims ('25 car spaces') are powder assumptions.
- **Say what you could not verify.** Prices, 'tested' claims, and star ratings from listicles are unverifiable; flag them as such rather than presenting as confirmed.

## Reference

- references/battery-platforms.md — cordless outdoor-power battery platforms and the kit vs bare-tool math.
- references/personal-care-products.md — skincare/sunscreen/cosmetics picks: verify the exact product's ingredient list (formulations vary within one brand), fragrance is the deciding ingredient for sensitive skin, and SPF/dose caveats to state.
- references/dns-ad-blocking.md — hosted DNS-filter comparison, self-hosted comparators, and where a self-hosted resolver should live.
