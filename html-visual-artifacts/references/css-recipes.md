# CSS Recipes for Visual Artifacts

Reusable CSS patterns for infographic-style HTML artifacts.

## Halftone Dot Pattern (Comic / Pop-Art)

Uses two offset `radial-gradient` layers to create Ben-Day dots:

```css
.halftone {
  position: relative;
}
.halftone::after {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    radial-gradient(circle, transparent 70%, rgba(0,0,0,0.05) 71%, transparent 72%) 0 0 / 6px 6px,
    radial-gradient(circle, transparent 70%, rgba(0,0,0,0.05) 71%, transparent 72%) 3px 3px / 6px 6px;
}
```

Adjust: `/ 6px 6px` = dot spacing, `70%` = dot size, `rgba(0,0,0,0.05)` = dot opacity.

## Sunburst / Action Lines (Comic Background)

```css
.sunburst {
  position: absolute;
  inset: -20px;
  background: conic-gradient(
    from 0deg,
    transparent 0deg, rgba(0,0,0,0.05) 15deg, transparent 30deg,
    transparent 60deg, rgba(0,0,0,0.05) 75deg, transparent 90deg,
    transparent 120deg, rgba(0,0,0,0.05) 135deg, transparent 150deg,
    transparent 180deg, rgba(0,0,0,0.05) 195deg, transparent 210deg,
    transparent 240deg, rgba(0,0,0,0.05) 255deg, transparent 270deg,
    transparent 300deg, rgba(0,0,0,0.05) 315deg, transparent 330deg
  );
  pointer-events: none;
}
```

## Bold Outline + Drop Shadow (Comic Panel Effect)

```css
.comic-panel {
  border: 3.5px solid #1a1a1a;
  box-shadow: 8px 8px 0 #1a1a1a;
}
```

## Color Palette — Bold Graphic / Pop-Art

| Color | Hex | Use |
|-------|-----|-----|
| Yellow | `#FFD700` | Hero, callouts |
| Cyan | `#00D4FF` | Feature cards |
| Magenta | `#FF2D95` | Feature cards (dark text = white) |
| Red | `#FF3B3B` | Feature cards (dark text = white) |
| White | `#FFFAF0` | Card backgrounds |
| Black | `#1a1a1a` | Borders, text, footer |

## Comic Fonts (Google Fonts)

```html
<link href="https://fonts.googleapis.com/css2?family=Bangers&family=Fredoka+One&display=swap" rel="stylesheet">
```

- `Bangers` — all-caps comic headlines, good for h1/h2/h3
- `Fredoka One` — rounded, readable body text

## Sticky Note / Angled Callout

```css
.sticky-note {
  background: #FFD700;
  transform: rotate(-1deg);
  margin: 0 -3px;
  /* halftone overlay optional */
}
```

## Bento Grid — 3-Column Card Layout

```css
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
}
.card {
  padding: 16px 14px 18px;
  border-right: var(--outline) solid var(--black);
  border-bottom: var(--outline) solid var(--black);
}
.card:nth-child(3n) { border-right: none; }
.card-span-2 { grid-column: span 2; }
```

## Phone-Friendly Fixed Width

```css
.infographic {
  width: 420px;
  margin: 0 auto;
  /* optional border + shadow for standalone look */
}
```

## Verification Checklist

- [ ] All text renders in accessibility tree (`browser_navigate` snapshot)
- [ ] Visual inspection with `browser_vision` — colors, spacing, halftone
- [ ] No overflow or clipping at target width
- [ ] Fonts load (check Google Fonts URL returns 200)
