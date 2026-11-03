---
name: impeccable-design
description: >-
  Use when designing, building, redesigning, critiquing, auditing, or polishing
  frontend UI. Upstream-synced Hermes adaptation of Impeccable (pbakaus/impeccable):
  design vocabulary, anti-pattern detector, and bounded-pass workflows for
  production-grade web interfaces without eating the context window.
version: 2.0.0
author: Hermes Agent (adapted from Impeccable by Paul Bakaus)
license: Apache-2.0
metadata:
  hermes:
    tags: [design, frontend, ui, ux, web-dev, css, typography, color]
    related_skills: [design-md, popular-web-designs]
    resources:
      homepage: https://impeccable.style/
      source: https://github.com/pbakaus/impeccable
      upstream_skill_version: 4.1.2
      vendored_at: 2026-08-29
---

# Impeccable Design (Hermes Edition)

Adaptation of the Impeccable design language for Hermes Agent. Keeps the
vocabulary and workflow upstream while staying load-light: the core laws live
here, five upstream playbooks are vendored under `references/`, and the rest
are fetched on demand. Do not let a design session drift into open-ended
self-QA: verify in bounded passes (inspect once with a batched round, fix
everything it shows in one batch, confirm once, stop).

## When to Use This Skill

Load when the task involves:

- Building or redesigning websites, landing pages, dashboards, product UI,
  app shells, components, forms, settings, onboarding, or empty states
- CSS, HTML, Tailwind, component libraries, or design tokens
- Design critique, polish, audit, or refinement of existing frontend code

**Not for:** Backend-only or non-UI tasks.

## Surface Modes

Name the mode first; it decides what the visitor's success looks like:

- **Persuade** — the visitor decides and acts; design IS the product
  (landing pages, marketing, pricing). Ship real imagery when the brief
  needs it.
- **Operate** — the visitor completes a task (app UI, dashboards, editors,
  settings, tools). Scanability, consistency, and the real usage scene
  outrank expression. Brand lives in precise details.
- **Read** — the visitor understands something (docs, articles, guides).
  Structure for comprehension, then make reading worth staying in.
- **Experience** — the visitor is inside the work itself (portfolios,
  galleries, showcases). Let the artifact lead from the first viewport.

Choose the mode from the requested *surface*, not the product: a tool's
landing page is still Persuade; a docs index is Read.

## Trigger Phrases (Natural Language → Command)

| Impeccable Command | Natural Language Trigger |
|---|---|
| `init` | "Set up design context for this project" / "Create PRODUCT.md and DESIGN.md" |
| `shape` | "Plan the UX/UI before we build" / "Shape the design brief first" |
| `document` | "Generate DESIGN.md" / "Document the design system from the code" |
| `extract` | "Extract reusable components" / "Pull tokens into the design system" |
| `critique` | "Critique this design" / "UX review of this page" |
| `audit` | "Audit this UI" / "Accessibility and quality check" |
| `polish` | "Polish this page" / "Final design pass" |
| `bolder` | "Make this more impactful" / "Push the design bolder" |
| `quieter` | "Tone this down" / "Less shouting, more subtlety" |
| `distill` | "Strip this down to essentials" / "Simplify ruthlessly" |
| `harden` | "Production-harden this UI" / "Handle edge cases, errors, i18n" |
| `onboard` | "Design first-run and empty states" / "Improve activation flow" |
| `animate` | "Add purposeful motion" / "Improve transitions" |
| `colorize` | "Add strategic color" / "Better color usage" |
| `typeset` | "Fix the typography" / "Improve font hierarchy" |
| `layout` | "Fix the layout and spacing" / "Improve visual rhythm" |
| `delight` | "Add moments of joy" / "Make this memorable" |
| `overdrive` | "Go beyond conventional" / "Technically extraordinary effects" |
| `clarify` | "Improve the UX copy" / "Better button labels and errors" |
| `adapt` | "Make this responsive" / "Adapt for mobile and desktop" |
| `optimize` | "Optimize UI performance" / "Reduce bundle size, improve LCP" |
| `live` | "Iterate visually in the browser" / "Live component tuning" |
| `doctor` | "Diagnose a sick design system" / "Why does this look broken" |
| `operate` | "Improve a dashboard/tool UI" / "Workflow and scanability pass" |
| `visualize` | "Visualize design decisions" / "Show tokens and hierarchy" |

`craft` is a deprecated upstream alias for an ordinary new-work request.
`teach` no longer exists; use `init`.

## Dispatch Workflow

1. **Context first.** Check for `PRODUCT.md` (strategy: audience, voice,
   references, anti-references) and `DESIGN.md` (visual system: colors, type,
   components) in the project root. If missing, run the discovery interview
   below and write them. Generic design produces generic output.
2. **Pick the playbook.** For an explicit command, load its reference. For a
   new surface or replacement visual world, load `references/new-work.md`.
3. **Craft floor before editing.** Load `references/craft-floor.md` every
   time, immediately before touching UI code. It carries the quality floor
   and the absolute bans no detector catches.

