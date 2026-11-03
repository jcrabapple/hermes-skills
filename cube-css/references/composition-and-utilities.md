# CUBE CSS: Composition and Utilities

Source: https://cube.fyi/composition.html and https://cube.fyi/utility.html

## The Composition Layer

The highest-level CUBE layer: a macro view of layout, even when applied inside small components. Its job is **flexible, component-agnostic layout systems** that support as many content variants as possible.

### Composition should

- Provide high-level, flexible layouts
- Determine how elements interact with each other
- Create consistent flow and rhythm

### Composition should not

- Provide visual treatment (colour, font style)
- Provide decorative styles (shadows, patterns)
- Force a pixel-perfect layout instead of a flexible, progressive one

### Key idea: the skeleton

Composition is the skeleton of a view. Components (blocks) slot into it; replacing a card with a call-to-action doesn't break the layout because the composition owns the layout, not the component.

### Flow and rhythm pattern

```css
.flow > * + * {
  margin-top: var(--flow-space, 1em);
}
```

```html
<article class="card">
  <img class="card__image" alt="" />
  <div class="[ card__content ] [ flow ]">
    <!-- content auto-flows with consistent rhythm -->
  </div>
</article>
```

- Default rhythm is `1em` (whatever `--flow-space` falls back to).
- Contexts override the token without touching the utility:

```css
.card__content {
  --flow-space: 1.4rem;
}
```

This flow system is almost identical to the **Stack** layout from Every Layout.

## The Utility Layer

A utility is a class that **does one job and does it well**: usually one CSS property, or a concise group of related properties.

```css
.wrapper {
  margin-inline: auto;
  padding-inline: 1rem;
  max-width: 60rem;
}
```

### Token-based CSS

Design tokens are typically defined outside the CSS codebase (JSON, Figma). The recommended CUBE approach is to **generate utility classes from tokens**, keeping tokens a single source of truth.

```json
{
  "colors": {
    "primary": "#ff00ff",
    "secondary": "#ffbf81",
    "base": "#252525"
  }
}
```

Generates utilities like:

```css
.bg-primary { background: #ff00ff; }
.bg-secondary { background: #ffbf81; }
.color-primary { color: #ff00ff; }
.color-secondary { color: #ffbf81; }
```

Applied in HTML: `<article class="bg-primary color-base"></article>`.

### Utilities should

1. Apply a single CSS property, or a concise group of related properties
2. Extend design tokens to maintain a single source of truth
3. Move repeatability out of the CSS and into the HTML

### Utilities should not

1. Define a large group of unrelated properties. A class with `color` + `font-size` + `padding` is really a block.
2. Be a specificity hack. Setting everything with `!important` causes long-term problems.

## Tooling named in the docs for token generation

Gorko (Sass), Goron (JSON + Node), Theo, Style Dictionary, Figgo (Figma), Tailwind CSS (as a generator). See `references/examples-and-tools.md`.
