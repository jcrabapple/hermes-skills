---
name: pixelmark-client-design
description: Build distinct demo websites for PixelMark prospects.
version: 1.0.0
author: Hermes Agent
tags: [pixelmark, web-design, demo, client, prospect, diversity]
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [pixelmark, web-design, demo, client, prospect]
    related_skills: [popular-web-designs, sketch, impeccable-design, here-now]
---

# PixelMark Client Design

Create visually distinct demo websites for PixelMark Web prospects. Each demo
site must look like it was designed for that specific client, not stamped from
a template. This is the skill that prevents the "they all look the same" problem.

## When to Use

When building a demo website for a prospective PixelMark Web client. Typically:
- Jason identifies a prospect (trades business in Winchester/Frederick County)
- Research is done on the company (owner, services, history, reviews, license)
- A demo site is built to show the prospect what their website could look like
- Site is published on here.now for the prospect to view during a sales call

## The Core Problem

When building demo sites rapidly, there's a strong tendency to default to the
same layout architecture, color palette, and typography for every client. This
makes demos look like templates rather than custom designs. Prospects notice
when their demo looks the same as the designer's own site or other demos.

## Design Diversity System

### Step 1: Pick a Design Stance

Before writing any HTML, determine the client's **design stance** based on
their identity, not PixelMark's. The stance drives every subsequent decision.

**Stance categories:**

| Identity | Design Stance | Section Architecture | Example |
|----------|--------------|---------------------|---------|
| Family business, legacy, established | Editorial-warm, story-first | Hero -> Story (2-col) -> Services (alternating rows) -> Testimonial -> Contact | Henry Electric (38 years, family) |
| Commercial portfolio, project-heavy | Dark industrial, portfolio-first | Hero -> Credentials bar -> Project bands -> Services (compact) -> About -> Contact | Scott Fisher Electric (commercial projects) |
| Emergency services, fast response | Action-first, phone-dominant | Hero (phone CTA dominant) -> Services checklist -> Trust -> Contact | Plumber/HVAC emergency focus |
| Premium, high-end contractor | Minimal, white-space-heavy | Full-bleed hero -> Project gallery -> Single-column story -> Contact | Roofer/architectural focus |
| Creative, personality-driven | Bold, color-drenched | Asymmetric hero -> Service blocks -> Team -> Contact | Designer/boutique trades |

**Rule:** No two consecutive demos can share the same stance. Track what was
used last and pick a different axis.

### Step 2: Select a Design System from popular-web-designs

Load the `popular-web-designs` skill and pick a template that matches the stance.
Do NOT default to the same template every time. The template provides:
- Color palette with exact values
- Typography hierarchy with sizes, weights, letter-spacing
- Component styling (buttons, cards vs bands, borders, shadows)
- Layout principles (spacing, grid, container width)

**Stance to template mapping:**

| Stance | Template Match | Key Differentiator |
|-------|---------------|-------------------|
| Editorial-warm | Notion | Warm neutrals, whisper borders, serif headings OK |
| Dark industrial | BMW | Zero border-radius, weight extremes (300/900), dark sections |
| Dark cinematic | SpaceX | Full-viewport photography, uppercase tracking, ghost buttons |
| Clean precision | Vercel | Black/white, Geist font, sharp typography |
| Premium minimal | Apple | White space, SF Pro, cinematic imagery |
| Warm friendly | Airbnb | Coral accent, DM Sans, rounded cards |
| Editorial docs | Stripe | Purple gradients, weight-300 elegance |
| Bold technical | Uber | Bold black/white, tight type, urban energy |

Load the template: `skill_view(name="popular-web-designs", file_path="templates/<site>.md")`

### Step 3: Choose Typography Pairing

Typography is the #1 visual differentiator. Different font pairings immediately
make sites look unrelated. Never use the same pairing twice in a row.

**Pairings:**

| Pairing | Feel | Google Fonts |
|--------|------|-------------|
| Playfair Display + Inter | Established, trustworthy, editorial | `Playfair+Display:wght@400;700;900` + `Inter:wght@300;400;500;600;700` |
| Barlow Condensed + Inter | Industrial, technical, engineered | `Barlow+Condensed:wght@300;400;600;700;900` + `Inter:wght@300;400;500;600` |
| DM Sans (single) + system mono | Warm, friendly, modern | `DM+Sans:ital,opsz,wght@0,9..40,100..1000` |
| Space Grotesk + Inter | Geometric, slightly editorial | `Space+Grotesk:wght@300;400;500;600;700` + `Inter` |
| Archivo Black + DM Sans | Bold, modern, high-impact | `Archivo+Black` + `DM+Sans:wght@400;500;600` |
| Georgia (system serif) + system sans | Classic, no-load, fast | No font load needed |

**Rule:** If the last demo used serif headings, the next uses sans. If the last
used a single font family, the next uses a pairing.

### Step 4: Vary Section Architecture

The structural order and component shapes matter more than color. A site with
the same 5 sections in the same order will feel identical even with different
colors.

**Architecture options (pick a different one each time):**

