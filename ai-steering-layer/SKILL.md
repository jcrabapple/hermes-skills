---
name: ai-steering-layer
version: 0.1.0
author: Hermes
description: "Steer AI agent output to brand and code guidelines."
metadata:
  hermes:
    tags: [Design, Agents, Tokens, Frontend]
---

# AI Steering Layer

Explains and applies the LukeW steering-layer model (lukew.com/ff/2155, Jun 2026), its team-scale motivation (lukew.com/ff/2153, May 2026), and its design-system application (lukew.com/ff/2164, Oct 2026): intentional context that snaps every agent-authored change to brand, design, and coding guidelines. It covers how to set that up on a real site; it does not cover general UI design taste (see the design-critique skills for that).

## When to Use

- "Our design system docs are stale / describe a product that no longer exists."
- "Agents keep inventing their own colors/spacing/buttons on our site."
- Designing how a team's context (guidelines, tokens, references) gets enforced across a project.
- "Everyone's agents produce different-looking output" / a team shipping divergent designs.
- "What does a real agent-facing design system page actually look like?"
- Deciding where steering context should live: codebase vs. a non-developer UI.
- Setting up `AGENTS.md` or agent instructions that point at design tokens.
- Deciding whether Figma or code should be the source of truth.
- Building a design system page that stays current automatically.

## Collaborative Steering (ff/2153)

The team-scale problem that motivates the whole model:

- AI is a solo sport today: each person (developer, designer, PM) guides their own agents toward *their* version of things. In an agentic world, perspectives drift apart faster.
- The failure, quoted from a design leader at the Design Futures Assembly: "when anybody can build what they want, you feel it in the product because you ship fifteen different ideas instead of one unified point of view."
- Root cause: agent outcomes are influenced by a scattered combination of surfaces — agent markdown files, skills markdown files, system prompts, agent prompts, memory, MCP servers — spread across people's computers, codebases, and servers.
- Definition: **collaborative steering = a mechanism for guiding agents that's collaboratively created, edited, and maintained by teams.**
- Why combine human expertise: designers bring interaction design principles, brand voice, visual design integrity; engineers bring performance optimization, maintainable code structures, infrastructure choices. Making these roles produce a coherent whole was always hard; AI can help.
- Implementation used in LukeW's projects: **Intent** defines project-level context that steers agentic workflows toward shared goals.
- Thesis: everyone piloting disconnected agents cannot be the end state; tools that make collaborative steering natural and lightweight change how teams (not just individuals) build.

## The Steering Layer (ff/2155)

- Models can produce unlimited output variety; teams want output aligned with brand, design, and coding guidelines, repeatedly. The answer is context: "Better context, better results."
- Definition: the steering layer is **how context gets enforced across a project, a team, and even a company**. Conceptually it sits *between the tools people use and the codebase*.
- It often lives in the codebase as text files and reference images, inheriting version control, review, and collaboration. But non-developers (designers, copywriters, PMs) shouldn't have to work in code; for them, a separate UI for editing the steering layer makes sense.
- Steering layers scale in sophistication, not just file count:
  - **LukeW Character Maker**: on-brand image assets via a tool + steering layer of guidelines, reference images, and prompt rewriting + code.
  - **Sol website**: design tokens + development instructions in `agents.md` + agent skills, all in the codebase. Anyone updating the site with AI agents (e.g. via Intent) is "snapped to" the guidelines.
  - **Ask LukeW**: instructions and examples plus multiple retrieval systems that dynamically find and apply the right context per question, managed with admin tools.
- A design system (ff/2164, below) is the front-end-specific instance of a steering layer.

## Core Model (design system instance)

- Traditional failure mode: teams build a system, the product evolves, the system drifts. Fixes were resources (dedicated teams, central review). Agents offer a structural fix instead.
- With agents, *anyone* ships front-end changes (marketing landing pages, PM pricing tweaks, engineering docs). Each agent happily re-implements its own tone, colors, spacing unless something steers it.
- Design system = part of the AI steering layer: context that keeps every site update aligned with brand, design, and dev guidelines.
- "Design teams spent years getting humans to read design system docs. Agents read it every single time." The reader finally always complies.

## Reference Implementation (Intent site)

