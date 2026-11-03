# Agent Actions — Approval, Tool Chips, Task Rows, Recommendation

Patterns for when the agent does things the user must see, judge, or approve.

## 04 Approval Card (#approval-card)

"Human-in-the-loop questions the agent asks before acting."

Anatomy:

- **Trigger**: a plain button ("Open approval") styled `rounded-control bg-surface px-3 py-2
  text-[12.5px] font-medium text-ink shadow-btn hover:bg-hover` — the card itself appears
  as a modal/card when the agent needs a decision.
- **Question**: headline ("How many flavors should we launch?").
- **Options**: radio-style list, one row per choice with the option name and a parenthetical
  qualifier — "Three (core line)", "Five (full case)", "Just one hero".

Design rule: the approval card is the ONLY component in the catalog that blocks the agent —
every other pattern is observational. Use it sparingly, for irreversible or costly actions.
Options should be noun-phrase options with concrete qualifiers, not free-text.

## 05 Tool Chips (#tool-chips)

"Code edits and tool calls as compact chips."

Collapsed: a single row — chevron + `4 tool calls, 2 messages` in `tabular-nums` — that
expands into the call list. Dense summarization of an agent session.

Row anatomy (one per tool call):

- **Icon + kind**: 16px icon cell (sparkle for thinking, file for write, check for verify,
  image for read); on hover the icon swaps to a rotated chevron (`group-hover/row:opacity`
  trick) signaling the row is expandable.
- **Kind label**: `text-[12.5px] font-medium text-ink` ("Thinking", "Write", "Rebuild and
  verify", "Read image").
- **Detail chip**: `rounded-chip bg-hover-2 px-1.5 text-[11.5px] shadow-hairline` (dark:
  `bg-field text-ink-2`) holding the payload summary — "Planning the churn schedule…",
  "204 lines ChurnSchedule.tsx", "npm run freeze", "flavor-chart.png".

Expanded content per kind:

- **Thinking** → nested paragraph in a left-bordered block (`border-l border-line pl-3.5`):
  the model's working note.
- **Write** → mono code preview line ("+ const windows = slots.filter((s) => s.temp <= -12)") 
  and per-file diff stats: `flavors.css +13  ChurnSchedule.tsx +74 −41  menu.ts +8 −2`.
- **Verify** → result line: "✓ built in 1.2s  ✓ 34 checks passed".
- **Read image** → media summary: "1280 × 720 · line chart, three summers. Mint chip trends
  up 12% through July."

Overflow: a "+2 more" button below the visible rows. Chips never scroll horizontally.

Design rule: every tool call is one row; the collapsed header is the progress summary;
+/- counts give the diff a sense of weight without opening it.

## 06 Task Rows (#task-rows)

"Live agent task status — running, failed, completed."

Two variants: **Capsules** (rounded 22px cards, `bg-surface shadow-card`, animated
`border-radius` on expand) and **List**.

Row anatomy (capsule):

- **Status icon**: check inside a `rounded-full bg-green` circle, white glyph, `pop-in
  300ms`; failed = `bg-red`.
- **Task name**: `text-[13px] font-medium text-ink truncate` ("Verified vendor records").
- **Count**: `text-[12.5px] text-ink-2 tabular-nums` ("12 suppliers").
- **Status pill**: `rounded-full bg-green-tint px-2 text-[11.5px] font-medium text-green`
  — "Completed" / "Failed"; running tasks get a progress readout instead ("Scoring stockout
  risk 68%").
- **Chevron** right-aligned; whole row is a button (`h-11 px-2.5 hover:bg-inset`).

Expanded detail: left connector line (`grid-cols-[24px_1fr]` with `w-px bg-line`) leading
to check rows ("Matched tax and contact IDs 12/12", "Flagged stale records 0") or draft
chips ("Cone supplier follow-up draft", "Pistachio reorder note draft").

Stagger: capsules animate in `fade-up 450ms cubic-bezier(0.23,1,0.32,1)` with per-item
delay — the list visibly fills itself in.

Design rule: task rows are a live log, not a history — running items sit inline with
completed ones and update in place; numbers are always tabular.

## 09 Recommendation Card (#recommendation-card)

"Agent suggestion with a confidence meter and actions."

Anatomy:

- **Card**: `rounded-card bg-surface shadow-card`, max-w ~380px.
- **Question title**: `text-[13px] font-semibold text-ink` ("Want me to place this restock
  order?").
- **Body**: plain text with inline `code` chips for machine values — `rounded-md
  bg-accent-tint px-1.5 py-0.5 font-mono text-[12px] text-accent-ink` (`cone_king`,
  `7_days`). Structured params render as chips inside the sentence.
- **Alternatives** (expandable, `border-t border-line bg-inset px-2 py-2`): header "Other
  options" `text-[11px] font-medium text-ink-3`; each row = **confidence meter** (three
  vertical bars: `w-1 rounded-full`, ~10px tall; `--orange` bars for the high-confidence
  option, `--line-strong` for unlit) + option name + right-aligned qualifier
  ("Needs review", "No signal").
- **Footer**: confidence label ("High confidence") + **Alternatives** + **Accept** buttons.
  Accept is the commit affordance; Alternatives exposes the same proposal set as a picker.

Design rule: one proposal per card; the meter communicates confidence without a percentage;
Accept is styled as the default action while Alternatives stays secondary.
