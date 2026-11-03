---
name: ebay-listing-evaluation
description: >
  Evaluate whether an eBay listing or product purchase is a good deal.
  Covers used/refurb market research, price comparison, and use-case-driven
  product selection. Also applies to general "find me a deal on X" requests.
tags: [web, shopping, research]
triggers:
  - user shares an eBay link and asks about it
  - "is this a good deal"
  - evaluate a product listing
  - find me a deal on / find me a used / find me a refurb
  - product comparison for purchase decisions
---

# eBay Listing Evaluation

## Core Principle: Use Case First
**Always clarify the intended use before recommending a product.** The "best deal" depends entirely on what the user is doing with it. A camera optimized for wildlife zoom is wrong for low-light concerts. A laptop optimized for gaming is wrong for travel. Ask one clarifying question about use case before diving into price research — it changes which specs matter and prevents wasted research on the wrong product.

## Product Research Workflow (for "find me a deal on X" requests)

1. **Clarify use case** — ask what they're using it for if not stated
2. **Identify the specs that actually matter** for that use case (not just what sounds impressive)
3. **Search used/refurb market** — eBay, manufacturer refurb, B&H used, Adorama used, specialized retailers
4. **Compare alternatives** — other models that serve the same use case, including from different brands
5. **Present tiered options** — best value, best overall, budget pick — with clear reasoning tied to the use case
6. **Cross-reference new price** — a used deal is only good if the discount is real

## Pitfalls
- `web_extract` **always fails** on eBay — bot detection, not page content. Do not retry it there; go straight to the browser.
- An eBay search page that renders "Error Page | eBay" / "Something went wrong on our end" is a soft bot block, not a dead site: reload the same URL with 4–6 second waits and it resolves within a few attempts. Retry with backoff before concluding anything about the query.
- The Sold/Completed filter (`LH_Sold=1&LH_Complete=1`) escalates to a hard human-verification wall ("Security Measure" page). Do not attempt to solve it — abandon sold-price data and price from live listings instead.
- The browser snapshot often truncates before showing price/specs
- Don't optimize for the wrong axis (e.g., max zoom when they need low-light performance)

## References
- `references/camera-buying-guide.md` — sensor size vs zoom vs aperture tradeoffs by use case, concert photography quick-ref table

## Steps

1. **Navigate to the listing** with `browser_navigate`
2. **Use `browser_vision`** to extract price, condition (new/used/refurbished), and full specs — this is the most reliable method for eBay
3. **Search for comparable pricing:**
   - Search Amazon for the same model + config (new and "used - like new")
   - Search for the model on other retailers (Walmart, Best Buy) if relevant
   - Search eBay live listings (used filter, price+shipping sort) for market price; sold-price data sits behind a human verification wall — skip it
4. **Extract retailer pages** with `web_extract` (works fine on Amazon, Walmart, etc.)
5. **Deliver verdict** with:
   - % discount vs new and vs used market price
   - Known issues with the specific model (from reviews)
   - Whether it's a fair deal, good deal, or steal
   - Any red flags (battery unknown, cosmetic wear, no returns, etc.)
