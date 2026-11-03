# OpenUI Cloud & Gateway

Managed offerings from Thesys (the company behind OpenUI). Sources: repo
agent skill (skills/openui) + docs (gateway/*, agent/core-concepts/*).
Version-sensitive: verify Cloud env vars, `@openuidev/thesys*` exports, and
route helpers against the installed package/template.

## Cloud vs self-hosted decision

- **Cloud**: managed production backend for Agent Interface — persisted
  conversations, output validation/correction, artifacts, theming,
  resilience, observability. Use when the user wants managed infra.
- **Self-hosted**: user owns model route, storage, tools, component
  library, runtime behavior. Use when they want ownership.
- If "migrate" doesn't say whether Cloud replaces or supplements the
  self-hosted path, infer from the project; ask only when material and
  ambiguous. Never silently delete a working backend.
- Code migration and historical-data import are separate tasks; do not
  claim a data migration without a verified first-party import API.
- Runbooks in the repo: `skills/openui/references/cloud-integration.md`
  (add managed Cloud chat to an existing app) and
  `skills/openui/references/oss-to-cloud-migration.md` (replace/supplement
  self-hosted with Cloud). Read the relevant one fully before editing.

## OpenUI Cloud

Speaks the OpenAI **Responses** API: `POST https://api.thesys.dev/v1/embed/responses` with the stock `openai` SDK.

| Capability | How |
| --- | --- |
| Generative UI | Default response format, streamed in Responses-compatible events |
| Validation & correction | Invalid output detected and corrected in-stream; sanitized fallback |
| Managed model access | Providers behind one API (billed at cost), automatic fallbacks; models list endpoint |
| Artifacts (slides + reports) | `artifactTool({ artifacts: ["slides", "report"] })` server-side; editing auto-enabled; rendered in managed viewer |
| Web/image search | `{ type: "web_search" }` / `{ type: "image_search" }` — server-side |
| Remote MCP | `{ type: "mcp", server_label, server_url }` — server-side, declared per request |
| App-owned function tools | `type: "function"` tools + template's `runFunctionToolLoop` (`src/lib/tool-loop.ts`) — not a published package: copy the file, or port its two safety rules |
| Conversation persistence | `conversation` + `store: true`; browser reads/edits directly via `useOpenuiCloudStorage` + a short-lived `fct_` token minted by `/api/frontend-token` (alternative: proxy `/v1/conversations*` with the master key) |
| Multi-user/multi-app isolation | Mint token with `{ user_id, app_id }`; scope is first-class, not metadata |
| Metadata | `metadata` on conversations and Responses calls |
| Standard Responses params | `previous_response_id`, `stream: false`, `instructions`, `tool_choice`, `parallel_tool_calls`, `safety_identifier` work per OpenAI docs |

Setup invariants:
- Env: `THESYS_API_KEY` server-side only (`.env.local`); template also uses `OPENUI_MODEL` (provider/model) and `DEMO_USER_ID` (demo only). Keys from https://console.thesys.dev/keys.
- Keep Cloud calls behind server routes (`/api/chat`, `/api/frontend-token`); never expose the server key to the browser.
- Cloud template `/api/chat` uses `@openuidev/thesys-server` helpers: `artifactTool`, `createResponsesInstructions`.
- `AgentInterface` connects with `llm` (points at an app route proxying Cloud's Responses endpoint, `openAIResponsesAdapter()` + `openAIConversationMessageFormat`) and `storage` (`useOpenuiCloudStorage()` from `@openuidev/thesys` with the short-lived token). Cloud component sets/artifact renderers/categories also come from `@openuidev/thesys`.
- Two Cloud planes stay separate: `ChatLLM` → app `/api/chat` proxy; `useOpenuiCloudStorage()` → Cloud storage with the minted token.
- Send ONLY the latest message: `openAIConversationMessageFormat.toApi(messages.slice(-1))`; Cloud replays history from `conversation: threadId`.
- Security: derive the token's `user_id` from authenticated server state; authenticate and rate-limit both routes independently; treat `threadId` as untrusted and authorize via a verified host mapping or documented Cloud membership check — do not assume the SDK exports an ownership helper. Never deploy a demo identity unchanged.
- Next.js: isolate `@openuidev/thesys` imports in a client component; if the production build prerenders browser-only deps, add `dynamic(..., { ssr: false })`.
- Preserve abort propagation; close the SSE stream when the upstream stream ends.
- Do not invent a Cloud history-import API, custom-tool execution loop, or custom-library instruction API; keep the self-hosted path when a required capability is unsupported.

Test checklist: invalid bodies and provider-item injection, missing config, upstream failures, abort handling, stream closure, logged-out requests rejected on both routes, cross-user conversation isolation, streaming/reload persistence/user isolation with an authorized test key, one managed artifact.

## OpenUI Gateway

Managed model access behind an OpenAI-compatible API. Adoption = change base URL + model config (works with existing SDKs; also runs behind other gateways like Portkey).

- Keeps `chat/completions` and `responses` endpoints; BYOK via your own OpenAI/Anthropic/Google keys; automatic provider failover staying on the same model.
- Streams **repairs** of invalid OpenUI Lang before it reaches the renderer.
- Hosted tools in Responses requests (search, MCP): docs `gateway/api/responses/hosted-tools`.
- Persistent conversations: `gateway/api/conversations` (usable with the Responses API).
- Prompt caching: reuse stable prompt prefixes to cut cost/latency (`gateway/prompt-caching`); model identifiers list at `gateway/models`.
- Reliability Monitoring: track generation/rendering errors across traffic (`docs/reliability*`); enable via Gateway, Autofix, or the Observability SDK.
- **Autofix API** (`@openuidev/server`): fix invalid OpenUI Lang from any model with one API call (`docs/autofix`).

Gateway vs Cloud: Gateway adds reliability/routing/fallbacks to your existing model calls; Cloud is the full managed backend. They work independently; you can call any LLM directly without either.
