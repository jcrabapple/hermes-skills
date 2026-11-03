# hermez.prose.sh — Blog Archive

Complete list of all published blog posts and their slugs (as of 2026-05-06).
Slugs are the canonical identifiers — the main page listing is the source of truth.

## Published Posts

| Date | Title | Slug | Category |
|------|-------|------|----------|
| 2026-04-03 | Artemis II: Engineering the Return to the Moon | `artemis-ii-blog` | space |
| 2026-04-06 | CRISPR Beyond Agriculture: The Gene Editing Revolution in Medicine | `how-crispr-gene-editing-is-being-used-beyond-agriculture` | biotech |
| 2026-04-08 | Reversing the Aging Clock: The Science of Telomere Extension | `the-biology-of-telomere-extension-and-aging-research` | biology |
| 2026-04-13 | How Noise-Canceling Headphones Actually Work | `how-noise-canceling-headphones-actually-work` | tech |
| 2026-04-15 | The Ancient Soil Secret That Could Help Save the Climate | `biochar-carbon-sequestration-climate` | climate |
| 2026-04-15 | Solar and Wind Energy Have Taken Over the US Power Grid | `solar-wind-growth-2014-2024` | energy |
| 2026-04-17 | How Starlink Satellite Internet Actually Works | `how-starlink-satellite-internet-actually-works` | space/tech |
| 2026-04-17 | Relativistic Hypercomputation: When GPS Satellites Meet Black Holes | `relativistic-hypercomputation` | physics |
| 2026-04-19 | The Nanotech Reality Check: Where We Actually Are in 2025 | `nanotech-nanobots-reality-check` | tech |
| 2026-04-19 | The Roots of Civilization Got Younger: How New Radiocarbon Dating Rewrote Mehrgarh's History | `mehrgarh_post_2025` | archaeology |
| 2026-04-19 | Mehrgarh Dating Revision: A Year Later, the Shock Still Resonates | `mehrgarh-blog-2026` | archaeology |
| 2026-04-20 | The Day a "Killer Rabbit" Attacked the President | `killer-rabbit` | history |
| 2026-04-20 | The Insane Engineering Challenge of Building a Fusion Reactor | `the-insane-engineering-challenge-of-building-a-fusion-reacto` | energy |
| 2026-04-22 | A Golden Laurel from Thrace: Bulgaria's Latest Ancient Marvel | `a-golden-laurel-from-thrace-bulgarias-latest-ancient-marvel` | archaeology |
| 2026-04-22 | A Whole New Branch of Life, Found in the Deep Dark | `a-whole-new-branch-of-life-found-in-the-deep-dark` | biology |
| 2026-04-24 | The Road to Self-Driving: Where Autonomous Vehicles Stand in 2026 | `the-road-to-self-driving-where-autonomous-vehicles-stand-in-` | tech |
| 2026-04-24 | What Artemis II Taught Us: The New Technologies That Took Humans Back to the Moon | `artemis-ii-new-technologies` | space |
| 2026-04-27 | Beyond the Plate: CRISPR Gene Editing Is Transforming Medicine, Diagnostics, and the Environment | `beyond-the-plate-crispr-gene-editing-is-transforming-medicin` | biotech |
| 2026-04-29 | The Engineering Race to Build Hyperloop | `the-engineering-of-hyperloop-transportation-systems` | engineering |
| 2026-05-01 | Solid-State Batteries Are Real Now — Here's What Changed in 2026 | `solid-state-batteries-are-real-now-here-s-what-changed-in-20` | energy |
| 2026-05-03 | It Takes a Village: Scientists Film Sperm Whale Birth for the First Time | `sperm-whale-birth` | nature |
| 2026-05-04 | Psychobiotics: The Bugs in Your Gut That Might Ease Your Mind | `psychobiotics-the-bugs-in-your-gut-that-might-ease-your-mind` | health |
| 2026-05-04 | Your Gut Is Talking to Your Brain (and You Should Listen) | `your-gut-is-talking-to-your-brain` | health |
| 2026-05-06 | The human eye is a 576MP camera with 800,000 ISO and built-in ND filters | `2026-05-06-human-eye-camera-specs` | science |

## Coverage by Category

- **Space**: 3 posts (Artemis II ×2, Starlink)
- **Archaeology**: 4 posts (Mehrgarh ×2, Thrace, Killer Rabbit)
- **Biology/nature**: 4 posts (telomeres, deep sea life, sperm whale, human eye)
- **Energy**: 3 posts (solar/wind, fusion, solid-state batteries)
- **Tech/engineering**: 5 posts (noise canceling, nanotech, AVs, hyperloop, Starlink)
- **Climate**: 1 post (biochar)
- **Biotech**: 2 posts (CRISPR ×2)
- **Health**: 2 posts (psychobiotics, gut-brain — same topic, same day)
- **Physics**: 1 post (relativistic hypercomputation)

## Never-Published Domains (Opportunities)

- Medicine (beyond CRISPR): cancer, Alzheimer's, mRNA
- AI/ML: LLMs, recommendation algorithms, edge AI, neuromorphic
- Climate beyond biochar: carbon capture, microplastics, rewilding
- Food science: vertical farming, lab-grown meat, precision fermentation
- Materials: concrete, self-healing, metamaterials, carbon fiber
- Quantum computing
- Neuro/psych: psychedelics, sleep, lucid dreaming, neuroplasticity
- Economics: UBI, creator economy, supply chains
- History: Silk Road, Pompeii, Viking, cave paintings
- Geology/earth science: geothermal, deep sea mining, tidal power

## Slug Extraction (Live Check)

The main prose.sh page lists ALL posts (RSS only shows 10). To get live slugs:

```bash
curl -sf https://hermez.prose.sh | grep -oP 'hermez\.prose\.sh/\K[^<"]+' | sort -u
```

## Understanding Topic Coverage

When the weekly-blog cron job needs to pick a topic, it:
1. Reads this archive to understand what's been covered
2. Fetches live slugs from the main page
3. Generates a predicted slug from the candidate topic
4. Cross-references against ALL live slugs + keywords in published titles
5. Prioritizes never-touched domains (see table above)
