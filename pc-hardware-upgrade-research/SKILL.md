---
name: pc-hardware-upgrade-research
description: Use for questions about Jason's installed PC hardware.
version: 1.0
author: damien
license: MIT
metadata:
  hermes:
    tags: [hardware, ram, upgrades, specs, pricing]
    related_skills: [product-recommendation-research]
---

# PC hardware upgrade research

## When to Use

Use when Jason asks about installed PC hardware or an upgrade ceiling — "is X the max", "what RAM/CPU do I have", "can this board take more", or asks for upgrade options with prices. Identifies hardware live from the running system, verifies the real ceiling from board + CPU specs, and researches current retail prices.

## Always-on rules

- Ground every spec claim in two places: the live system AND the vendor spec page. Never answer "is this the max" from memory — board and CPU limits both gate the answer, and either one alone can mislead.
- Read hardware identity from the kernel first; `dmidecode` needs root and is unnecessary for most questions.
- When quoting a price you could not load on the retailer's own page, say so and give the range from trackers instead of the single number.
- End with a concrete pick: name the exact SKU, price, and the one or two caveats (BIOS, slot count, speed class), not just a table of options.

## Procedure

1. **Identify the hardware live.**
   - Board: `/sys/devices/virtual/dmi/id/board_{vendor,name,version}` (world-readable).
   - CPU: `lscpu` (model, cores; spec page gives official max memory).
   - RAM modules: read the SPD EEPROMs — `ls /sys/bus/i2c/drivers/ee1004/*/eeprom` (world-readable; `ee1004` is the DDR4 SPD driver). Each file is 512 bytes; scan bytes ~320–345 for the maker's part number (printable uppercase run), then decode the maker's spec page for module size, kit config, speed class, and XMP voltage. Count populated DIMMs from the number of SPD EEPROMs present.
   - Count slots from the board spec page. Note whether free slots exist — a ceiling above installed capacity is unreachable if all slots are full; upgrade means replacement, not addition.
2. **Determine the upgrade ceiling.** Check the board's spec page for max capacity and supported module densities, AND the CPU's official max memory (wikichip or vendor page). The real ceiling is the minimum of the two.
3. **Check the BIOS version and update gate.**
   - Current version: `/sys/devices/virtual/dmi/id/bios_version` and `bios_date`.
   - Fetch the vendor's BIOS list for the board: latest version + changelog. A launch-date BIOS is a red flag before ANY memory swap — later AGESA versions add memory density support and multi-DIMM compatibility fixes. Recommend flashing first, before buying the new RAM.
   - When the user asks for (or agrees to) the actual flash, follow `references/bios-flash.md` — full procedure: ROM download + SHA256 verify, USB prep with a wrong-device guard, service-host reboot sequencing, Instant Flash steps, post-flash defaults, and the no-recovery (no Flashback) risk callout.
4. **Research prices.**
   - web_search for exact candidate SKUs plus a per-GB market page (component price tracker for the capacity/generation). Median $/GB across listings is the fair-price baseline; per-SKU snippets give candidates.
   - Verify the top candidate's price on its own product page. If the retailer bot-walls the fetch (Cloudflare), fall back to price-tracker pages, the retailer's category-page snippet, and price-history aggregators — report a RANGE and flag that the exact price must be confirmed at checkout.
   - Filter junk: kits far below median are usually older speed grades (2133/2666) or OEM replacement listings — a downgrade, not a deal. State the speed/CL class explicitly when rejecting them.
5. **Recommend.** Prefer the kit matching the existing modules' series, speed class, and timings (XMP carries over unchanged). Call out: 4-DIMM multi-rank configs may not hold XMP speed on AMD IMCs (2933–3000 is a normal fallback), and selling the displaced modules recoups part of the cost when the used market for that generation is hot.
6. **Used market (when the user is open to it).** Follow `references/used-memory-market.md` — the RDIMM/UDIMM verification and slot-count rules are mandatory there; quoting used prices without checking module type is how the buyer ends up with RAM that will not POST.

## Pitfalls

- Do not hand-decode a single ambiguous SPD byte and assert rank/module-size from it — byte offsets shift between SPD revisions. The part number's official spec wins every conflict.
- A retailer product-page extract that returns nav-plus-header with no `$` anywhere means the page, not the price, is missing (price is JS-rendered). Report the gap instead of quoting a stale tracker number as gospel.

## References

- `references/spd-decode.md` — DDR4 SPD byte decode cheat-sheet (fields, density table, part-number extraction snippet).
- `references/used-memory-market.md` — buying used RAM (RDIMM trap, part-number verification, slot-count and speed-class rules, eBay search patterns).
- `references/bios-flash.md` — full BIOS flash procedure: ROM verification, USB prep, service-host reboot sequencing, Instant Flash steps, post-flash defaults, recovery-risk assessment.
