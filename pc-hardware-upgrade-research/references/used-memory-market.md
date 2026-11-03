# Used memory market (eBay pulls)

## The buffering-type trap (the one that kills the purchase)

- Never buy "server RAM" for a consumer AM4/Intel desktop before confirming it is UNBUFFERED (UDIMM). RDIMM and LRDIMM are the same 288-pin card with the same notch; they seat fine and the machine will not POST — lit DRAM LED, blank screen, no error message. Sellers label both kinds "server memory" with equal confidence.
- Verify by the manufacturer part number, never the listing title: `PC4-xxxxxU` = unbuffered (good), `-E`/`AA-E` suffix = ECC unbuffered (works but niche), `R` suffix, "Registered", "Buffered", or "LRDIMM" = wrong. If the title says server and the part number has an R where the U should be, skip the listing.
- ECC UDIMM does boot on Ryzen consumer boards, but used ECC UDIMMs price 3–5x their non-ECC equivalents. Skip ECC unless the user explicitly wants it.

## What to buy

- Match capacity to slot count: with 4 slots and a 64GB goal, buy 4×16GB single DIMMs. Cheap 2×8GB kits have the best per-GB price on the page and are a dead end — two slots' worth of capacity.
- Prefer 2Rx8 (16 x8 chips) over 1Rx16 (8 x16 chips); x16 parts are cheap and measurably worse on bandwidth and timings.
- Buy matched pairs at minimum, four matched sticks ideally; mixing brands/speed grades forces the slowest common JEDEC profile and may need manual timings to train.

## Speed class

- On a 4-DIMM multi-rank consumer config the IMC trains at 2666–2933 regardless of rating, so an XMP-3200 premium on used sticks is wasted money. Buy JEDEC 2666/2933 pulls and say so.
- Still avoid 2133-grade pulls when 2666 costs the same — the difference is a few percent in memory-bound work for free.

## Sourcing and pricing

- Best value = office-desktop pulls (Dell/HP/Lenovo OEM SK hynix, Samsung, Micron non-ECC UDIMM).
- eBay search pattern: `16gb ddr4 udimm 2666 -rdimm -registered -lrdimm -ecc -sodimm -laptop`, filter Used, sort by price + shipping lowest. The exclusion terms do the real filtering.
- Used DDR4 is often only 40–60% off new (the old-gen supply is drying up) — sanity-check per-GB against new retail before calling it a deal.
- No warranty beyond eBay Money Back Guarantee (DOA/not-as-described, 30 days). Have the buyer run memtest86 before the machine returns to production duty.
