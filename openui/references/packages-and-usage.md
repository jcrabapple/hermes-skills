# Packages, App Wiring & Rendering

Sources: repo README + official agent skill (skills/openui/SKILL.md) + docs
api-reference pages. Everything here is version-sensitive: check the
project's installed packages first (`read_file` on package.json/lockfile,
`npm view @openuidev/react-ui version`).

## Package map

| Package | Use for |
| --- | --- |
| `@openuidev/lang-core` | Framework-agnostic parser, streaming parser, prompt generation, runtime evaluation, Query/Mutation, stores, bindings, JSON schema/types |
| `@openuidev/react-lang` | React `defineComponent`, `createLibrary`, `Renderer`, parser/prompt re-exports |
| `@openuidev/vue-lang` | Vue 3 equivalents + composables |
| `@openuidev/svelte-lang` | Svelte 5 equivalents + context helpers |
| `@openuidev/angular-lang` | Angular libraries, streaming rendering, actions, state, validation (docs api-reference) |
| `@openuidev/react-ui` | Default React component libraries (`openuiLibrary`, `openuiChatLibrary`), `AgentInterface`, chat layouts, UI primitives, styles, theming; re-exports `@openuidev/react-headless` |
| `@openuidev/react-headless` | BYO React chat UI: state, hooks, storage/LLM adapter primitives, streaming adapters, message converters, artifact primitives — no visual components |
| `@openuidev/react-email` | React Email component library + prompt options for generated email |
| `@openuidev/browser-bundle` | CDN/iframe/no-build: exposes `window.__OpenUI` |
| `@openuidev/cli` | `create` scaffolding, `generate` prompts/schemas, key minting, deploy |
| `@openuidev/langchain` | LangChain/LangGraph streaming over AG-UI |
| `@openuidev/server` | Autofix helpers + conversation history persistence on the Gateway |
| `@openuidev/thesys` / `@openuidev/thesys-server` | OpenUI Cloud client/server helpers (see cloud reference) |
| `@openuidev/a2ui` | A2UI v1.0 protocol support |

Backend-only parsing or prompt/schema generation: use `lang-core` or the CLI, not a UI framework.

## Choosing a starting point

- New OpenUI/GenUI app → `@openuidev/cli` scaffold.
- Existing React/Next chat app + out-of-box library → `@openuidev/react-ui` with `AgentInterface`, `openuiLibrary`, or `openuiChatLibrary`.
- Existing chat app already owning message state → `Renderer` + `openuiChatLibrary` for assistant GenUI responses only.
- Vue/Svelte host → `vue-lang`/`svelte-lang`. Parsing/prompts/schemas/backend → `lang-core` or CLI.

## Scaffold

```bash
npx @openuidev/cli@latest create --name genui-chat-app --template openui-self-hosted --no-skill --no-interactive
cd genui-chat-app && echo "OPENAI_API_KEY=sk-your-key-here" > .env && npm run dev
```

- Templates: `--template openui-cloud` (managed) or `openui-self-hosted` (app-owned model/storage). Bare `create` prompts interactively.
- Unattended/CI: pass `--template`, `--no-interactive`, usually `--no-skill`; add `--no-install` to control the package manager yourself.
- `ERR_PNPM_IGNORED_BUILDS` on native deps (sharp, unrs-resolver): run `pnpm approve-builds` (or `--all`), then rerun install/build. Scaffold is not broken.
- Self-hosted smoke build: `OPENAI_API_KEY=sk-test pnpm run build` (the generated Next route creates the OpenAI client at module scope).
- For scoped agent tests, keep caches in workspace: `npm_config_cache=$PWD/.npm-cache npm install` or `pnpm install --store-dir .pnpm-store`.

## AgentInterface wiring (`@openuidev/react-ui`)

Full chat app shell: layout, sidebar, thread list, composer, routing, workspace rail. Two independent channels:

- `llm` (required):
  - Simple: `fetchLLM({ url, streamAdapter, messageFormat })` — posts `{ threadId, messages }` to the app's own route; provider key stays server-side; route must return a streaming `Response` the adapter can parse.
  - Custom transport: implement the `ChatLLM` type directly — note it uses `streamProtocol`, NOT `streamAdapter`.
- `storage` (optional): omit for in-memory; `restStorage({ baseUrl })` or Cloud storage for persisted threads/artifacts.
- Other props: `artifactRenderers`, `artifactCategories`, `componentLibrary`, `components`, theme/branding (`theme`, `logoUrl`, `agentName`), `starters` ({displayText, prompt}, `starterVariant`), routing, children/slots.

