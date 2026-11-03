# Data Surfaces — Context Cards, Tables, Insight Cards

Where retrieved knowledge and structured data meet the user.

## 10 Context Cards (#context-cards)

"Retrieved knowledge chunks with their sources."

Anatomy:

- **Header row**: "All chunks" `text-[13px] font-semibold text-ink` + count badge
  `rounded-md bg-inset px-1.5 text-[11.5px] text-ink-2 shadow-hairline tabular-nums` ("32").
- **Card**: `rounded-card bg-surface shadow-card`, staggered `fade-up 400ms`.
- **Card bar**: `border-b border-line`; left = doc-type icon + chunk title
  `text-[13px] font-medium text-ink` ("Vendor onboarding rule"); right = size
  `text-[12px] text-ink-3 tabular-nums` ("290 characters" / "1,250 characters").
- **Body**: `px-3 pt-2 pb-1 text-[12.5px] leading-relaxed text-ink-2` — the chunk text.
- **Source badge**: pill `rounded-full bg-inset px-2 shadow-btn hover:bg-hover` with a
  file-type glyph — a `size-3.5 rounded-[4px]` square, `bg-red text-white text-[7px]
  font-bold` labeled "PDF" (or equivalent for CSV) — followed by the filename
  ("Dairy Onboarding SOP.pdf", "Sales Velocity Export.csv").

Design rule: every chunk carries (title, size, file glyph, filename) — provenance is not
optional; the "All chunks N" header makes retrieval volume visible before the user opens
anything.

## 11 Diff Table (#diff-table)

"AI-proposed edits sweeping through tabular data."

Anatomy:

- **Card**: `rounded-card bg-surface shadow-card` with card-bar title "Proposed menu
  cleanup" `text-[12.5px] font-medium text-ink`.
- **Table**: `table-fixed border-collapse text-left`; explicit `colgroup` widths
  (`w-[34%]` / `w-[30%]` / `w-[36%]`); `thead` row `border-b border-line`, headers
  `text-[12px] font-medium text-ink-3`.
- **Changed rows**: background `var(--red-tint)` (deletions); changed cells render
  `color: var(--red)` with `text-decoration-line` strikethrough; surviving cells fade to
  `opacity 0.55`. Unchanged rows: `hover:bg-hover`, `last:border-0`.
- **Transitions**: 400ms on background/color/opacity so the diff sweeps visibly.

Design rule: deletion = red tint + strikethrough on the cell, not row highlights; the
proposal keeps context rows intact at full strength and only demotes the edited values.
Think "git diff", not "spreadsheet."

## 12 Records Table (#records-table)

"CRM-style grid with tags, sorting, and relationship status."

Anatomy (note: this demo uses custom CSS classes — `records-table`, `records-sticky-cell`
— instead of stock Tailwind):

- **Columns**: checkbox (select all + per-row) | Company | Categories | Last interaction |
  Connection strength | Links.
- **Company cell**: letter avatar + name with city ("Aurora Scoops — Reykjavík").
- **Categories**: tag chips per row ("Gelato", "Seasonal", "Cafe", "B2B", "Wholesale",
  "Vegan", "Dairy-free", "Local"…).
- **Last interaction**: relative time — "9 days ago", "3 weeks ago", "almost 2 years ago",
  "No contact".
- **Connection strength**: 5-step ordinal — Very strong / Weak / Very weak / No
  communication.
- **Links**: bare domains (aurora-scoops.example.com) or "—".
- **Chrome**: sortable header buttons with icons; first column sticky on horizontal
  scroll; footer aggregates: "26 count | Add calculation | 44% average | 19 links".

Design rule: relationship status is rendered as words, not badges — "Very weak" is honest
and scannable; the footer aggregates answer the question ("how many, how strong?") without
a query.

## 13 Filter Table (#filter-table)

"Status chips that reorganize live data."

Anatomy:

- **Filter chip row** (scrollable, no scrollbar): pills `rounded-full px-2.5 h-6.5
  text-[12px] font-medium`; active chip `bg-surface text-ink shadow-btn`, inactive
  `text-ink-2 hover:bg-hover`. Each chip = status dot + label + count badge
  (`rounded-[4px] px-1 text-[10.5px] tabular-nums`, `bg-field` when active):
  - All 5
  - To do 2 — dot `#f09a2f`
  - In Progress 2 — dot `#16a6c7`
  - Completed 1 — dot green
- **Table**: Task name | Date | Status | Advisor.

Design rule: filters are chips with live counts, one click re-partitions the same data —
the counts make the filter row double as a status summary.

## 16 Insight Cards (#insight-cards)

"Paged agent insights with scrub-ready live charts."

Anatomy:

- **Header**: "Insights" `text-[13px] font-semibold text-ink` + count
  `text-[13px] text-ink-3 tabular-nums` ("3") + prev/next pager buttons (`size-6
  rounded-[6px]`, `active:scale-[0.96]`).
- **Page transition**: `transition-[opacity,filter] duration-250` — cards blur and fade
  between pages instead of sliding.
- **Claim text**: `text-[12.5px] leading-relaxed text-ink-2` with inline @-mention chip
  (`@Creamery` with an orange dot) and inline mono deltas: "down `-6%` or `-$2,453.44`",
  "Mint Chip `-4.41%` `-$2,377.66`", "Pistachio `+1.15%` `+$617.22`".
- **Chart**: "Trend snapshot" mini chart with a **Snapshot** button (scrub-to-inspect).
- **Follow-up**: a closing question button ("Should I rebalance flavors?") that hands the
  insight back to the agent.

Design rule: one claim per card, stated as a sentence with the numbers inline; the pager
makes insights consumable one at a time; each insight ends in an action.
