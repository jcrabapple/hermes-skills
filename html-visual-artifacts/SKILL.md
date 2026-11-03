---
name: html-visual-artifacts
description: "Create self-contained HTML/CSS visual artifacts (infographics, diagrams, banners, cards) with pixel-perfect text. Use when image generation produces garbled text, or when text legibility is the primary requirement."
---

# HTML Visual Artifacts

Create self-contained single-file HTML artifacts for visual content where text legibility is critical. This is the fallback when image generation models (flux, Stable Diffusion) produce visually correct layouts but garbled/unreadable text — which they will, reliably, for anything beyond 2-3 short words.

## When to Use

- An image gen tool produced the right visual style but all text is nonsense
- The artifact has more than a few short labels (headlines, bullet points, sentences)
- Text accuracy matters more than photorealistic illustration
- You need something shareable immediately — a single `.html` file opens in any browser

## When NOT to Use

- Icon-only graphics with zero or minimal text (image gen is fine)
- Photo-realistic scenes where text isn't the point
- The user explicitly wants a raster image (PNG/JPG)

## Workflow

### 1. Borrow the design language from the failed image gen prompt

The image gen prompt already described the layout, style, color palette, typography, and visual hierarchy. Reuse that spec verbatim for the HTML/CSS translation. Don't re-analyze from scratch.

### 2. Build as a single self-contained HTML file

One file. No external CSS, no build step, no framework. Inline `<style>` block, Google Fonts `<link>` if needed, emoji for icons unless custom SVG is essential.

### 3. Size for the target platform

| Use Case | Width | Notes |
|----------|-------|-------|
| Phone sharing (Telegram, Instagram Story) | 420px | Portrait, scrollable OK |
| Desktop / presentation | 800-1200px | Landscape |
| Blog embed | Flexible / max-width | Responsive `max-width` + `margin: auto` |

### 4. Style faithfully to the chosen visual language

If the prompt said "bold-graphic comic halftone pop-art" — use CSS halftone patterns (`radial-gradient` dot grids), bold black outlines (`border: 3.5px solid`), comic-book fonts (Bangers, Fredoka One), vibrant primaries, speech-bubble elements. Don't simplify to a generic card layout.

### 5. Verify with browser tool

Serve via `python3 -m http.server` and navigate with the browser tool. Check the following:
- All text renders (accessibility tree confirmation)
- Visual layout matches intent (browser_vision)
- Colors and spacing look right
- Embedded JavaScript syntax is valid (run `python3 $HERMES_SKILL_DIR/scripts/js_syntax_check.py <path/to/artifact.html>`)

### 6. Deliver

The `.html` file IS the artifact. It opens in any browser. For sharing:
- **pico.sh pages**: rsync with `index.html` at project root → `https://hermez-<project>.pgs.sh`
- **here.now**: single-file publish → instant URL (24h anonymous, permanent with API key)
- **Direct file**: the user can open/screenshot/share the file

## Pitfalls

- **Don't over-engineer.** This is a visual artifact, not a web app. No JavaScript needed unless animation is specifically requested.
- **Image gen text IS always garbled.** Don't retry hoping for better text — it's a model limitation, not a prompt issue. Offer the HTML path after the first failure, not after three retries.
- **Google Fonts need internet.** If the user needs fully offline viewing, use web-safe fallback fonts.
- **Browser screenshot is raster.** If the user needs a PNG/JPG specifically, screenshot the browser rendering. But the HTML file itself is the higher-quality deliverable.
- **Don't hide the image gen result.** Show it anyway — it validates the visual concept and the user might like the aesthetic even with garbled text. Then offer the HTML fallback.