```tsx
import { AgentInterface, fetchLLM, restStorage, openAIReadableStreamAdapter, openAIMessageFormat } from "@openuidev/react-ui";
const llm = fetchLLM({ url: "/api/chat", streamAdapter: openAIReadableStreamAdapter(), messageFormat: openAIMessageFormat });
const storage = restStorage({ baseUrl: "/api/chat/storage" });
export function Chat() { return <AgentInterface llm={llm} storage={storage} />; }
```

Stream adapters: `openAIReadableStreamAdapter()`, `openAIAdapter()`, `openAIResponsesAdapter()`, `agUIAdapter()`, `langGraphAdapter()` — pair each with its matching message format (`openAIMessageFormat`, `openAIConversationMessageFormat`, ...).

Embedding behavior:
- It measures its own container, switches to mobile below 768px, and still renders shell chrome unless slots override it.
- Narrow assistant rail (~390px): prefer `Renderer` + `openuiChatLibrary`; or replace slots (`Sidebar`, `ThreadHeader`, `Composer`, `Workspace`) and scope CSS overrides to a host wrapper around `.openui-agent-*`.
- For narrow rails, prompt the model toward one-column Card/Stack layouts, short lists, narrow-safe tables; avoid row-wrapped metric cards, multi-column grids, wide tables, dense charts.

Embed-only pattern (existing chat app owns message state):

```tsx
import { Renderer } from "@openuidev/react-lang";
import { openuiChatLibrary } from "@openuidev/react-ui";
import "@openuidev/react-ui/components.css";
import "@openuidev/react-ui/styles/index.css";
<Renderer response={response} library={openuiChatLibrary} isStreaming={isStreaming} onError={(e) => console.error(e)} />
```

## Renderer

- Imports: React `@openuidev/react-lang`, Vue `@openuidev/vue-lang`, Svelte `@openuidev/svelte-lang`, browser bundle `window.__OpenUI.Renderer` (+ `window.__OpenUI.openuiChatLibrary`).
- Props: `response`, `library`, `isStreaming`, `onAction`, `onStateUpdate`, `initialState`, `onParseResult`; React also `toolProvider`, `queryLoader`, `onError` (for Query/Mutation workflows and automated correction loops).
- `toolProvider` takes a function map (`{ list_tickets: async (args) => ... }`) or an MCP client.
- There is no `nodePlaceholder` renderer prop in current source.

## Styling & theming

- CSS imports once: `@openuidev/react-ui/components.css` + `@openuidev/react-ui/styles/index.css`; use `@openuidev/react-ui/layered/styles/index.css` for cascade-layered overrides.
- Vite/strict TS: ensure a CSS module declaration (`declare module "*.css";`) before side-effect CSS imports.
- Theming: `ThemeProps` with `lightTheme`/`darkTheme` from `createTheme({...})` (oklch tokens like `background`, `interactiveAccentDefault`, `chatUserResponseBg/Text`, `radiusM`, `fontBody`). The old `theme` prop on `ThemeProvider` is a deprecated alias for `lightTheme`.
- `createTheme` tokens are installed-version-specific; unknown keys warn-and-ignore in dev. Verify against installed package source. `disableThemeProvider` only when the app already wraps in a compatible `ThemeProvider`.

## Framework integration notes

- Next.js App Router: render `Renderer`/`AgentInterface` from a client component (`"use client"`). With Cloud, isolate `@openuidev/thesys` imports in a client module; keep host auth on the server page/layout; if prerender evaluates browser-only deps, add `dynamic(..., { ssr: false })`.
- Inspect installed peer ranges and package-manager errors before adding peers to an existing app.

## First-party examples (repo `examples/`)

`openui-chat`, `openui-dashboard`, `openui-artifact-demo`; `vercel-ai-chat`, `langgraph-chat`, `mastra-chat`, `multi-agent-chat`, `supabase-chat`, `fastapi-backend`; `vue-chat`, `svelte-chat`, `openui-react-native`, `react-email`; `material-ui-chat`, `shadcn-chat`, `form-generator`, `hands-on-table-chat`; `harnesses/pi-agent-harness`, `harnesses/vercel-eve`. Use these before inventing an integration pattern.

## Debugging malformed LLM output

```ts
import { createParser } from "@openuidev/react-lang";
import { openuiChatLibrary } from "@openuidev/react-ui";
const parser = createParser(openuiChatLibrary.toJSONSchema(), "Card");
const result = parser.parse(response);
const errors = result.meta?.errors ?? [];   // NOT result.errors
```

- Root arg: `"Card"` for `openuiChatLibrary`, `"Stack"` for `openuiLibrary`, or the custom library's configured root.
- Error classes to feed back to the model: unknown components, missing required props, excess positional args, inline Query/Mutation, runtime errors, unresolved refs.
- Mid-stream unresolved forward refs are expected; judge only after the stream ends.
- Vite large-chunk warnings from React UI/chat libraries are not failures.
