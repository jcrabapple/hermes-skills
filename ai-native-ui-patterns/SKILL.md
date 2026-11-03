---
name: ai-native-ui-patterns
description: UI patterns for AI-native agent interfaces.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [Design, UI, Frontend, AI-Agents]
---

# AI-Native UI Patterns

Reference catalog of the 19 AI-native interface primitives from beautifului.dev ("Crafted
primitives for AI-native interfaces", by Turbo Product design studio), plus the site's complete
light/dark design-token system extracted from its live CSS. Use it to design agent UIs — chat
copilots, agent dashboards, RAG surfaces — that show working state, tool activity, and
human-in-the-loop approval without looking like a chat-bubble graveyard.

It does NOT ship the site's React source (the "View code" panels are React+Tailwind snippets);
it captures each component's anatomy, states, and exact token/class conventions so the patterns
can be rebuilt in any stack. Dependency stance: plain CSS custom properties + one Google Font
(Inter); Tailwind classes appear as reference conventions, not requirements.

## When to Use

- Building or restyling an AI agent UI: chat app, copilot, agent dashboard, RAG viewer
- "How should I display tool calls / thinking traces / approvals / sources?"
- Designing streaming answers, loading states, or task progress for an agent product
- User wants the beautifului.dev look or an "AI-native" aesthetic
- Designing Hermes dashboards or any web UI that surfaces agent activity

## Prerequisites

- Nothing beyond a browser. Font: Google Fonts Inter
  (`https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap`).
- Tokens are plain CSS custom properties — define once under `:root` (light) and a
  `.dark` override block.

## How to Run

Knowledge-base skill; no script to execute.

1. Load the reference file for the component you need with
   `skill_view(name="ai-native-ui-patterns", file_path="references/<file>")` — index below.
2. Define the token block in CSS (Quick Reference), then build the component with
   `write_file` as a self-contained HTML file with an inline `<style>`.
3. Inspect with `browser_navigate` on the file, then `browser_vision` to compare against the
   live demo at `https://www.beautifului.dev/#<anchor>`.

## Quick Reference

### Design tokens (light = `:root` defaults; dark = `.dark` overrides)

| Token | Light | Dark |
|---|---|---|
| --page | #fafafb | #17181a |
| --canvas | #f1f2f3 | #1c1d1f |
| --surface | #ffffff | #232427 |
| --inset | #f7f8f9 | #1f2022 |
| --field | #f2f2f3 | #2b2c2f |
| --hover | #f4f5f6 | #2a2b2e |
| --hover-2 | #e7e9eb | #313236 |
| --ink | #1f2124 | #f2f3f4 |
| --ink-2 | #62656b | #a5a8ad |
| --ink-3 | #9a9da3 | #6c6f75 |
| --line | #ecedef | #2e3033 |
| --line-strong | #e0e2e5 | #3a3c40 |
| --accent | #0285ff | #3d9aff |
| --accent-ink | #0170dd | #7ec0ff |
| --accent-tint | #e9f3ff | #3d9aff29 |
| --green | #189a4d | #3dbb72 |
| --green-tint | #e8f5ed | #3dbb7224 |
| --red | #e3474c | #ee5c61 |
| --red-tint | #fcecec | #ee5c6124 |
| --orange | #ef720c | #f68f3c |
| --orange-tint | #fdf1e5 | #f68f3c24 |
| --stripe-bg | #f5f5f5 | #1b1c1e |
| --stripe | #49494913 | #ffffff0e |

- Radii: `--radius-card` 10px, `--radius-control` 8px, `--radius-chip` 6px.
- Easing: `--ease-link` `cubic-bezier(.16,1,.3,1)`; `--ease-out-strong` `cubic-bezier(.23,1,.32,1)`.
- Font: `"Inter", "Inter Fallback", ui-sans-serif, system-ui, sans-serif`. Body 11-13.5px.

### Shadow system (hairline ring + layered elevation)

| Token | Light | Dark |
|---|---|---|
| --shadow-hairline | 0 0 0 1px #ecedef | 0 0 0 1px #2e3033 |
| --shadow-btn | 0 0 0 1px #e0e2e5, 0 1px 2px #1018280d | 0 0 0 1px #3a3c40, 0 1px 2px #0000004d |
| --shadow-card | 0 0 0 1px #ecedef, 0 1px 2px #1018280a, 0 2px 6px #10182808 | 0 0 0 1px #2e3033, 0 1px 2px #0003, 0 2px 6px #0003 |
| --shadow-raised | 0 0 0 1px #ecedef, 0 2px 10px #0000000b | 0 0 0 1px #2e3033, 0 2px 10px #00000038 |
| --shadow-overlay | 0 0 0 1px #ecedef, 0 8px 28px #0001 | 0 0 0 1px #3a3c40, 0 8px 28px #00000057 |
| --shadow-inset-field | inset 0 1px 2px #0000001f | inset 0 1px 2px #0006 |

### Conventions (apply everywhere)

- Type: 11-13.5px. `font-medium` for emphasis; `--ink` primary, `--ink-2` secondary,
  `--ink-3` muted. Numbers, durations, file names: mono + `tabular-nums`.
- Surfaces nest page → canvas → surface → inset → field; inputs sit on `field`, active
  segments pop with `bg-surface shadow-btn`.
- Expand/collapse animates `grid-template-rows` 0fr→1fr (~300ms), never height hacks.
- Keyframes: `fade-in`, `fade-up`, `pop-in` (scale), `pixel-on` (loader cells),
  `shimmer-text` (gradient sweep).
- Status: green = done, red = removed/failed, orange = warning/high confidence, accent =
  selected. Table status dots: To do `#f09a2f`, In Progress `#16a6c7`.
- Press feedback: `active:scale-[0.96]` on icon buttons and nav items.

### Component catalog

| # | Component | Anchor | Anatomy |
|---|---|---|---|
| 01 | Loading State | #loading-state | references/01-activity-states.md |
| 02 | Thinking | #thinking-state | references/01-activity-states.md |
| 03 | Streaming Text | #streaming-text | references/01-activity-states.md |
| 04 | Approval Card | #approval-card | references/02-agent-actions.md |
| 05 | Tool Chips | #tool-chips | references/02-agent-actions.md |
| 06 | Task Rows | #task-rows | references/02-agent-actions.md |
| 09 | Recommendation Card | #recommendation-card | references/02-agent-actions.md |
| 07 | Chat | #chat-composer | references/03-conversation.md |
| 08 | Prompt Bar | #prompt-bar | references/03-conversation.md |
| 19 | Selection Actions | #selection-actions | references/03-conversation.md |
| 10 | Context Cards | #context-cards | references/04-data-surfaces.md |
| 11 | Diff Table | #diff-table | references/04-data-surfaces.md |
| 12 | Records Table | #records-table | references/04-data-surfaces.md |
| 13 | Filter Table | #filter-table | references/04-data-surfaces.md |
| 16 | Insight Cards | #insight-cards | references/04-data-surfaces.md |
| 14 | Sidebar Nav | #sidebar-nav | references/05-chrome.md |
| 15 | Search | #search | references/05-chrome.md |
| 17 | Code Block | #code-block | references/05-chrome.md |
| 18 | Fine-tune Card | #fine-tune-card | references/05-chrome.md |

### Reference files

- `references/01-activity-states.md` — Loading State, Thinking, Streaming Text. Load when
  showing an agent mid-work: loaders, reasoning traces, streamed answers.
- `references/02-agent-actions.md` — Approval Card, Tool Chips, Task Rows, Recommendation
  Card. Load when surfacing tool calls, task lists, HITL approval, agent proposals.
- `references/03-conversation.md` — Chat, Prompt Bar, Selection Actions. Load when building
  a chat panel, composer with @ sources and / commands, or a selection action menu.
- `references/04-data-surfaces.md` — Context Cards, Diff Table, Records Table, Filter Table,
  Insight Cards. Load when showing RAG sources, tabular data, proposed edits, insights.
- `references/05-chrome.md` — Sidebar Nav, Search, Code Block, Fine-tune Card. Load for app
  chrome: navigation, command search, code display, agent-driven tweak panels.

## Procedure

1. Map the interface's states to primitives: working → 01-02, acting → 04-06, conversing →
   07-08, data → 10-13, chrome → 14-19.
2. Load the relevant reference file(s) with `skill_view`.
3. Paste the token + shadow tables into a `<style>` under `:root` and `.dark`; add Inter.
4. Build each component per its anatomy notes with `write_file`.
5. Open the built file with `browser_navigate`, screenshot with `browser_vision`, compare
   against the live anchor.

## Modern Platform & Agent APIs

For the web platform pieces of these interfaces (dialogs, popovers, drawers,
scroll effects, view transitions, forms, dark mode surfaces), search the
`modern-web-guidance` skill before implementing:
`DISABLE_TELEMETRY=1 npx -y modern-web-guidance@latest search "<pattern>"`
then `retrieve <id>`. Its built-in-AI guides (`language-model`, `summarizer`,
`translator`, `language-detection`) and WebMCP guides (`agentic-forms`,
`agentic-javascript-tools`) are the platform-native counterparts to these UI
patterns.

## Pitfalls

- Dark mode is a class override, not a media query: light tokens are `:root` defaults, dark
  values live under `.dark`; demo markup also mixes in `dark:` Tailwind variants.
- The pixel loader is a 3×3 grid of 4px squares, not dots — `grid-cols-[repeat(3,4px)]`
  with `gap-[1.5px]`, or the signature look is lost.
- Confidence meters are three vertical bars (`w-1`, ~10px tall); `--orange` for the
  high-confidence option, `--line-strong` for unlit.
- `--ink-3` doubles as icon stroke color (`stroke="var(--ink-3)"`) — icons stay low-contrast.
- The Records Table uses custom classes (`records-table`, `records-sticky-cell`), not stock
  Tailwind — port the concept (sticky first column, sortable headers), not the names.
- Live demos animate continuously; static rebuilds should render the settled frame
  (opacity 1, `grid-template-rows:1fr`).
- The site ships new components over time ("New components, in your inbox") — re-extract the
  page if the catalog has grown past these 19.

## Verification

`browser_navigate` to the built file and to `https://www.beautifului.dev/#loading-state`,
then `browser_vision` on both. Check: Inter loaded, ink/line contrast correct for the target
theme, radii 10/8/6px, and shadows use the hairline-ring pattern.
