---
name: openui
version: 0.1.0
author: Hermes
description: Build streaming generative UI apps for agent chat surfaces.
metadata:
  hermes:
    tags: [GenerativeUI, LLM, React, Streaming]
---

# OpenUI (thesysdev/openui)

Build, integrate, and debug Generative UI apps with OpenUI, a full-stack,
renderer-agnostic framework centered on **OpenUI Lang**, a compact
line-oriented language LLMs stream to compose UI from your component
library. It is not React-only: the language, parser, prompt generation, and
types live in `@openuidev/lang-core`; React, Vue, Svelte, Angular, and
no-build browser bundles sit on top. Docs claim up to 67% fewer tokens than
JSON formats. It does NOT cover general React/design-system questions with
no `@openuidev/*` involvement. All commands run via the `terminal` tool.

## When to Use

- "scaffold a generative UI / agent chat app" (openui CLI)
- "render model output as live charts/forms/tables/dashboards"
- "add OpenUI Lang rendering to an existing React/Vue/Svelte/Angular app"
- "wire AgentInterface / custom chat UI to a self-hosted LLM route"
- "integrate or migrate to OpenUI Cloud or the OpenUI Gateway"
- "my OpenUI Lang stream renders broken / unknown component errors"
- "generate a system prompt or JSON schema from my component library"

## Prerequisites

- Node/npm; packages from npm under `@openuidev/*`. Inspect the user's
  `package.json` + lockfile (via `read_file`/`search_files`) BEFORE giving
  API advice; installed `node_modules/@openuidev/*` and `.d.ts` files are
  the source of truth, because docs and GitHub `main` can be ahead of the
  installed version.
- Cloud key: `THESYS_API_KEY` (server-side only) from https://console.thesys.dev/keys.
- Self-hosted: any OpenAI-compatible key, kept in a server route.
- First-party sources when nothing is installed: repo
  https://github.com/thesysdev/openui, docs https://www.openui.com/llms.txt
  (full corpus: `/llms-full.txt`, may exceed a context window).
- Optional: the repo ships its own agent skill, `npx skills add thesysdev/skills --skill openui`.

## Reference Files (load on demand with skill_view, file_path=...)

- `references/lang-syntax.md` — load when writing or debugging OpenUI Lang
  programs: grammar, signatures, $state, Query/Mutation, @builtins, actions.
- `references/component-libraries.md` — load when defining custom components,
  generating system prompts or JSON schemas, or tuning LLM generation quality.
- `references/packages-and-usage.md` — load when wiring an app: package map,
  AgentInterface/fetchLLM/ChatLLM, Renderer props, CSS/theming, framework
  integration, debugging malformed output.
- `references/cloud-and-gateway.md` — load when the task touches OpenUI Cloud,
  the Gateway, frontend tokens, artifacts, hosted tools, or migration.

## Core Mental Models

1. **Components define what the model can generate.** Library → system prompt
   → LLM → OpenUI Lang stream → Renderer → live UI.
2. **OpenUI Lang is assignment-based and line-oriented**: `identifier =
   Expression`; `root = ...` first so the shell renders while streaming;
   positional args only, mapped by Zod key order; forward refs allowed.
3. **Streaming-first**: unresolved forward references mid-stream are
   expected, not errors. Judge validity only after the stream ends.
4. **Two deployment planes**: self-hosted (you own model route, storage,
   tools, library, runtime) vs OpenUI Cloud / Gateway (managed Responses-API
   backend, validation/correction, artifacts, frontend tokens).
5. **Safe by default**: the model composes only registered components; it
   never runs arbitrary code.

## Quick Reference

```bash
# scaffold (via terminal)
npx @openuidev/cli@latest create --name genui-chat-app --template openui-self-hosted --no-skill --no-interactive
cd genui-chat-app && echo "OPENAI_API_KEY=sk-your-key-here" > .env && npm run dev
# templates: --template openui-cloud (managed) | openui-self-hosted (app-owned)

# generate system prompt / JSON schema from a library export (via terminal)
npx @openuidev/cli@latest generate ./src/library.tsx --out ./src/generated/system-prompt.txt
npx @openuidev/cli@latest generate ./src/library.tsx --json-schema --out ./src/generated/component-spec.json
```

Key exports: `openuiLibrary`, `openuiChatLibrary`, `AgentInterface`,
`fetchLLM`, `restStorage`, `createTheme`, `defineComponent`,
`createLibrary`, `Renderer`, `createParser` (see reference files for exact
import paths).

## Procedure

1. Inspect the project (`read_file` package.json, lockfile, existing
   OpenUI imports) and pick the matching `@openuidev/*` package for the
   target runtime.
2. Scaffold (new app) or integrate (existing app) per the decision rules in
   `references/packages-and-usage.md`.
3. Choose a component library: built-in `openuiLibrary`/`openuiChatLibrary`
   first; custom `createLibrary` only for domain-specific needs.
4. Generate the system prompt from the library (`openui generate` or
   `library.prompt(options)`); send it to the model.
5. Stream the response into `Renderer` (or `AgentInterface` for a full chat
   shell) with the matching stream adapter + message format.
6. Feed parser/renderer errors back to the model as correctable feedback
   (unknown components, missing props, excess args, inline Query/Mutation).

## Pitfalls

- Everything is **version-sensitive**: verify flags, exports, and syntax
  against the installed package or `npm view @openuidev/react-ui version`
  before relying on them. Remote source can differ from installed package.
- Built-ins require `@` (`@Count(...)`); bare names are invalid.
- `Query`/`Mutation` must be top-level statements, never inline component args.
- No `root = ...` means nothing renders.
- Parser errors live in `result.meta.errors`, not `result.errors`.
- pnpm scaffold failures `ERR_PNPM_IGNORED_BUILDS` (sharp, unrs-resolver)
  are not broken scaffolds: run `pnpm approve-builds`, then reinstall.
- Self-hosted template smoke build needs `OPENAI_API_KEY=sk-test pnpm run
  build` even with no real model call (client is created at module scope).
- Vite large-chunk warnings from React UI/chat libraries are not failures.

## Verification

Validate canned OpenUI Lang against the library, via `terminal` node script:

```ts
import { createParser } from "@openuidev/react-lang";
import { openuiChatLibrary } from "@openuidev/react-ui";
const parser = createParser(openuiChatLibrary.toJSONSchema(), "Card");
const result = parser.parse(response);
const errors = result.meta?.errors ?? [];
if (errors.length > 0) throw new Error(JSON.stringify(errors, null, 2));
```

Root is `"Card"` for `openuiChatLibrary`, `"Stack"` for `openuiLibrary`, or
the configured custom root. Also run `openui generate` against a custom
library before using it in an app, and the host app's typecheck/build after
integration.
