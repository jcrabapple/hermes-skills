---
name: hermes-kanban-workflow
description: "Hermes Kanban workflow playbook for both roles — orchestrator (decomposition, routing, anti-temptation rules) and worker (handoff shapes, retry diagnostics, edge cases). The basic lifecycle is auto-injected into every kanban process via KANBAN_GUIDANCE; this skill is the deeper playbook for both sides of the multi-agent board."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [kanban, multi-agent, orchestration, worker, handoff, decomposition, dispatch]
    related_skills: [hermes-agent, coding-agent-cli]
---

# Hermes Kanban Workflow

Single umbrella for the two roles on the Hermes Kanban board. The basic 6-step lifecycle (orient → work → heartbeat → block/complete) is auto-injected into every kanban process via the `KANBAN_GUIDANCE` system-prompt block — you do not need this skill for the basics. Load this skill when you need the deeper playbook for one of the two roles.

## Which role are you?

| If you are… | Load this reference |
|---|---|
| **Orchestrator** (decomposition, routing, "don't execute the work yourself" rules) | [references/orchestrator.md](references/orchestrator.md) |
| **Worker** (a kanban process dispatched to do a single card) | [references/worker.md](references/worker.md) |

The two roles cross-reference each other. If you're the orchestrator, you'll often also want the worker's handoff patterns so you know what to ask for in `kanban_complete`/`kanban_block` calls. If you're the worker, you'll often want the orchestrator's decomposition patterns so you can request the right parents.

## Profiles are user-configured — not a fixed roster

Hermes setups vary widely. Some users run a single profile that does everything; some run a small fleet (`docker-worker`, `cron-worker`); some run a curated specialist team they've named themselves. There is **no default specialist roster** — the orchestrator skill does not know what profiles exist on this machine.

Before fanning out, the orchestrator must ground the decomposition in the profiles that actually exist:

- `hermes profile list` — prints the table of profiles configured on this machine
- `kanban_list(assignee="<some-name>")` — sanity-check a single name (returns empty list, not error, for unknown assignees)
- **Just ask the user.** "What profiles do you have set up?" is a fine first turn when the goal needs more than one specialist

The dispatcher silently fails to spawn unknown assignee names — it doesn't autocorrect, doesn't suggest, doesn't fall back. A card assigned to `researcher` on a setup that only has `docker-worker` just sits in `ready` forever. This is the single most common orchestrator failure mode.

## When to use the board (vs. just doing the work)

Create Kanban tasks when any of these are true:

1. **Multiple specialists are needed** (research + analysis + writing is three profiles)
2. **The work should survive a crash or restart** (long-running, recurring, or important)
3. **The user might want to interject** (human-in-the-loop at any step)
4. **Multiple subtasks can run in parallel** (fan-out for speed)
5. **Review / iteration is expected** (a reviewer profile loops on drafter output)
6. **The audit trail matters** (board rows persist in SQLite forever)

If *none* of those apply — small one-shot reasoning task — use `delegate_task` instead or answer the user directly.

## Cross-role shared concepts

These are explained in detail in the role-specific references, but are shared between orchestrator and worker:

- **Workspace kinds** (`scratch`, `dir:<path>`, `worktree`) — how the worker should behave in `$HERMES_KANBAN_WORKSPACE`. See [references/worker.md](references/worker.md) §"Workspace handling".
- **Tenant isolation** — if `$HERMES_TENANT` is set, prefix memory entries with the tenant. See [references/worker.md](references/worker.md) §"Tenant isolation".
- **`kanban_complete` vs `kanban_block`** — most code-changing tasks should `block` with `reason: "review-required: ..."` and a structured `kanban_comment`, not `complete`. See [references/worker.md](references/worker.md) §"Good summary + metadata shapes".
- **`created_cards` claim on completion** — pass the IDs you captured from successful `kanban_create` returns. Never invent IDs. The kernel rejects phantom IDs. See [references/worker.md](references/worker.md) §"Claiming cards you actually created".
- **Goal-mode cards** — `goal_mode=True` wraps a worker in a Ralph-style goal loop for "keep going until X is true" tasks. See [references/orchestrator.md](references/orchestrator.md) §"Goal-mode cards (persistent workers)".
- **Stuck-worker recovery** — Reclaim / Reassign / Change profile model. See [references/orchestrator.md](references/orchestrator.md) §"Recovering stuck workers".

## Codex-as-implementation-lane (cross-role)

When you want to use Codex CLI as an isolated implementation lane (Hermes owns the kanban lifecycle, Codex produces a diff in a worktree that you review and reconcile):

- [references/codex-lane.md](references/codex-lane.md) — full Codex-as-lane pattern, including the PMB safety prompt
- [templates/pmb-codex-lane-prompt.md](templates/pmb-codex-lane-prompt.md) — copy-paste PMB safety prompt template

## Single-profile operation

Many setups have only one profile (e.g., `default`). This is fine — the dispatcher serializes tasks assigned to the same profile, so a single-profile board simply processes cards one at a time in priority order. When only one profile exists:

- **All cards go to `default`** — there is no specialist routing.
- **Dependencies matter more than routing** — use `parents=[...]` to enforce execution order, since the dispatcher can't parallelize across profiles.
- **Goal-mode is valuable** — since one profile handles everything, goal-mode ensures each card gets enough turns to reach acceptance criteria without blocking the queue. Size the budget to the task: 15-25 for medium tasks (5-15 files), 30-40 for large tasks (20-50 files). See [references/orchestrator.md](references/orchestrator.md) §"Goal-mode budget sizing" for the full table.
- **`--priority` controls execution order** — higher priority cards claim first when multiple are ready.
- **Batch creation via `execute_code`** — see the CLI fallback section for the pattern.

