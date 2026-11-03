---
name: modern-web-guidance
description: "Use when building or modifying web UI (HTML/CSS/JS)."
category: web
version: 1.0.0
metadata:
  hermes:
    tags: [web, css, html, javascript, frontend, ui, platform, baseline, browser-compat]
    related_skills: [frontend-engineering, impeccable-design, design-critique-workflow, web-app-design-remediation, web-accessibility, mobile-web-layout, chrome-extensions, popular-web-designs, ai-native-ui-patterns]
    source: https://github.com/GoogleChrome/modern-web-guidance
    license: Apache-2.0
---

# Modern Web Guidance

Google's (Chrome + Edge teams) expert-curated guidance for the modern web platform: 130+ use-case guides plus category orientation guides covering CSS, forms, HTML, JS, performance, security, accessibility, visual design, UI atoms/behaviors/components, built-in AI, and WebMCP. Content is eval-calibrated against real coding agents (+20 to +35pp uplift across Claude Code / Codex / Antigravity in their published benchmarks) and pruned where models already do fine.

Search is local and offline (bundled embedding model, no API keys); retrieve returns one guide at a time so context stays small.

## When to Use

- Before implementing any web feature: dialogs, popovers, drawers, tooltips, carousels, scroll effects, view transitions, scroll-driven animation, forms and autofill, validation states, dark mode, scrollbars, container queries, layout, image/font loading, Core Web Vitals (LCP/INP), passkeys, WebMCP.
- When about to reach for a JS library or legacy pattern for something the platform now does natively.
- When a design skill (`impeccable-design`, `design-critique-workflow`, `web-app-design-remediation`, `popular-web-designs`) calls for modern platform patterns.

## Usage

### 1. Search

```bash
DISABLE_TELEMETRY=1 npx -y modern-web-guidance@latest search "<action-oriented query>"
```

Returns compact JSON: `id`, `description`, `category`, `featuresUsed`, `tokenCount`, `similarity`. Take the top id with similarity >= ~0.45. Vague or low-similarity results: run `list` to browse all 143 entries.

Example: searching `shrink a sticky header on scroll` returns `shrinking-header-on-scroll` at similarity 0.68.

### 2. Retrieve

```bash
DISABLE_TELEMETRY=1 npx -y modern-web-guidance@latest retrieve "<id>"    # comma-separate multiple ids
DISABLE_TELEMETRY=1 npx -y modern-web-guidance@latest list               # browse all
```

Each guide follows a consistent shape: implementation steps, MANDATORY constraints, fallback strategies, and per-browser Baseline data (versions + dates). Long guides: redirect to a file (`... retrieve "swipe-to-remove" > /tmp/mwg-guide.md`) and read it.

### 3. Apply

- Follow MANDATORY items (e.g. `prefers-reduced-motion` handling, `overlay` in transitions for top-layer elements).
- Baseline Widely available features: use without fallback. Otherwise implement the guide's fallback (lightweight custom code, not heavy polyfills) unless the project has a stated browser-support policy.
- Guides are framework-agnostic; adapt to the project's stack.

## Environment Notes

- First run downloads a ~37MB self-contained npm package (zero runtime dependencies); after that search/retrieve are local and take ~2s.
- Node >= 20 required (v22 on this machine).
- Telemetry is on by default. The `DISABLE_TELEMETRY=1` prefix keeps search queries local; keep the prefix on every command.
- Companion pack: Google also ships a `chrome-extensions` pack (MV3 pitfalls, Web Store publishing) that is NOT in the CLI search index. See the `chrome-extensions` skill for how to fetch it.
- Source: github.com/GoogleChrome/modern-web-guidance (Apache-2.0). Docs: developer.chrome.com/docs/modern-web-guidance.

## Related Skills

- `frontend-engineering`: component/UI implementation methodology; pulls these guides for platform behavior.
- `impeccable-design`, `design-critique-workflow`, `web-app-design-remediation`: design build/critique/fix passes; retrieve guides for the specific patterns being changed.
- `popular-web-designs`, `ai-native-ui-patterns`: visual language and agent-UI primitives; guides supply the platform implementation.
- `web-accessibility`: conformance authority; guides supply native patterns with per-guide a11y constraints.
- `mobile-web-layout`, `mobile-viewport-fit`: mobile layout remediation.
- `chrome-extensions`: extension development (companion pack).
