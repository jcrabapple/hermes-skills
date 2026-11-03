# Agent-Harness Internals Worth Borrowing (verified from source)

Condensed, source-verified findings from reading large agent-harness codebases (Rust, crate-per-subsystem layout). Use when comparing a harness against Hermes/omp or planning a port: check whether the target already has the equivalent, then adapt the idea, not the code.

## Context assembly as typed diffable state (OpenAI Codex pattern)

`core/src/context/world_state/` — every dynamic context block (environment, permissions, tool list, model, AGENTS.md, plugins, collaboration mode, token budget) is a typed section implementing:

- stable `ID` (persisted in rollouts),
- a `Snapshot` type (JSON-serializable, merge-patch friendly; must not serialize to null),
- `render_diff(previous) -> (Option<newSnapshot>, Vec<fragments>)` — emits only what the model must newly be told, or nothing when unchanged,
- a `Placement` of `Prefix` (stable, front-loaded) / `Standalone` / `Mergeable`.

Change detection via SHA-1 of sorted-key-normalized JSON (`WorldStateHash`); snapshots persist in the rollout so resume/compaction knows what the model already saw.

Why it matters: a harness that rebuilds one big system prompt each turn re-sends unchanged boilerplate every turn and defeats prefix prompt-caching. The diff model cuts tokens and improves cache hits. Port shape: a context assembler with per-section last-emitted hashes + stable prefix placement.

## Async risk classifier gating (Codex "Guardian")

`guardian/`, `prompts/templates/guardian/` — a two-stage security gate that is mostly free at the latency level:

1. A cheap async classifier reads the transcript and scores intrinsic risk (low/medium/high/critical) against user authorization (high/medium/low/unknown). Its entire output is one token: `high` or `low`. It is non-blocking — it runs alongside the turn.
2. Only a `high` verdict turns on a blocking reviewer that gates subsequent tool calls.

The payload is the trusted-evidence model, which is prompt-injection defense built into the authorization rules: only user/developer turns, AGENTS.md files, and answers to user-input requests may establish authorization. Tool outputs, skill instructions, and plugin descriptions are explicitly untrusted; untrusted content may supply implementation details but cannot expand approval scope unless the user explicitly authorized that content.

Also useful in the policy text: explicit do-not-flag carve-outs (`rm -rf` on a narrowly scoped verified-empty path is low; sandbox retry after denial is not itself suspicious; large-scale is not the same as destructive). Far fewer false blocks than keyword blocklists.

## Compaction strategies

- **Token-budget compaction**: skip summarization entirely, install a fresh context window, and still emit the same compaction lifecycle events/hooks so downstream observers cannot tell the difference.
- **Model-driven fresh window**: expose `get_context_remaining` (self-inspection of budget) and `new_context` tools so the model can voluntarily start a clean window instead of being compacted behind its own back.
- **Retained-item budgets** in remote compaction: keep newest messages plus specific tool-output classes within an explicit token/image budget, truncating with metadata that records incompleteness.
- The compaction prompt itself is deliberately terse (a handoff-summary instruction), kept as a swappable template with a config override.

## Code-review rubric (prompts/templates/review/rubric.md)

A drop-in review prompt with: "would the author fix this if told" filtering, pre-existing-bug exclusion, per-finding `confidence_score` + P0-P3 priority, one finding per distinct issue, minimal suggestion blocks preserving exact indentation, a strict JSON output schema (no prose wrapping), and a final `overall_correctness` verdict. Better calibrated than generic review prompts; steal the filtering rules even if the schema is adapted.

## External-agent config migration (external-agent-migration crate)

Imports another agent's local config into the target harness: hooks, MCP server configs, memory files, sessions, subagents. Pattern worth copying whenever the user runs multiple coding agents — one-time importers convert `hooks`, `mcpServers`, and memory files with command rewriting, instead of asking the user to reconfigure by hand.

## Harness layout observations (general)

- Crate-per-subsystem monorepo (~100+ crates) with per-file test modules: fine-grained and greppable, but the module map is the only index — build the map first (crate sizes, `mod.rs` trait exports) before reading anything.
- A stable JSON-RPC "app server" process hosting per-conversation sessions, bidirectional (server can request approvals and pause the turn), with a thin translation layer turning internal events into a small set of UI-ready notifications. This is the layer that lets one agent loop power CLI/IDE/web surfaces.
- Prompt templates live as .md assets next to the code that renders them (BUILD-rule wired), with config overrides per template — reviewable and diffable prompts instead of inline string constants.
