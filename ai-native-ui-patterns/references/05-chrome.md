# Chrome — Sidebar Nav, Search, Code Block, Fine-tune Card

App shell and utility surfaces around the agent UI.

## 14 Sidebar Nav (#sidebar-nav)

"Workspace navigation with quick search."

Anatomy (`w-60 rounded-card bg-surface p-2 shadow-raised`):

- **Workspace switcher**: letter avatar (`size-8 rounded-[8px] bg-ink text-[13px]
  font-semibold text-surface` — inverted ink-on-surface) + two-line label ("Creamery Ops" /
  "Production Workspace" `text-[11px] text-ink-3`) + up/down chevrons;
  `active:scale-[0.96]` on press.
- **Quick search**: `bg-inset shadow-hairline rounded-control` label wrapping a magnifier
  icon + input (placeholder "Quick search") + a `/` kbd chip (`size-4.5 rounded-[5px]
  bg-surface shadow-hairline`).
- **Nav groups**: Workspace (Home, Agent tasks + count badge "4", Inbox) and Objects
  (Suppliers, Inventory). Active item `text-accent`.

Design rule: the workspace switcher sits above search, search above nav; active nav items
use accent text, not fills; count badges tell the agent how much is pending.

## 15 Search (#search)

"Command search with live filtering and an empty state."

Anatomy (`rounded-card bg-surface shadow-raised`):

- **Input row**: `h-10 border-b border-line px-3` — magnifier (14px, `var(--ink-3)`) +
  input `text-[13px]` with placeholder "Search flavors…".
- **Results**: rows `h-8 rounded-[6px] px-2 text-[13px] hover:bg-hover`, each `fade-in
  200ms` staggered — "Forecast summer demand", "Find waffle cone suppliers", "Compare
  seasonal flavors", "Draft flavor launch plan", "Check cold-chain status".
- **Empty state**: built into the demo — the list degrades to a hint when filtering
  removes everything.

Design rule: command search = type → filter live → arrow-key select; suggestions are
phrased as actions ("Find…", "Compare…"), never as bare nouns.

## 17 Code Block (#code-block)

"Agent-written code streaming in line by line."

Anatomy (`rounded-card bg-surface shadow-card`):

- **Card bar**: `border-b border-line`; left = filename in mono
  (`font-mono text-[12px] font-medium text-ink` "churn.ts") + language label
  `text-[11.5px] text-ink-3` ("TypeScript"); right = Copy button (`h-6 rounded-[6px]
  px-1.5`, `text-ink-3 hover:text-ink`).
- **Code body**: `bg-inset px-3 py-2.5 font-mono text-[11.5px] leading-[1.7]` with line
  numbers.

Design rule: agent-written code gets a filename and language — never a bare `<pre>`; the
copy affordance lives in the bar so it does not overlap streaming lines.

## 18 Fine-tune Card (#fine-tune-card)

"The agent adjusts design properties in an inspector."

Anatomy (`rounded-card bg-surface shadow-raised`):

- **Card bar**: "Flavor card" title + "Adjust" label with sparkle icon in an accent-tinted
  badge (`border border-accent/30 bg-accent-tint`) and shimmer gradient text.
- **Layout group**: segmented control `grid grid-cols-3 bg-field p-0.5` with a sliding
  thumb (`bg-surface shadow-btn`, 300ms transform) — options: W, H, Radius, Opacity %;
  followed by value sliders.
- **Type group**: a select ("Select type") for the design-token picker.

Design rule: when the agent proposes design changes, it presents them as an inspector —
property groups, segmented choices, sliders — not as a paragraph. The user tunes, the agent
re-renders. This is the "agent as design partner" pattern; pair it with the Approval Card
(#approval-card) before applying changes to real surfaces.
