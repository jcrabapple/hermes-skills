# Activity States — Loading, Thinking, Streaming

Patterns for the moments the agent is working and the user is watching.

## 01 Loading State (#loading-state)

"Pixel-grid loader with shimmer and elapsed time."

Anatomy (three parts in a row):

- **Pixel grid** — 3x3 grid of tiny squares: `grid grid-cols-[repeat(3,4px)] gap-[1.5px]`;
  each cell `size-[4px] bg-ink rounded-[1px]` at opacity 0.15, animated with
  `pixel-on 650ms ease-in-out` and staggered delays 0/90/180/270ms. This is the signature
  visual — small, precise, not a spinner.
- **Label** — shimmer gradient text: `bg-clip-text text-transparent` over
  `linear-gradient(90deg, var(--ink-3) 35%, var(--ink) 50%, var(--ink-3) 65%)` with
  `background-size: 200% 100%`, `shimmer-text 1.4s linear infinite` ("Churning").
- **Elapsed timer** — `font-mono text-[12px] text-ink-3 tabular-nums` ("1m 13.8s").
  Mono + tabular so digits never jitter.

Variant switcher: centered pill `rounded-full bg-field p-0.5`; active option
`bg-surface text-ink shadow-btn`, inactive `text-ink-3 hover:text-ink-2`, text-[11.5px]
font-medium. Variants: **Drive** (pixel grid), **Dots**, **Orbit**.

Demo frame convention: `rounded-window bg-canvas p-3 shadow-hairline`, min-height ~272px,
content centered — every component demo on the site uses this surface.

## 02 Thinking (#thinking-state)

"Expandable traces — steps, reasoning, search, coding."

Anatomy:

- **Header row** (collapsed state): 4-point sparkle icon (`fill="var(--ink-3)"`) + label
  `text-[13px] font-medium text-ink-2` ("Thought for 4 seconds") + chevron (14px,
  `stroke="var(--ink-3)"`) that rotates 180deg when expanded. Row hit area:
  `-mx-1.5 px-1.5 py-1 rounded-control hover:bg-hover-2`.
- **Trace list** (expanded): a vertical timeline — 1px line `w-px bg-line` positioned at
  `left-[3px]` with animated height — plus step rows: 14px check icon
  (`stroke="var(--ink-3)"`) + label `text-[12.5px] font-medium text-ink` in a
  `min-h-7 rounded-[6px] px-1.5` row.
- **Stagger**: rows animate `fade-up 320ms cubic-bezier(0.23,1,0.32,1)` with 0/120/240ms
  delays, so completed steps cascade in.
- **Expand animation**: `grid transition-[grid-template-rows,opacity]` 0fr→1fr with inner
  `overflow-hidden` — the universal expand/collapse trick across the whole catalog.

Step naming convention: verb phrase + object + optional count ("Reading flavor briefs",
"Comparing tasting notes 6 flavors", "Writing the scoop report"). Two words, present
participle.

Channel tabs: **Steps / Reasoning / Search / Coding** — the same trace engine renders four
channels; tabs pick which one the user sees.

## 03 Streaming Text (#streaming-text)

"Streamed answer with inline sources, actions, and follow-ups."

Anatomy (top to bottom as the answer streams):

- **Answer paragraph** — text-[13px]; inline source links appear mid-sentence (e.g.
  "…margins beat vanilla by 8 points. <link>scoopdata.io</link> Stone-fruit flavors…").
- **Action row** — small icon-only buttons (`aria-label="Action"`), hover-revealed.
- **Sources button** — labeled with a count ("10 sources"); expands a source list where
  each row is `Sitename domain` — name in ink, domain in ink-3 (e.g. "Scoop Data
  scoopdata.io", "Trends Index trends.google.com").
- **Follow-ups** — section label ("Follow-ups") + suggestion buttons phrased as the next
  question ("Which flavors sell best in winter", "Compare gelato and soft serve margins").
  These are one-click prompts, not static links.

Design rules this component encodes:

- Sources are claims to verify, so they get both an inline link and a discoverable list.
- Actions attach after the paragraph completes — don't put buttons in the text flow.
- Follow-ups turn the answer into a conversation without a composer.

Build notes: the streamed paragraph and the trailing UI share the same `--ink`/`--ink-3`
hierarchy; the "sources" affordance uses the shadow-btn treatment, and follow-up buttons
read as plain text rows with hover — no chrome, no card borders.