1. **Story-first:** Hero -> Story (2-col w/ sidebar) -> Services (alternating rows) -> Testimonial -> Contact
2. **Portfolio-first:** Hero -> Credentials bar -> Project bands -> Services (compact list) -> About -> Contact
3. **Action-first:** Hero (phone dominant) -> Trust indicators -> Services (checklist) -> Reviews -> Contact
4. **Gallery-first:** Full-bleed hero -> Project gallery grid -> Single-column story -> Services -> Contact
5. **Credentials-first:** Hero -> License/trust strip -> Story -> Services (tabs or accordion) -> Reviews -> Contact

**Component variations to mix:**
- Stats: inline text vs stat cards vs credential bars vs no stats
- Services: card grid vs alternating rows vs compact list vs tabs vs accordion
- Testimonials: single quote block vs 3-card reviews vs no testimonials
- Contact: full form vs phone-dominant vs split layout

### Step 5: Build the Site

Write a single self-contained HTML file with inline CSS. No build step.

**Required elements for every demo:**
- Demo site disclaimer banner at top: "DEMO SITE - This is a live preview built
  by PixelMark Web to show what your new website could look like. Not yet the
  official [Company Name] website."
- Sticky nav with phone number
- Formspree form (endpoint: https://formspree.io/f/mlgqzdgd)
- Mobile responsive (breakpoints at 375px, 768px, 1200px)
- JSON-LD LocalBusiness schema
- OG meta tags
- Inline SVG favicon
- `prefers-reduced-motion` respected
- Smooth scroll

**File location:** `~projects/pixelmark-web/demos/<client-slug>/index.html`

### Step 6: Verify Visually

Before publishing, verify with browser tools:
1. Navigate to the local file (serve via `python3 -m http.server` if file:// fails)
2. `browser_vision` - confirm the design stance is visually apparent
3. Scroll through all sections to check for layout bugs
4. Check at desktop width (1920px) and mobile width (375px)

### Step 7: Publish on here.now

```bash
cd ~projects/pixelmark-web/demos/<client-slug>
bash ~/.hermes/skills/here-now/scripts/publish.sh . --client hermes
```

Verify the URL returns 200 after publishing.

### Step 8: Present to User

Share:
- Live URL
- Design stance chosen and why
- Design system template used
- Typography pairing
- How it differs from previous demos
- Key company research highlights for the sales call

## Diversity Tracking

Track what design choices were used in previous demos to avoid repetition:

**Henry Electric (v2, July 2026):**
- Stance: Editorial-warm, story-first
- Template: Notion-inspired
- Typography: Playfair Display + Inter
- Architecture: Story-first (hero -> 2-col story -> alternating service rows -> testimonial -> contact)
- Colors: Warm bronze/copper (#8b6f47), warm off-white (#faf8f5)
- Published: https://zingy-eagle-qazv.here.now/

**Scott Fisher Electric (v2, July 2026):**
- Stance: Dark industrial, portfolio-first
- Template: BMW-inspired
- Typography: Barlow Condensed + Inter
- Architecture: Portfolio-first (hero -> credentials bar -> 8 project bands -> compact services -> about -> contact)
- Colors: Near-black (#0a0a0a), BMW blue accent (#1c69d4), alternating dark bands
- Published: https://karma-saddle-94a4.here.now/

**Previous versions (v1, deprecated):**
- Both used Airbnb coral (#ff385c), DM Sans, same 5-section card-grid architecture
- Replaced with v2 in July 2026

**Next demo must use:**
- Different stance (not editorial-warm or dark industrial)
- Different template (not Notion or BMW)
- Different typography (not Playfair Display or Barlow Condensed)
- Different architecture (not story-first or portfolio-first)

## Pitfalls

- **Defaulting to the PixelMark template.** PixelMark uses Airbnb-style coral,
  DM Sans, rounded cards. Demo sites should NOT look like PixelMark's own site.
  They should look like the client's site.
- **Same section order every time.** Even with different colors, the same 5
  sections in the same order feel templated. Vary the architecture.
- **Card grid as default.** Card grids are the lazy answer. Use alternating
  rows, full-width bands, compact lists, or other layouts instead.
- **Stats as cards.** Weave stats into narrative text rather than isolating
  them in separate cards with big numbers.
- **Ignoring the popular-web-designs skill.** It has 54 real design systems
  with exact CSS values. Use it instead of guessing at palettes.
- **Not verifying visually.** Always browser_vision before publishing. Layout
  bugs (overflow, broken grids, missing fonts) are common in single-file HTML.
- **vision tool false positives on wide viewports.** The browser_vision tool
  sometimes reports text "clipping" on 1920px viewports when the DOM
  measurements show no actual overflow. Verify with `getBoundingClientRect()`
  in browser_console before attempting fixes.
- **Skipping the demo disclaimer.** Every demo must clearly state it's a demo
  built by PixelMark. Prospects need to know this isn't their live site yet.

## Project facts
Pricing, paths, published demos, deploy command and design preferences: `references/pixelmark-project.md`. Read it before any PixelMark work.