**Vendored locally** (load directly, they are current as of upstream
v4.1.2 / 2026-08-29):

| Reference | Use for |
|---|---|
| `references/critique.md` | Full UX critique protocol: Nielsen scoring, detector evidence, storage |
| `references/audit.md` | Technical quality checks (a11y, perf, responsive) |
| `references/craft-floor.md` | Quality floor + absolute bans before any UI edit |
| `references/polish.md` | Final pass and shipping readiness |
| `references/new-work.md` | New surface or replacement visual world |
| `references/command-catalog.md` | All 23 commands with descriptions and upstream refs |

**Fetch on demand** for commands not vendored above (layout, typeset,
animate, harden, onboard, etc.):

```bash
curl -sL https://raw.githubusercontent.com/pbakaus/impeccable/main/skill/reference/<name>.md -o /tmp/imp-<name>.md
```

## Setup: Design Context (Non-Negotiable)

`init` runs a discovery interview when context is missing, writes
PRODUCT.md, offers DESIGN.md when code exists, and recommends next steps.
In Hermes, run the interview below.

### Discovery Interview (for PRODUCT.md)

1. **Surface:** brand (design IS the product) or product (design SERVES the
   task)?
2. **Who is this for?** Be specific. "Solo founders evaluating a tool on
   their phone between meetings," not "users."
3. **Brand voice in three words.** Real words. "Warm and mechanical and
   opinionated" beats "modern and clean."
4. **Visual references?** Named brands/products, not adjectives. "Klim Type
   Foundry specimen pages," not "technical and clean."
5. **Anti-references?** What to explicitly avoid resembling.

### DESIGN.md

If the project has existing tokens (CSS custom properties, Tailwind config,
themed CSS-in-JS), extract them. Otherwise run in seed mode: color strategy,
type direction, motion energy. For the Google Stitch DESIGN.md spec format,
load the `design-md` skill.

## Core Design Laws

### Color

- Use OKLCH. Reduce chroma as lightness approaches 0 or 100.
- Never use `#000` or `#fff`. Tint every neutral toward the brand hue
  (chroma 0.005–0.01 is enough).
- Pick a strategy before picking colors:
  1. **Restrained:** tinted neutrals + one accent ≤10% (product default)
  2. **Committed:** one saturated color carries 30–60% of surface (brand default)
  3. **Full palette:** 3–4 named roles, each deliberate (campaigns, data viz)
  4. **Drenched:** surface IS the color (hero sections, campaigns)
- Don't collapse every design to Restrained by reflex.
- On colored surfaces, tint secondary text from that hue or the foreground;
  never gray.

### Theme (Light vs. Dark)

Never default. Not dark "because tools look cool dark." Write **one sentence
of physical scene**: who uses this, where, under what ambient light, in what
mood. Add detail until the answer is forced.

> Bad: "Observability dashboard"
> Good: "SRE glancing at incident severity on a 27-inch monitor at 2am in a
> dim room"

### Typography

- Body measure 65–75ch; display max 6rem; tracking floor -0.04em.
- Hierarchy through scale + weight contrast with obvious steps between
  sizes. Avoid flat scales. Balance headings; run real copy at every
  breakpoint and fix what overflows.
- Cap body line length at 65–75ch.

### Layout & Depth

- Vary spacing for rhythm: tight groups, generous separation, more space
  above a heading than below it. Read the computed values.
- Shadows carry an offset and a soft blur. A zero-offset colored halo is
  decoration, not depth.
- Cards are the lazy answer. Use only when truly the best affordance;
  nested cards are always wrong. Don't wrap everything in a container.

### Motion

- Don't animate CSS layout properties (width, height, top, left).
- Exponential ease-out from an already-visible default. No bounce, no
  elastic easing.
- One authored moment, not scattered effects or one identical entrance on
  every section. Blur, backdrop-filter, clip-path, mask, and shadow belong
  to the palette when they stay smooth.

### States & Browser Surfaces

- Ship every state: hover, disabled, loading, error, empty. Real content,
  working controls, responsive composition, keyboard focus.
- Theme the surfaces you did not draw: text selection, caret, scrollbars,
  focus rings, underline offset, tabular numerals. Browser defaults belong
  to no design system. This is the cheapest "built, not assembled" signal
  and the one models skip most reliably.

## Absolute Bans

Match-and-refuse when the brief has not earned them. If about to write any
of these, rewrite with different structure:

- **Eyebrow/kicker labels above headings** — a ban, not a default; no brief
  earns it back. Let the heading speak. Repeated tiny uppercase tracked
  kickers (`text-xs uppercase tracking-widest`) are the same disease.
- **Side-stripe borders** — colored `border-left`/`border-right` above 1px
  on cards, list items, callouts, alerts.
- **Gradient text** — emphasis comes from weight or size.
- **Purple gradients** as hero backgrounds; dark glows/box-shadows on dark
  backgrounds; hard offset shadows (`4px 4px 0`) outside an actual
  neobrutalist world.
- **Glass and blur as decoration** rather than as a specific effect.
- **System display faces** (Impact, Arial Black, platform sans) as the
  display voice; self-host a face whose character matches the brief.