## Common patterns

**MoA-research → plan → Kanban graph:** A productive pattern for large projects. First dispatch N parallel `delegate_task` subagents to research different dimensions of the problem (codebase, bugs/security, API compat). Synthesize their outputs into a single plan document. Then decompose the plan into a Kanban task graph with dependency links, goal-mode, priorities, and idempotency keys. This separates the research/planning phase (parallel, stateless) from the execution phase (serialized, tracked, goal-gated). See [references/orchestrator.md](references/orchestrator.md) §"Large-project decomposition pattern" for the full workflow.

**Live testing after board completion:** When all kanban tasks are done and the code is committed, the user will want to test the app. For web apps, see [references/dev-server-lan-testing.md](references/dev-server-lan-testing.md) for the full guide. Key points: start Vite with `npx vite dev --host 0.0.0.0 --port 5173` (not `pnpm run dev -- --host` which may not pass the flag), verify with `ss -tlnp | grep <port>` that it's on `0.0.0.0` not `127.0.0.1`, find the LAN IP, and give the user `http://<LAN-IP>:<port>/login/`. OAuth redirect URIs use `location.origin` dynamically. The Camofox browser tool can't run JS — verify with `curl` and have the user test in a real browser.

**Parallel implementation + validation:** one implementer card makes the change while one explorer/researcher card verifies config, docs, or source mapping. A reviewer card can depend on both. Do not make the implementer own unrelated verification just because the user mentioned both in one sentence. Orchestrator's job.

**Pipeline with gates:** `planner → implementer → reviewer`. Each stage's `parents=[previous_task]`. Reviewer blocks or completes; if reviewer blocks, the operator unblocks with feedback and respawns. Orchestrator's job.

**Same-profile queue:** N tasks, all assigned to the same profile, no dependencies between them. Dispatcher serializes — that profile processes them in priority order, accumulating experience in its own memory. Orchestrator's job; worker just handles each card as it arrives.

**Human-in-the-loop:** Any task can `kanban_block()` to wait for input. Dispatcher respawns after `/unblock`. The comment thread carries the full context. Worker's job; orchestrator may also block if it needs design clarification.

## CLI fallback (for scripting)

Every `kanban_*` tool has a CLI equivalent for human operators and scripts. The CLI is also usable from `execute_code` via `subprocess.run(["hermes", "kanban", ...])` — useful for batch-creating task graphs (see [references/cli-commands.md](references/cli-commands.md) for the full flag reference).

| Tool | CLI |
|---|---|
| `kanban_show` | `hermes kanban show <id> --json` |
| `kanban_complete` | `hermes kanban complete <id> --summary "..." --metadata '{...}'` |
| `kanban_block` | `hermes kanban block <id> "reason"` |
| `kanban_create` | `hermes kanban create "title" --assignee <profile> [--parent <id>]` |
| Board create | `hermes kanban boards create <slug> --name "Display Name" --switch` |
| Board switch | `hermes kanban boards switch <slug>` |
| Board list | `hermes kanban boards list` |
| Task list (JSON) | `hermes kanban list --json` |

**Pitfall:** `--board <slug>` is NOT a valid flag for `hermes kanban create`. Boards are selected by switching (`hermes kanban boards switch <slug>`) or by passing `--switch` during board creation. Attempting `--board` will fail with an argparse error about unrecognized arguments.

**Pitfall:** `hermes kanban boards create` takes the slug as a positional argument, not `--slug`. The display name is `--name`, not positional. Run `hermes kanban boards create --help` if unsure.

Use the tools from inside an agent; the CLI exists for the human at the terminal. The CLI is unavailable inside Docker/Modal/SSH terminal backends because the `hermes` binary isn't installed there — use the tools.

### Batch task creation via execute_code

When creating a task graph with many cards and dependency links, calling `kanban_create` one at a time is tedious. Use `execute_code` with a Python helper that calls `subprocess.run(["hermes", "kanban", "create", ...])` and captures the JSON `task_id` from each response, then passes it as `--parent` to dependent cards. Key flags for project planning: `--goal` + `--goal-max-turns N` for open-ended tasks, `--priority N` for ordering, `--workspace dir:/path/to/project` for shared project directory, `--idempotency-key <unique-string>` to prevent duplicate cards on re-runs.

## References (full role playbooks)

- [references/orchestrator.md](references/orchestrator.md) — decomposition, routing, anti-temptation rules, fan-out patterns, goal-mode cards, recovering stuck workers
- [references/worker.md](references/worker.md) — handoff shapes, retry diagnostics, workspace handling, blocking vs completing, claiming created cards, codex-lane patterns
- [references/codex-lane.md](references/codex-lane.md) — using Codex CLI as an isolated implementation lane inside a kanban worker
- [references/svelte5-sveltekit-pitfalls.md](references/svelte5-sveltekit-pitfalls.md) — TypeScript 5.7 Uint8Array, SSR hydration, auth store bugs, service worker types (discovered during Pinafore v3 rewrite)
- [references/dev-server-lan-testing.md](references/dev-server-lan-testing.md) — exposing Vite/preview dev servers to LAN devices, `--host 0.0.0.0` flag quirks, OAuth redirect URI behavior
- [templates/pmb-codex-lane-prompt.md](templates/pmb-codex-lane-prompt.md) — copy-paste PMB safety prompt template
