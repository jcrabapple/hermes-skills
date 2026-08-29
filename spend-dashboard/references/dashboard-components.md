# Dashboard v2 — Component Structure

Reference for agents modifying `~/.hermes/spend/dashboard.html`.
The dashboard is a single self-contained HTML file (no build step, no
framework). Chart.js is loaded from CDN; everything else is inline CSS+JS.

## Design system

| Token | Value | Usage |
|-------|-------|-------|
| `--bg` | `#0a0d14` | Page background (near-black with blue undertone) |
| `--bg-card` | `rgba(22, 27, 39, 0.55)` | Card background (translucent for glassmorphism) |
| `--border` | `rgba(255, 255, 255, 0.06)` | Card/table borders |
| `--accent` | `#cba6f7` | Primary accent (mauve) — cost numbers, area chart |
| `--blue` | `#89b4fa` | Secondary accent — links, info pills |
| `--green` | `#a6e3a1` | Positive deltas, "priced" pills |
| `--red` | `#f38ba8` | Negative deltas, critical alerts |
| `--yellow` | `#f9e2af` | Warnings, unpriced pills |

Glassmorphism is achieved with `backdrop-filter: blur(12px) saturate(140%)`
on `.card` and `.kpi` elements. The ambient glow is a `body::before`
pseudo-element with two radial gradients (purple top-left, blue top-right).

## Layout sections (top to bottom)

1. **Header** — sticky, blurred. Logo (gradient square), title, period tabs
   (segmented control), live status pill (pulsing dot).
2. **Alerts** — conditionally rendered from `analytics.alerts[]`.
3. **KPI grid** — 6 cards, responsive grid (6→3→2→1 columns at breakpoints).
4. **Charts row** — 2-column grid: daily area chart (2fr) + hour heatmap (1fr).
5. **Jobs + Models** — 2-column grid.
6. **Providers + Platforms + Cost Sources** — 3-column grid.
7. **Top sessions** — full-width table.
8. **Footer** — data path, refresh cadence, CLI hint.

## KPI cards

Each KPI card has: `.label` (uppercase 10.5px), `.value` (26px tabular-nums),
`.sub` (11.5px dim). The value can contain trend delta pills (`.delta.up` /
`.delta.down` / `.delta.flat`) and unit suffixes (`.unit`).

| Card | Data source | Format |
|------|-------------|--------|
| Total Cost | `summary.total_cost_usd` + `trend.trend_pct` | `$X.XX` + delta pill |
| Daily Average | `forecast.recent_daily_avg_usd` | `$X.XX/day` |
| Projected Monthly | `forecast.projected_monthly_usd` | `$X.XX/mo` + wk/yr sub |
| Tokens | `summary.total_tokens` | Compact: `47.67M` |
| Cache Hit Rate | `summary.cache_hit_rate` | `88.6%` |
| Sessions | `summary.total_sessions` | Int + priced/unpriced pill |

## Daily cost chart

Chart.js line chart with `fill: true` and a vertical gradient fill:

```js
const gradient = ctx.createLinearGradient(0, 0, 0, 220);
gradient.addColorStop(0, 'rgba(203, 166, 247, 0.45)');
gradient.addColorStop(0.6, 'rgba(203, 166, 247, 0.12)');
gradient.addColorStop(1, 'rgba(203, 166, 247, 0)');
```

Line is `borderColor: '#cba6f7'`, `tension: 0.35`, `pointRadius: 0`,
`pointHoverRadius: 6`. Tooltip shows cost + sessions + tokens per day.

## Hour heatmap

Custom HTML grid (NOT Chart.js). 24 cells in a `grid-template-columns:
repeat(24, 1fr)` grid. Color intensity computed in JS:

```js
const intensity = (h.cost || 0) / maxCost;
const alpha = 0.06 + intensity * 0.85;
// High-intensity cells use lavender, low use mauve
```

Each cell shows the cost value (e.g. `4.8`) as text inside. Hover triggers
a floating tooltip (`.tip` div) following the mouse with sessions + cost.

