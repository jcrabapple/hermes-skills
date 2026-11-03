# Conversation — Chat, Prompt Bar, Selection Actions

The surfaces where the user and agent talk.

## 07 Chat (#chat-composer)

"Tabbed chat panel with reasoning replies and a composer."

Anatomy:

- **Panel**: `h-[288px] rounded-[14px] bg-surface shadow-card` — note the 14px radius,
  larger than the 10px card token, for the main conversation container.
- **Tab header**: `border-b border-line p-1.5`; tabs are `aria-pressed` buttons
  (`rounded-[6px] px-2 py-[3px] text-[13px] text-ink`); active tab `bg-field`, inactive
  `opacity-50 hover:opacity-75`. Tabs partition conversation context ("Flavors" /
  "Suppliers"). Right side: icon action buttons `size-6 rounded-[6px] text-ink-3
  hover:bg-hover hover:text-ink-2`.
- **Messages**: user bubble; agent replies render reasoning steps inline above the answer —
  each step is a small line ("Sales History Flavor Data for 4s") followed by the
  final paragraph. The agent reply keeps the trace attached to the message instead of
  hiding it behind a chevron.
- **Composer**: input with placeholder "Prompt or tag a flavor with @"; Send is disabled
  while empty (`[disabled]`). @-mentioning is advertised in the placeholder itself.

Design rule: reasoning stays visible inside the message; tabs separate contexts, not
features; the composer only enables when there is something to send.

## 08 Prompt Bar (#prompt-bar)

"Composer with @ sources, / commands, model picker, and dictation."

Anatomy (bottom-up):

- **Composer**: attachment button (paperclip) + input (placeholder "Write a message…") +
  **model picker pill** ("Vanilla 1" — whimsical model names are a brand choice, use real
  model names in production) + **dictation** (mic) + Send.
- **Source picker popover** (opens on @): `rounded-[10px] bg-surface p-1 shadow-raised`,
  `pop-in 180ms`; rows `h-9 gap-2.5 rounded-[6px] px-2` = source icon + name + description:
  - "Add photos & files — Upload from your computer"
  - "Scoop Data — Sales & churn metrics"
  - "Flavor records — 26 makers, tags, links"
  - "Web search — Real-time news and info"
  - "Figma — Design-to-code workflows"
  - "Slack — Read and manage Slack"
  - "Gmail — Read and manage Gmail" with a **Connect** button (unauthed sources show a
    connect CTA inline, not a dead row)
  - keyboard navigation via an absolutely-positioned `bg-hover` highlight that slides
    between rows (top/height transitions, 220ms).
- **Command menu** (opens on /): same popover shape, rows like "/compareFlavor vs. last
  summer", "/churn-plan Draft a churn schedule", "/restock Build a reorder list",
  "/draft-email Write a supplier email", "/summarize Digest the thread so far".
- Composer shape variants: **Rounded** / **Pill**.

Design rule: @ = sources (things to attach), / = commands (actions to run) — keep the two
menus visually identical but semantically separate; connected vs unconnected sources are
communicated by the row's trailing CTA.

## 19 Selection Actions (#selection-actions)

"Highlight a passage and hand it to the agent to rewrite."

Anatomy:

- **Selection highlight**: `box-decoration-clone rounded-[3px] bg-[color-mix(in_srgb,
  var(--accent)_14%,var(--surface))]` — color-mix keeps the tint theme-aware.
- **Popover**: floats above the selection; `rounded-full bg-surface p-1 shadow-overlay`
  (the highest elevation in the system — overlays use shadow-overlay), `pop-in 220ms`,
  positioned with `transform: translate3d(...) translateX(-50%)`, 320ms
  `cubic-bezier(0.77,0,0.175,1)` repositioning as the selection changes.
- **Actions**: verb row — Explain, Improve, Shorten, Tone, Grammar — icon + label, each
  optional; items collapse by max-width animation as space runs out.

Design rule: verbs only, no "Ask AI" button; the popover appears ON selection end, not on
click; actions target the highlighted text and nothing else.
