---
name: css-grid-lanes
description: Build native masonry layouts with CSS Grid Lanes.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [CSS, Grid-Lanes, Masonry, Layout, Frontend]
---

# Native Masonry with CSS Grid Lanes

Build responsive masonry and brick layouts with native CSS Grid Lanes, based on https://piccalil.li/blog/native-masonry-layouts-with-css-grid-lanes/. This covers lane definition, automatic placement, spanning, fit tolerance, direction, and subgrid alignment; it does not provide a JavaScript masonry implementation. It uses native CSS with no package or credential dependencies.

## When to Use

- Build a Pinterest-style gallery with unequal-height items.
- Replace JavaScript masonry positioning with native CSS where supported.
- Create a responsive card layout without shared row heights.
- Let featured cards span multiple masonry columns.
- Balance compact lane packing against preserving source order.
- Create a horizontal brick layout with `grid-template-rows`.
- Align nested card content with a parent masonry grid using `subgrid`.

## Prerequisites

- No installs, environment variables, or credentials.
- A browser with Grid Lanes support for live testing. The source reports Safari 26.4 and later at publication; support elsewhere is evolving.
- Check current support at https://caniuse.com/css-grid-lanes before choosing the feature for production.
- A simpler fallback layout for unsupported browsers, matching the project's support policy.

## How to Run

Inspect the existing markup and styles with `read_file` and `search_files`, then apply the layout with `patch` or `write_file`. Test the result in a real browser through `browser_exec`; use `web_extract` on the Can I Use page when current support matters.

## Quick Reference

```css
display: grid-lanes;
grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr));
gap: 1rem;
grid-column: span 2;
fit-tolerance: 0;
fit-tolerance: 1em;
fit-tolerance: infinite;
grid-template-columns: subgrid;
```

- Current support: https://caniuse.com/css-grid-lanes
- Interactive reference: https://gridlanes.webkit.org/

## Procedure

1. Confirm that the container's HTML source order is meaningful on its own. Grid Lanes can produce a visual order that differs from document order, while screen readers generally follow the document.

2. Define responsive column tracks and let the browser handle vertical placement:

   ```css
   .masonry {
     display: grid-lanes;
     grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr));
     gap: 1rem;
   }
   ```

   Each column is at least `14rem` wide, with as many columns as fit. Lanes grow independently, so items do not share row heights.

3. Leave ordinary items auto-placed. The browser checks lane fill, chooses a suitable lane, usually the shortest, then updates lane positions before placing the next item. Do not calculate item heights or assign manual row spans for this layout.

4. Add explicit placement only when the design needs it. A featured item can span two columns:

   ```css
   .featured-item {
     grid-column: span 2;
   }
   ```

   The browser places explicitly positioned and spanning items first, then auto-places the remaining items around them.

5. Tune lane selection only when compact packing causes unwanted jumps in visual order:

   ```css
   .masonry {
     fit-tolerance: 1em;
   }
   ```

   `0` favors the shortest lane. A larger value treats similarly filled lanes as a tie so the browser can better preserve source order. `infinite` prioritizes source order over compact packing. The default `normal` resolves to `1em`.

6. Choose the packing direction through the track property. `grid-template-columns` packs items vertically into columns; `grid-template-rows` packs items horizontally into rows for a brick-like arrangement.

7. Use `subgrid` when nested items need to align with parent masonry tracks:

   ```css
   .masonry-container {
     display: grid-lanes;
     grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
   }

   .recipe-card {
     display: grid;
     grid-template-columns: subgrid;
   }
   ```

8. Test narrow and wide containers, spanning items, keyboard and reading order, and the unsupported-browser fallback before shipping.

## Pitfalls

- Grid Lanes is still an Editor's Draft in the source, so syntax and behavior can change.
- Do not assume the article's Safari-only support snapshot is current; recheck browser support.
- Visual placement can diverge from source order. Dense packing does not repair a confusing DOM reading order.
- The shortest-lane description is a simplification once explicit placement and spanning items affect available space.
- Larger `fit-tolerance` values favor source order and can leave more empty space; `infinite` maximizes that tradeoff.
- Legacy row-span hacks require known item heights, and JavaScript libraries add positioning work that native Grid Lanes avoids in supporting browsers.

## Verification

In a supported browser, check that unequal-height items pack into independent lanes without JavaScript positioning or shared row heights, and that the HTML reading order remains logical.