## Cost Sources panel

Reads `summary.cost_sources` which has keys: `stored`,
`override-recomputed`, `override-bad`, `unpriced`. Renders colored bars
(green/accent/yellow/red) with session counts and percentages. Below the
bars: cache hit rate, avg $/session, avg $/1M tokens.

## Data loading

```js
async function loadAnalytics(days) {
  const url = `spend_${days}d.json?t=${Date.now()}`;
  // ?t= cache-busts so the browser fetches fresh data on auto-refresh
}
```

Auto-refresh: `setInterval(() => loadAnalytics(currentDays), 60_000)`.

Period tab click → `loadAnalytics(parseInt(b.dataset.days))`.

## Adding a new section

1. Add a `<div class="card row">` in the `<main>` with a unique `id`.
2. Add a `renderXxx()` function following the pattern of existing renderers
   (`renderJobs()`, `renderModels()`, etc.).
3. Call it from `render()`.
4. Use `.card-title` for the header, `.small-model` for monospace text,
   `.num` + `tabular-nums` for numbers, `.pill` for badges.
5. For charts, use `<div class="chart-wrap"><canvas id="xxx"></canvas></div>`
   and follow the Chart.js defaults already set at the top of `<script>`.
6. For tables, **always wrap in `<div class="table-wrap">`** for mobile
   horizontal scrolling. See "Mobile table scrolling" below.
7. For heatmap-style grids, use `display: grid` + custom cells (no Chart.js).

## Key formatters

| Function | Example output | When to use |
|----------|---------------|-------------|
| `fmtMoney(x)` | `$0.0586` / `$2.25` / `$1,234` | All cost values |
| `fmtInt(x)` | `9,017` | Session/run counts |
| `fmtCompact(x)` | `47.67M` / `413.2k` | Token volumes in tables |
| `fmtPct(x)` | `88.6%` | Rates (input is 0-1) |
| `ago(iso)` | `9m ago` | Timestamps |

## Mobile table scrolling

All tables are wrapped in `<div class="table-wrap">` containers with
`overflow-x: auto` so wide tables scroll horizontally on mobile instead
of compressing columns into unreadability:

```html
<div class="table-wrap">
  <table id="myTable">...</table>
</div>
```

```css
.table-wrap {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;  /* iOS momentum scrolling */
  margin: 0 -4px; padding: 0 4px;
}
table { width: 100%; min-width: 360px; }  /* min-width prevents squish */
```

**When adding a new table**, always wrap it in `.table-wrap`. The `min-width:
360px` on `table` ensures columns keep readable widths; without it the table
tries to fit the viewport and text wraps awkwardly. The thin 6px scrollbar
(`.table-wrap::-webkit-scrollbar`) is styled to match the dark theme.

## CSS classes used in tables

| Class | Effect |
|-------|--------|
| `.table-wrap` | Horizontal scroll container for mobile (wrap every table) |
| `td.num` | `font-variant-numeric: tabular-nums` |
| `td.cost` | Mauve color, medium weight |
| `td.muted` | Dim text color |
| `.bar-track` + `.bar` | Inline percentage bar (width % set inline) |
| `.small-model` | Monospace, smaller, lighter |
| `.pill.warn/bad/good/accent` | Colored badges |

## Pitfalls

- **Chart.js `destroy()` before re-creating**: `renderDailyChart()` destroys
  the previous chart instance before creating a new one on tab switch. Forgetting
  this causes canvas reuse errors.
- **Heatmap `maxCost` guard**: `Math.max(...hours.map(h => h.cost), 0.01)`
  prevents division by zero when all hours have zero cost.
- **`escapeHtml()` on all user-facing strings**: session titles, job names, and
  model names can contain `<`, `>`, `&`. Always wrap with `escapeHtml()`.
- **Flatpak screenshot paths**: Chrome flatpak can't write to `~/.hermes/` or
  `/tmp/`. Use `~/Downloads/` — see "Visual verification" in SKILL.md.
