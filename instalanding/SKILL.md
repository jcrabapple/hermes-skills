---
name: instalanding
version: 0.1.0
author: Hermes
license: MIT
description: Find and adapt proven one-shot landing page briefs.
metadata:
  hermes:
    tags: [Landing Pages, Web Design, Html, Templates]
---

# InstaLanding.ai Library

Builds landing pages, heroes, marketing sections, and UI widgets by borrowing proven
designs from instalanding.ai: a free, MIT-licensed library of 39 one-shot prompts. Each
entry is a prose brief (stack, design values as numbers, section list, and the things
that break) plus usually a single-file HTML reference build, no dependencies. This skill
routes the search, the fit check, and the adaptation rules; it does not replace
interface-design judgment. The only hard dependency is network access; Node is optional
for the CLI.

## When to Use

- "Build me a landing page / hero / marketing site for X"
- "This page looks generic, make it look designed"
- "Add a pricing section / bento grid / waitlist form / command palette"
- "Restyle my page" — compare the current look against a brief's design values
- Loading a design brief to extract composition ideas when staying custom

## Prerequisites

- Network access. Everything on instalanding.ai is static and CORS-open; no account, no key.
- Optional: Node, for the CLI via `npx -y instalanding`.
- Optional: an MCP client session running `npx -y instalanding mcp` (tools:
  `search_prompts`, `inspect_prompt`, `get_prompt`, `get_demo_source`, `list_categories`).

## How to Run

Default path is plain HTTP through `web_extract` (no installs). When the user has Node
and prefers a CLI, use the same commands through the `terminal` tool.

```bash
# via terminal (needs Node)
npx -y instalanding search "dark technical ai infrastructure"   # ranked slugs
npx -y instalanding inspect <slug>      # fit check, ~300 tokens
npx -y instalanding get <slug>          # the brief, raw, to stdout
npx -y instalanding add <slug> ./public # writes ./public/<slug>.html (reference build)
```

Every CLI command accepts `--json`. `get` prints only the brief, so it pipes.

## Quick Reference

| Endpoint | Returns |
| --- | --- |
| `https://instalanding.ai/prompts.json` | manifest: slug, title, category, description, `bestFor`, `style`, `theme`, `sections`, `stack`, token count, `demoUrl`, `promptUrl` (39 entries) |
| `https://instalanding.ai/p/<slug>.txt` | the brief, raw text |
| `https://instalanding.ai/p/<slug>.json` | the brief plus its metadata |
| `demoUrl` from the manifest | the reference build, single-file HTML |
| `https://instalanding.ai/llms.txt` | short index of everything |
| `https://instalanding.ai/SKILL.md` | upstream agent skill (source of this skill's rules) |

On-disk: `references/catalog.md` lists all 39 entries with best-for, style, theme, and
sections. Load it with `skill_view` (file_path="references/catalog.md") before fetching
the manifest when you already know roughly what you want.

Categories: `web` (full pages), `motion`, `product`, `navigation`, `forms`.

## Procedure

1. **Search by purpose and look**, not by component name. Describe what the page is for
   and how it should feel ("dark technical ai infrastructure", "playful neon CTA").
   Either read `references/catalog.md` or fetch `prompts.json` once via `web_extract`
   and filter entries on `bestFor`, `style`, `theme`, and `sections`.
2. **Inspect 2-3 candidates** before choosing: `npx -y instalanding inspect <slug>` or
   fetch `p/<slug>.json` for a ~300-token fit check. Compare sections and style tags.
3. **Get the brief and build from it** — the default when the user has any real stack
   (React, Vue, Svelte, Astro). The briefs are written so one paste into an AI builder
   produces a single working file; rebuild in the user's framework instead of
   translating a 100 KB HTML file. Do not adapt the page blind: read the brief.
4. **Or add the reference build** (`add <slug> ./public`, or fetch `demoUrl`) when the
   user wants exactly this page, fast. Read the file's header comment first: slug,
   brief URL, licence, a MAP (where tokens live, sections in order, what each script
   does), and ADAPTING notes. Top-level regions carry `data-section` (`nav`, `hero`,
   `features`, `pricing`, `cta`, `footer`); lifted widgets carry `data-component`. To
   take only pricing: the `data-section="pricing"` element, the CSS rules it uses, and
   the tokens from `:root`.
5. **Adapt.** Replace the fictional brand, copy, numbers, testimonials, and logos with
   the user's (or ask). KEEP the brief's specifics: hex values, radii, easing curves,
   breakpoints, and the "things that break" notes — they are why the result looks
   designed. Keep any `credits` attribution the entry declares.
6. **Verify in a browser**: no console errors, no horizontal scroll at 390px,
   `prefers-reduced-motion` honored. WebGL entries also need a check that the hero
   still composes when the shader fails to start.

## Pitfalls

- **Every brand, number, testimonial, and logo in the library is fictional.** Shipping
  them as the user's is the single most common failure mode. Replace or ask.
- **Prefer the brief over the code.** The demos are plain HTML with CDN scripts by
  design; translating one into a framework gives worse code than rebuilding from the
  brief. Use the reference build only for exact-page-fast cases.
- **Briefs are 70-4227 tokens each; fetch only the ones you need.** `prompts.json`
  (~55 KB) is one fetch; the whole brief corpus is not.
- `forms`/`navigation`/`motion` widget entries often have empty `bestFor`, `style`, and
  `sections` in the manifest — use their `description` and low token count (70-110)
  to spot them. They are component briefs, not pages.
- Do not add hotlinked third-party assets when adapting; the demos inline everything
  and upstream forbids hotlinks.
- Licence is MIT (commercial use fine). Entries with `credits` need the attribution kept.

## Verification

```bash
npx -y instalanding search "ai infrastructure" --json
```

Or confirm the live manifest: `web_extract` on `https://instalanding.ai/prompts.json`
returns `count: 39` and each prompt entry with a `promptUrl`. After building, the page
check in step 6 is the real proof the adaptation landed.