Verbatim mechanics from the article:

- `AGENTS.md` tells agents to **reuse the theme classes and CSS variables** in the global stylesheet instead of duplicating color, typography, or grid values.
- The global stylesheet defines colors, fonts, type sizes, the responsive grid, and light/dark themes as **design tokens** (named values shared site-wide).
- A **design system page** shows everything as live examples agents can inspect.
- Example behavior: "add a new button" -> agent reuses the existing Button component and its styling; dark mode adapts automatically; no human looks anything up.
- Provenance: the system started from Figma specs auto-translated to code via a **Figma MCP connection**. After that, **code became the source of truth**. Agents even wrote changes back to Figma, but it proved unnecessary.
- Same pattern on the Sol and Aria sites: design tokens + agent instructions + a design system page built from the same code as the site (so it cannot go stale).

## Live Design System Page (Aria)

Concrete anatomy of arianetworks.com/design-system, the pattern in practice. It self-describes as a "component catalog for the Aria marketing site" where **each section renders all variants of a component**:

- **Icons**: one icon set (HighlightLpo, HighlightActiveElectrical, HighlightPassiveDac, HighlightDsp, ChevronDownSmall) rendered at three named sizes — sm, md, lg.
- **Buttons**: rendered per color (white, light, dark) with a Text variant each, plus a Pill style.
- **ListItems**: three variants — ListItem (default, with hover state), ListItemSimple in two column layouts (3-5 and 4-4, used for Founded/Team Size/Focus facts and Model Architecture/Training Data specs), ListItemLarge (hover state, press/link cards with outlet, teaser, date).
- **Cards**: HighlightCard (feature copy) plus content cards (multi-modal support, author-attributed blog teasers like "Building Trust in AI Systems", "New Partnership with Cloud Providers", "Open Source Contributions").
- Why it matters as a steering artifact: agents can inspect exact rendered variants and states (including hover) instead of guessing from prose docs; the page is generated from the same components the site ships.
- Use `browser_navigate` + accessibility tree or `web_extract` on the URL to read the current catalog; it evolves with the site, so re-fetch rather than trusting this snapshot.

## Procedure (apply to a site)

1. Audit the global stylesheet: express colors, fonts, type sizes, responsive grid, and theme variants as named design tokens (CSS variables + theme classes).
2. Add or update `AGENTS.md` (site root): one rule up front — reuse theme classes and CSS variables; never duplicate color, typography, or grid values. Point at the stylesheet path and the design system page URL.
3. Ensure the design system page is **built from the same code** as the site (live examples), so updating code updates the doc. No separately maintained docs.
4. If design originates in Figma, translate specs to code once via Figma MCP, then treat the code as the source of truth going forward.
5. Test with a real agent task: ask for a new button/section in a throwaway branch and verify the diff reuses tokens and components, no hardcoded hex or px values.

## Pitfalls

- Duplicated values are the enemy: any hardcoded hex/spacing in agent output means the steering layer failed at that point.
- A design system page maintained separately from code drifts; only "built from the same code" pages stay honest.
- Don't run a two-way Figma sync once code is the source of truth; the article found write-back unnecessary in practice.
- `AGENTS.md` should be short and directive; agents need a rule and a pointer, not prose.

## Verification

Ask an agent (or a subagent via `delegate_task`) to add a small component on a scratch branch, then run `search_files` on the diff for hardcoded values:

- `search_files` pattern `#[0-9a-fA-F]{3,8}` and `\b\d+px` over changed files — hits outside the token stylesheet mean the steering rules need tightening.

## Sources

All by Luke Wroblewski; re-fetch with `web_extract` if deeper detail is needed. Read in conceptual order: 2153 (why teams drift) -> 2155 (what a steering layer is) -> 2164 (the design-system instance).

- "Collaborative Steering", lukew.com/ff/2153/collaborative-steering (May 18, 2026).
- "The AI Steering Layer", lukew.com/ff/2155/the-ai-steering-layer (Jun 24, 2026).
- "Design Systems for AI Agents", lukew.com/ff/2164/design-systems-for-ai-agents (Oct 1, 2026).
- Live example: Aria component catalog, arianetworks.com/design-system.