- **Unicode glyphs or emoji as an icon system** — icons are drawn, from a
  library or authored SVG, one stroke and weight.
- **Inter/Roboto-for-everything** — intentional pairing beats the default.
- **Cards as page structure** — same-size icon+heading+text card grids;
  nested cards. Hero-metric templates (big number, small label, accent).
- **Decorative chrome** — sparklines, progress rings, soft rounded
  rectangles standing in for content; monospace as "technical" costume;
  sketch-style SVG scenes; stripe/grid backgrounds with nothing under them;
  numbered section markers (01/02/03) unless the sequence is information.
- **Gray text on colored backgrounds** without sufficient contrast.
- **Content flush to viewport edges** without padding.
- **Skipped heading levels** (h1 → h3).
- **Small touch targets** (< 44×44 CSS px).
- **Placeholder copy** ("Lorem ipsum") surviving to production.

## Anti-Pattern Detection (Deterministic, No LLM)

```bash
npx -y impeccable@latest detect src/            # scan a directory
npx -y impeccable@latest detect index.html      # static HTML + linked CSS
npx -y impeccable@latest detect https://site/   # full browser render (Puppeteer)
npx -y impeccable@latest detect --json .        # CI-friendly JSON
npx -y impeccable@latest detect --scope type,layout src/   # filter domains
npx -y impeccable@latest detect --viewport 390x844 https://site/  # mobile pass
npx -y impeccable@latest detect --no-config --no-advisory src/   # raw scan
```

61 deterministic rules across AI-slop tells and quality fundamentals.
Respects `.impeccable/config.json` ignores and inline
`impeccable-disable[-line|-next-line]` comments. Advisory findings (e.g.
em-dash overuse) are listed but never fail the exit code; `--no-advisory`
hides them. Project ignores: `npx impeccable ignores list/add-file/add-value`.

**Known detector bugs (2026-08-29)** — do not chase these without checking
the finding against the source:

- `overused-font` flags the whole font stack in static scans: "Primary
  font: roboto" on a canonical system stack is a false positive
  (upstream #671).
- `flat-type-hierarchy` uses min→max ratio (threshold 2.0) while its
  message says 1.25 between steps (upstream #619).

## Workflow by Task Type

### Building Something New

1. **Shape:** run discovery if PRODUCT.md is missing; write the DESIGN.md
   brief. Choose the surface mode. Load `references/new-work.md` for a
   replacement visual world.
2. **Build:** load `references/craft-floor.md`, then produce working code
   with design intelligence applied.
3. **Verify:** bounded passes — screenshot/scan once (desktop + mobile
   together), fix everything in one batch, confirm once, stop. Run
   `npx impeccable detect` as the defect scan.

### Improving Something Existing

1. **Critique:** UX review — hierarchy, clarity, emotional resonance,
   persona fit. Follow `references/critique.md`: Assessment A (Nielsen
   heuristics 0–4 with `n/a` for non-applicable, design-specificity
   verdict, cognitive load, emotional journey) isolated from Assessment B
   (detector + browser evidence), then merge.
2. **Audit:** technical check — a11y, performance, responsive, anti-pattern
   detection (`references/audit.md`).
3. **Fix:** targeted fixes, not rewrites. Small diffs from "done" to "done
   well." Refinement preserves identity; redesign replaces it — never split
   the difference into polish on a discarded look.

### Hardening for Production

- **Edge cases:** empty, loading, error, overflow, long content
- **i18n:** text expansion, RTL, date/number formats
- **Accessibility:** focus states, ARIA labels, color contrast, reduced
  motion
- **Performance:** LCP, CLS, bundle size, image optimization

## Integration with Other Skills

- **`design-md`**: formal DESIGN.md token specs, linting, export to
  Tailwind/DTCG
- **`popular-web-designs`**: 54 real design system references (Stripe,
  Linear, Vercel) as HTML/CSS
- **`modern-web-guidance`**: current platform implementation patterns and
  per-browser Baseline data (native dialogs/popovers, scroll effects, view
  transitions, scrollbars, forms). Search it when moving from the visual
  language to implementation, and follow its MANDATORY constraints
  (`prefers-reduced-motion`, top-layer transitions) rather than what models
  remember.

## Pitfalls

- **Designing without context** is the #1 source of generic output. Always
  write or read PRODUCT.md first.
- **Don't trust AI color contrast** — use the CLI or a contrast checker.
- **Bans are match-and-refuse, not aesthetic dogma.** The brief's own words
  can earn any of them; reaching for one when the axis is free means you
  were not deciding. If a banned pattern is genuinely right, justify it in
  the design rationale.
- **`live`** (visual browser iteration) requires the full Impeccable
  toolchain including a dev server. It is not included in this skill;
  install the upstream CLI (`npx impeccable install`) if live iteration is
  needed, or fetch `live.md` on demand.
- **Open-ended self-QA burns tokens** — bounded passes only.
- **Detector verdicts are evidence, not gospel** — see the known bugs above;
  verify any suspicious finding against the actual CSS before acting.
