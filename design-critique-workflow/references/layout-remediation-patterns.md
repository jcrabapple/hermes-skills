# Layout Remediation Patterns (card / chart dashboards)

Fixes for the recurring complaints users make about data dashboards:
"there are gaps", "this widget is much too wide", "the columns look
unbalanced". Applies to any card-grid page (analytics dashboards, home
panels, status pages) — vanilla CSS grids, no framework needed.

## 1. Only wide data earns full width

A row that spans the container is justified only when the graphic genuinely
needs the horizontal space (a long time-series area chart, a stacked stream
graph). Everything else goes in an auto-fit multi-column grid:

```css
.cols  { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
.grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; }
```

A map or other fixed-aspect graphic spanning the full width is the classic
case: it renders as a wide band of empty color. Pair it with a companion
card of real content instead:

```css
.map-grid { display: grid; grid-template-columns: 2fr 1fr; gap: 16px; }
@media (max-width: 900px) { .map-grid { grid-template-columns: 1fr; } }
```

## 2. Equal-height rows with centered short content — never shrink-to-content

`align-items: start` on a dashboard grid is the intuitive "fix" for voids and
it is the wrong one: it stops the voids being *inside* cards but relocates
them to the page beside the short card (ragged card bottoms, dead space next
to tall neighbors), which reads worse. Keep the default stretch so every row
shares clean top and bottom edges, and center the content of the short card:

```css
.card.vc { display: flex; flex-direction: column; }
.card.vc .grow-center { flex: 1; display: flex; flex-direction: column; justify-content: center; }
```

Apply to the cards whose content is naturally short: a score/big-number card
beside a long list, a 5-bar chart beside a 10-bar chart, a 3-item list beside
a 12-item list, a fixed-aspect SVG.

## 3. Ragged row lengths

- **A lone leftover card spans the row** in a 3-column grid (a 4-chart
  Activity section = 3 charts + one full-width chart below):
  `@media (min-width: 900px) { #years-card { grid-column: 1 / -1; } }`
- **Move an orphan widget into a thematically matching row** rather than
  leaving it alone in a row of its own — a date-based widget belongs with the
  other date-based cards, not stretched next to a tall chart.
- **Cap ordered thin lists around 10 rows** so they do not tower over their
  row neighbor (a 20-row breakdown beside a small score card).

## 4. Verify, then verify again

- Check computed values, not impressions: `gridTemplateColumns`,
  `alignItems`, and each card's `offsetHeight` vs its content's
  `scrollHeight` (a card slightly taller than its content is padding and a
  header — that is not a void).
- Screenshot at viewport height around a single row, at 1440x900 and ~390x844.
  One squished full-page capture is what produces false "void inside the
  card" reports.
- Confirm mobile is unchanged by a desktop rearrangement (grids that switch to
  a single column under a breakpoint, stat tiles that stay 2-wide).
- Re-measure after the fix; a stale capture can make a corrected layout look
  broken.
