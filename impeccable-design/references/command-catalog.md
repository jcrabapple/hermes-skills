# Impeccable command catalog

Vendored from upstream `skill/scripts/command-metadata.json` (impeccable v4.1.2, 2026-08-29).

Use this to map a natural-language request to the right playbook. When the task needs the full playbook, fetch the upstream reference on demand:

```
curl -sL https://raw.githubusercontent.com/pbakaus/impeccable/main/skill/reference/<ref>.md -o /tmp/imp-<ref>.md
```

| Command | Argument | Reference | Description |
|---|---|---|---|
| `craft` | [feature description] | craft.md | Deprecated compatibility alias for an ordinary Impeccable new-work request. It adds no behavior; natural build and redesign requests use the same flow. |
| `init` |  | init.md | Sets up a project for impeccable. Runs a multi-round discovery interview when context is missing and writes PRODUCT.md (strategic: users, brand, principles); offers DESIGN.md (v... |
| `document` |  | document.md | Generate a DESIGN.md file that captures the current visual design system. Auto-extracts colors, typography, spacing, radii, and component patterns from the codebase, then asks t... |
| `extract` | [target] | extract.md | Pull reusable patterns, components, and design tokens into the design system. Identifies repeated patterns and consolidates them. Use when you have drift across the codebase and... |
| `live` |  | live.md | Interactive live variant mode. Select elements in the browser, pick a design action, and get AI-generated HTML+CSS variants hot-swapped via HMR. Requires a running dev server. U... |
| `adapt` | [target] [context (mobile, tablet, print...)] | adapt.md | Adapt designs to work across different screen sizes, devices, contexts, or platforms. Implements breakpoints, fluid layouts, and touch targets. Use when the user mentions respon... |
| `animate` | [target] | animate.md | Review a feature and enhance it with purposeful animations, micro-interactions, and motion effects that improve usability and delight. Use when the user mentions adding animatio... |
| `audit` | [area (feature, page, component...)] | audit.md | Run technical quality checks across accessibility, performance, theming, responsive design, and anti-patterns. Generates a scored report with P0-P3 severity ratings and actionab... |
| `bolder` | [target] | bolder.md | Amplify safe or boring designs to make them more visually interesting and stimulating. Increases impact while maintaining usability. Use when the user says the design looks blan... |
| `clarify` | [target] | clarify.md | Improve unclear UX copy, error messages, microcopy, labels, and instructions to make interfaces easier to understand. Use when the user mentions confusing text, unclear labels, ... |
| `colorize` | [target] | colorize.md | Add strategic color to features that are too monochromatic or lack visual interest, making interfaces more engaging and expressive. Use when the user mentions the design looking... |
| `critique` | [area (feature, page, component...)] | critique.md | Evaluate design from a UX perspective, assessing visual hierarchy, information architecture, emotional resonance, cognitive load, and overall quality with quantitative scoring, ... |
| `delight` | [target] | delight.md | Add moments of joy, personality, and unexpected touches that make interfaces memorable and enjoyable to use. Elevates functional to delightful. Use when the user asks to add pol... |
| `distill` | [target] | distill.md | Strip designs to their essence by removing unnecessary complexity. Great design is simple, powerful, and clean. Use when the user asks to simplify, declutter, reduce noise, remo... |
| `harden` | [target] | harden.md | Make interfaces production-ready: error handling, i18n, text overflow, edge case management, and resilience under real-world data. Use when the user asks to harden, make product... |
| `onboard` | [target] | onboard.md | Design onboarding flows, first-run experiences, and empty states that guide new users to value. Covers welcome screens, account setup, progressive disclosure, contextual tooltip... |
| `layout` | [target] | layout.md | Improve layout, spacing, and visual rhythm. Fixes monotonous grids, inconsistent spacing, and weak visual hierarchy. Use when the user mentions layout feeling off, spacing issue... |
| `optimize` | [target] | optimize.md | Diagnoses and fixes UI performance across loading speed, rendering, animations, images, and bundle size. Use when the user mentions slow, laggy, janky, performance, bundle size,... |
| `overdrive` | [target] | overdrive.md | Pushes interfaces past conventional limits with technically ambitious implementations — shaders, spring physics, scroll-driven reveals, 60fps animations. Use when the user wants... |
| `polish` | [target] | polish.md | Performs a final quality pass fixing alignment, spacing, consistency, and micro-detail issues before shipping. Use when the user mentions polish, finishing touches, pre-launch r... |
| `quieter` | [target] | quieter.md | Tones down visually aggressive or overstimulating designs, reducing intensity while preserving quality. Use when the user mentions too bold, too loud, overwhelming, aggressive, ... |
| `shape` | [feature to shape] | shape.md | Plan UX and UI before code. Runs a required multi-round discovery interview, uses visual probes when available, and produces a user-confirmed design brief for implementation. |
| `typeset` | [target] | typeset.md | Improves typography by fixing font choices, hierarchy, sizing, weight, and readability so text feels intentional. Use when the user mentions fonts, type, readability, text hiera... |
