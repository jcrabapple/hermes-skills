# CUBE CSS Principles and Foundations

Source: https://cube.fyi/principles.html and https://cube.fyi/css.html (plus the homepage FAQ).

## Overarching Principle: Simplicity

- Let the right tools do their job without intervention.
- The browser is **hinted**, not micro-managed: flexible rules over strict rules, so the browser makes good judgements in its own context.

## Progressive Enhancement

- Build a **minimum viable experience** first; old browsers are covered by default.
- Extend with modern capabilities (flexbox, grid) without fear, because CSS's forgiving nature means unsupported features degrade rather than break.
- No polyfills or hacks, which also means producing much less CSS.

## Abstraction Only When Necessary

- Assign most style rules at a high level (global CSS), then composition, then utilities, then finally blocks and exceptions.
- The structure is deliberately flat and inclusive: predictable and easy for newcomers.

## Any Technology Will Do

- Sass, Less, PostCSS, CSS-in-JS are all fine. CUBE is a thinking and organizational methodology, not a tooling methodology. The only requirement: the output is CSS.

## Why CSS Is the Core (vs BEM)

- Other methodologies work around CSS or avoid it; CUBE embraces it.
- CSS is complex because much of the knowledge is in how it behaves (the cascade), not just syntax, which trips up people used to languages that throw errors (JavaScript).
- **BEM's core is blocks. CUBE's core is CSS.** By the time you reach blocks in CUBE they are comparatively insignificant because the cascade and inheritance already did most of the work.
- A good shorthand: CUBE takes most of its inspiration from BEM, as a step back from BEM's principles.
- CUBE is progressive enhancement, vs fighting the grain of CSS or pixel-pushing a project.

## The Litmus Test for Global-First Styling

If only your global styles reach the browser, the page should still look great. If it doesn't, too much responsibility sits too far down the layer stack.
