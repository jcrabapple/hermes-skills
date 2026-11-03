# Assessment Prompt Skeletons

Self-contained prompts for the two isolated critique sub-agents. Both must
include: absolute paths (both /var~... and ~... forms),
the live URL, the explicit "do not modify files" constraint, and the full
output contract. NEVER include unexpanded template markers (`<x>`, `{{y}}`) —
substitute real values or delegate_task rejects the whole batch.

## Assessment A (design review) — goal

```
You are Assessment A (design review) of an Impeccable critique on <PRODUCT>.
Think like a design director. Read the source files listed in context AND
visually inspect the live site (desktop + mobile ~390px) if browser tooling is
available to you. You must NOT run the impeccable detector CLI (that is
Assessment B's job, isolated from you) and must NOT modify files.

Evaluate and return a complete, self-contained report:
1. DESIGN SPECIFICITY VERDICT — unanchored judgment: is the visual language
   authored for THIS product or category-interchangeable? Cite concrete
   evidence (type choices, logo/icon marks, copy voice, layout decisions).
2. NIELSEN SCORES — all 10 heuristics, 0-4 each using the rubric in the
   critique reference (4 = genuinely excellent). For each: score + the single
   key issue, or 'n/a' only if the mode-applicability rule genuinely applies.
   State the total as a fraction of the applicable maximum.
3. COGNITIVE LOAD — run the 8-item checklist, name the failed items, flag any
   decision point with more than 4 visible options (count them).
4. EMOTIONAL JOURNEY — peak-end rule: peak moment, valleys, reassurance at
   high-stakes moments.
5. STRENGTHS — 2-3, specific about WHY they work.
6. PRIORITY ISSUES — 3-5, ordered by impact, each tagged P0-P3: What (exact
   element), Why it matters, Fix (concrete pattern/CSS change).
7. PERSONA RED FLAGS — 2-3 personas relevant to this interface, naming the
   exact elements/interactions that fail each.
8. MINOR OBSERVATIONS — quick list.
9. PROVOCATIVE QUESTIONS — 2-3.
Be direct and specific, no filler. If you could not use a browser, say so.
```

Context: source file list with absolute paths, live URL, product description
and intended surface mode, the playbook reference path (e.g. critique.md
sections Cognitive Load / Heuristics Scoring / Personas), note that
PRODUCT.md/DESIGN.md are missing and the persona to assume.

## Assessment B (detector + audit) — goal

```
You are Assessment B (detector + technical evidence) of an Impeccable critique
on <PRODUCT>. Run the impeccable detector CLI and a technical audit, all
deterministically, and return evidence with exact locations. Follow the
context instructions exactly.
```

Context: the detector commands (see SKILL.md Detector section — npx scans of
markup dir, JS, live URL desktop, live URL --viewport 390x844), the known
detector bugs to verify before reporting (overused-font #671,
flat-type-hierarchy #619), the five audit dimensions with the audit.md rubric
(a11y with script-computed WCAG contrast — never eyeballed; performance incl.
CLS/lazy-load/font strategy; responsive incl. 44px touch targets; theming
tokens vs hard-coded hex; implementation integrity = verify every detector
finding against source, separate false positives), the output contract
(detector results per scan with exit codes; browser-render findings; false
positives with source-line proof; dimension scores 0-4; P0-P3 issues with
file:line + WCAG ref + recommendation; systemic patterns; positive findings;
screenshot paths in /tmp for the parent), and "do NOT modify project files".

## Dispatch mechanics

- Issue both tasks in ONE delegate_task batch call (parallel, isolated).
- Leaf role; self-contained prompts; no fork_context.
- Assessment A must not see detector output; Assessment B must not see A's
  verdicts. Synthesize only after both return.
