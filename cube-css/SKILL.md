---
name: cube-css
description: Apply the CUBE CSS methodology to styling web UIs.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [CSS, Frontend, Methodology, Design-Tokens]
---

# CUBE CSS Methodology

Distilled working notes on the CUBE CSS methodology (Andy Bell / Set Studio, source: https://cube.fyi). CUBE is a thinking and organizational methodology for CSS, not a framework: there is nothing to install and no required tooling. The four layers (Composition, Utility, Block, Exception) extend CSS rather than reinvent it. This skill tells you how to apply the layers when writing or auditing CSS; the reference files carry the full per-topic detail.

## When to Use

- Writing or refactoring CSS for a project and choosing where each rule belongs
- The user asks about CUBE CSS, "BEM alternatives", or utility-vs-component tradeoffs
- Auditing CSS that fights the cascade, over-uses `!important`, or has bloated component files
- Generating utility classes from design tokens (JSON/Sass token pipelines)
- Deciding whether a variant should be an exception or a new block

## Core Mental Models

1. **CSS itself is the core.** BEM's core is blocks; CUBE's core is CSS. The cascade and inheritance are embraced, not avoided. Think of CUBE as a step back from BEM.
2. **Hint the browser, don't micro-manage.** Prefer flexible rules that let the browser resolve context over strict pixel-perfect rules.
3. **Progressive enhancement.** Build a minimum viable experience that works in old browsers, then extend with flexbox/grid using CSS's forgiving nature. No polyfills, no hacks, less CSS.
4. **Layer order.** Most styling happens high up; each layer below does less:
   `global CSS -> composition -> utilities -> blocks -> exceptions`
   By the time a rule reaches the block layer, most of the work is already done.
5. **Abstraction only when necessary.** Flat, predictable structure. Any tool (Sass, Less, PostCSS, CSS-in-JS) is fine as long as the output is CSS.

## Decision Rules

- One CSS property, or a small related group (e.g. `.wrapper`: max-width + padding + margin-inline) -> **utility**
- Component-agnostic layout skeleton, flow/rhythm between elements -> **composition**
- A concise contextual rule group plus a namespace (card, button) -> **block**. Cap blocks at roughly 80-100 lines.
- A state change or deviation (reversed, inactive) -> **exception**, expressed as a `data-*` attribute, never a class
- A "utility" carrying unrelated properties (color + font-size + padding) -> it wants to be a block
- An exception that makes the block unrecognizable -> it wants to be a new block
- No `!important` specificity hacks; utilities exist to be overridden by context, not to win

## How to Run

This is a design-time methodology, not a CLI. Apply it when editing stylesheets through `write_file` / `patch`, and audit existing CSS with `search_files` (patterns like `!important`, `__` BEM elements, oversized component files). For token-to-utility generation, run the chosen generator through the `terminal` tool.

## Procedure

1. Write global CSS first: element defaults, design tokens as custom properties, typography and flow rhythm. The page should look acceptable with global styles alone.
2. Add composition classes for layout: grid skeletons and flow rules that know nothing about the components they hold.
3. Generate or write utilities from design tokens (color, spacing, font-size) so tokens stay a single source of truth.
4. Add blocks only for what remains: a handful of contextual rules, using the block class as a namespace. Use a composition layer (e.g. `.flow`) inside blocks so any content variant fits.
5. Express state changes as data-attribute exceptions (`data-state="reversed"`), shareable between CSS and JS.
6. In HTML, group the class attribute in a consistent order: primary block, then other blocks, then utilities, then token utilities (see grouping reference).

## Quick Reference

```css
/* flow composition (sibling rhythm; contextually tune via --flow-space) */
.flow > * + * { margin-top: var(--flow-space, 1em); }

/* wrapper utility */
.wrapper { margin-inline: auto; padding-inline: 1rem; max-width: 60rem; }

/* generated token utilities */
.bg-primary { background: #ff00ff; }
.color-primary { color: #ff00ff; }

/* exception via data attribute */
.card[data-state='reversed'] { display: flex; flex-direction: column-reverse; }
```

```html
<article
  class="[ card ] [ section box ] [ bg-base color-primary ]"
  data-state="reversed"
></article>
```

Token tooling named by the docs: Gorko (Sass generator), Goron (JSON/Node), Theo, Style Dictionary, Figgo (Figma), Tailwind CSS (as a utility generator).

## Reference Files

Load on demand with `skill_view` (`file_path`):

- `references/principles-and-foundations.md` — load when setting project conventions, comparing to BEM, or justifying the progressive-enhancement stance
- `references/composition-and-utilities.md` — load when building layout systems, flow/rhythm, or token-driven utility generation
- `references/blocks-exceptions-grouping.md` — load when writing components, state handling, or HTML class conventions
- `references/examples-and-tools.md` — load when picking token tooling or wanting talks/tutorials on CUBE CSS

## Pitfalls

- Don't port BEM habits wholesale: `__element` syntax is optional in CUBE, and blocks should stay thin because upstream layers already did the work
- Don't turn exceptions into modifier classes; the data attribute is the convention (finite state machine thinking)
- Don't let composition classes carry visual treatment (color, shadows, fonts); that belongs to utilities and blocks
- Don't treat utilities as final: context (e.g. `--flow-space` set in a block) overrides them, which is the intended mechanism

## Verification

Search the stylesheet for methodology violations: `search_files` with pattern `!important|__` over the CSS should return nothing for a healthy CUBE codebase, and no single block file should exceed ~100 lines.
