---
name: design-critique-workflow
description: Use when critiquing, auditing, or polishing a web app UI.
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [design, critique, audit, review, ux, ui, web-dev, delegation]
    related_skills: [impeccable-design, web-app-design-remediation, dispatching-parallel-agents, modern-web-guidance]
---

# Design Critique & Audit Workflow (Hermes Execution Layer)

Execution runbook for running a structured design critique + technical audit on
a web project from a Hermes session. Complements the `impeccable-design` skill
(design vocabulary, laws, bans) and `web-app-design-remediation` (fix patterns):
those own the WHAT, this owns the HOW of running the critique/audit pass. Load
when the user asks to critique, audit, polish, or "run the impeccable workflow"
on a site.

Implementation fixes that call for modern platform patterns (native dialogs,
scroll effects, view transitions, form states): pull the relevant guide via
the `modern-web-guidance` skill before writing fix code. For layout complaints
(gaps, cards too wide, unbalanced columns) the distilled fix patterns — grid
setup, centered short cards, row-spanning leftovers, verification — are in
`references/layout-remediation-patterns.md`.

**Upstream playbook placeholders:** the vendored Impeccable playbooks
(`critique.md`, `audit.md`) carry unresolved `{{scripts_path}}/...` and
`<codex>` markers. They do NOT resolve on Hermes. Substitute as below.

## Workflow

1. **Pre-flight survey** (makes sub-agent prompts self-contained):
   - Resolve the target to a concrete path (prefer source over dev URL).
   - Read templates/views, CSS, JS (get line counts first via `wc -l`), list
     routes (`grep -n "@app\|def " app.py`), confirm the live URL responds
     (`curl -s -o /dev/null -w '%{http_code} %{time_total}s' <url>`).
   - Check `.impeccable/critique/ignore.md` if present; drop matching findings.
   - If PRODUCT.md/DESIGN.md are missing, say so and infer persona from the
     product — do not block the critique.
2. **Dual-agent dispatch** (mandatory when delegate_task is exposed): two
   isolated parallel leaf sub-agents that never see each other's output.
   - Assessment A (design review): reads source + browser-inspects live site
     (desktop + ~390px). No detector, no file edits.
   - Assessment B (detector + audit): runs the detector, verifies every finding
     against source, computes real WCAG contrast via script, scores the five
     audit dimensions 0-4, saves screenshots for the parent.
   - Full prompt skeletons: `references/assessment-prompts.md`.
3. **Synthesize**: merge A and B into one report — design-specificity verdict,
   Nielsen 0-4 table (total over applicable max), cognitive-load checklist,
   emotional journey, strengths, P0-P3 priority issues, persona red flags,
   detector findings with false positives called out.
4. **Persist** (no vendored storage script): hand-write
   `.impeccable/critique/<slug>.md` with YAML frontmatter (target,
   total_score, max_score, na_heuristics, p0_count, p1_count, date) + body.
5. **Close**: full report in chat FIRST, trend line, then 2-4 targeted
   questions with concrete options (question is the LAST thing — prose after a
   structured question is withheld until the user answers). Fewer than 3
   priority issues → print `Questions skipped: <reason>` instead. Then
   Recommended Actions mapped to commands, ending with polish.

## Detector (no vendored detect.mjs — use npx)

```bash
npx -y impeccable@latest detect templates/ --json            # markup dir
npx -y impeccable@latest detect static/js/app.js --json       # JS (may refuse non-markup — note it)
npx -y impeccable@latest detect https://live.example/ --json  # Puppeteer full render
npx -y impeccable@latest detect https://live.example/ --viewport 390x844 --json  # mobile pass
```

## Pitfalls

- **delegate_task rejects unexpanded template markers.** Any literal
  `<something>` or `{{placeholder}}` in goal/context fails validation
  ("contains an unexpanded template marker") and the whole batch dispatch
  errors before any subagent spawns. Substitute real values first — e.g.
  write "out of the applicable maximum (40 when all ten scored)" instead of
  `<applicable max>`. Most likely to bite when adapting playbook text that
  contains angle-bracket placeholders.
- **Inline single-context runs are degraded runs.** If no sub-agent tool is
  exposed, run A then B sequentially and lead the report with
  `⚠️ DEGRADED: single-context (<reason>)`. A silent inline critique is a
  failed critique.
- **Overlay injection is unavailable** in the Hermes edition (no live-server.mjs
  / detect.js). Do not claim a user-visible overlay; report the fallback signal
  in Run Notes.
- **Known detector false positives to verify before reporting:**
  `overused-font` flags canonical system font stacks (upstream #671);
  `flat-type-hierarchy` uses a min→max ratio threshold of 2.0 while its message
  says 1.25 (upstream #619).
- **Visual-inspection findings are hypotheses — confirm layout claims against
  the DOM before patching.** A full-page screenshot several thousand pixels tall
  is downscaled before the vision model sees it, producing confident wrong
  readings ('void inside the card', 'header row missing', 'not vertically
  centered'). At the target width measure `getComputedStyle(el).alignItems`,
  a card's `offsetHeight` vs its content's `scrollHeight`, and
  `gridTemplateColumns`; prefer a viewport-height screenshot (e.g. 1440x900)
  scrolled to the row in question over one squished full-page capture, and
  re-check the finding after the fix instead of trusting a stale capture. When
  closing an audit, report which findings the DOM disproved — omitting that
  sends the user chasing problems that do not exist.
- **"It opened" is not "it opened in the right place."** A control that
  visibly opens can still render off-screen: top-layer elements (`popover`,
  dialogs) position against the viewport, not the DOM parent, so
  `position: relative` on a wrapper does nothing. Before declaring a
  dropdown/dialog verified, capture `getBoundingClientRect()` of BOTH the
  trigger and the popup and assert the popup sits adjacent to the trigger
  and inside the viewport — at desktop AND ~390px. The same completeness
  rule applies to dual paths: a JS-enhanced control plus its no-JS fallback
  both render unless explicitly gated, so curl the SSR HTML and count
  occurrences of duplicated controls before trusting a single screenshot.
- **skill_view may throw a serialization error** on design skills; fall back to
  read_file on `~.hermes/skills/creative/impeccable-design/`
  (critique.md is ~841 lines / 45KB — paginate).
- **File paths may resolve under both `/var~...` and
  `~...`** (symlinked home) — pass both forms to sub-agents.

## Notes on skill ownership (observed 2026-08-29)

`impeccable-design`, `web-app-design-remediation`, and
`dispatching-parallel-agents` are all user-owned (created_by=None) in this
profile — background curator writes to them are refused. Run
`hermes curator adopt <name>` to opt them in, then this execution runbook can
be consolidated back into `impeccable-design` and this skill retired.
