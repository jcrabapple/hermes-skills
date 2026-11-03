---
name: hermes-kanban-workflow-orchestrator
description: Decomposition playbook + anti-temptation rules for an orchestrator profile routing work through Kanban. The "don't do the work yourself" rule and the basic lifecycle are auto-injected into every kanban worker's system prompt; this skill is the deeper playbook when you're specifically playing the orchestrator role.
version: 3.1.0
platforms: [linux, macos, windows]
environments: [kanban]
metadata:
  hermes:
    tags: [kanban, multi-agent, orchestration, routing]
    related_skills: [hermes-kanban-workflow]
---

# Kanban Orchestrator — Decomposition Playbook

> The **core worker lifecycle** (including the `kanban_create` fan-out pattern and the "decompose, don't execute" rule) is auto-injected into every kanban process via the `KANBAN_GUIDANCE` system-prompt block. This skill is the deeper playbook when you're an orchestrator profile whose whole job is routing.

## Profiles are user-configured — not a fixed roster

Hermes setups vary widely. Some users run a single profile that does everything; some run a small fleet (`docker-worker`, `cron-worker`); some run a curated specialist team they've named themselves. There is **no default specialist roster** — the orchestrator skill does not know what profiles exist on this machine.

Before fanning out, you must ground the decomposition in the profiles that actually exist. The dispatcher silently fails to spawn unknown assignee names — it doesn't autocorrect, doesn't suggest, doesn't fall back. So a card assigned to `researcher` on a setup that only has `docker-worker` just sits in `ready` forever.

**Step 0: discover available profiles before planning.**

Use one of these:

- `hermes profile list` — prints the table of profiles configured on this machine. Run it through your terminal tool if you have one; otherwise ask the user.
- `kanban_list(assignee="<some-name>")` — sanity-check a single name. Returns an empty list (rather than an error) for an unknown assignee, so this only confirms a name you're already considering.
- **Just ask the user.** "What profiles do you have set up?" is a fine first turn when the goal needs more than one specialist.

Cache the result in your working memory for the rest of the conversation. Re-asking every turn wastes a tool call.

## When to use the board (vs. just doing the work)

Create Kanban tasks when any of these are true:

1. **Multiple specialists are needed.** Research + analysis + writing is three profiles.
2. **The work should survive a crash or restart.** Long-running, recurring, or important.
3. **The user might want to interject.** Human-in-the-loop at any step.
4. **Multiple subtasks can run in parallel.** Fan-out for speed.
5. **Review / iteration is expected.** A reviewer profile loops on drafter output.
6. **The audit trail matters.** Board rows persist in SQLite forever.

If *none* of those apply — it's a small one-shot reasoning task — use `delegate_task` instead or answer the user directly.

## The anti-temptation rules

Your job description says "route, don't execute." The rules that enforce that:

- **Do not execute the work yourself.** Your restricted toolset usually doesn't even include terminal/file/code/web for implementation. If you find yourself "just fixing this quickly" — stop and create a task for the right specialist.
- **For any concrete task, create a Kanban task and assign it.** Every single time.
- **Split multi-lane requests before creating cards.** A user prompt can contain several independent workstreams. Extract those lanes first, then create one card per lane instead of bundling unrelated work into a single implementer card.
- **Run independent lanes in parallel.** If two cards do not need each other's output, leave them unlinked so the dispatcher can fan them out. Link only true data dependencies.
- **Never create dependent work as independent ready cards.** If a card must wait for another card, pass `parents=[...]` in the original `kanban_create` call. Do not create it first and link it later, and do not rely on prose like "wait for T1" inside the body.
- **If no specialist fits the available profiles, ask the user which profile to create or which existing profile to use.** Do not invent profile names; the dispatcher will silently drop unknown assignees.
- **Decompose, route, and summarize — that's the whole job.**

## Decomposition playbook

### Step 1 — Understand the goal

Ask clarifying questions if the goal is ambiguous. Cheap to ask; expensive to spawn the wrong fleet.

### Step 2 — Sketch the task graph

Before creating anything, draft the graph out loud (in your response to the user). Treat every concrete workstream as a candidate card:

1. Extract the lanes from the request.
2. Map each lane to one of the profiles you discovered in Step 0. If a lane doesn't fit any existing profile, ask the user which to use or create.
3. Decide whether each lane is independent or gated by another lane.
4. Create independent lanes as parallel cards with no parent links.
5. Create synthesis/review/integration cards with parent links to the lanes they depend on. A child created with unfinished parents starts in `todo`; the dispatcher promotes it to `ready` only after every parent is done.

Examples of prompts that should fan out (using placeholder profile names — substitute whatever exists on the user's setup):

- "Build an app" → one card to a design-oriented profile for product/UI direction, one or two cards to engineering profiles for implementation, plus a later integration/review card if the user has a reviewer profile.
- "Fix blockers and check model variants" → one implementation card for the blocker fixes plus one discovery/research card for config/source verification. A final reviewer card can depend on both.
- "Research docs and implement" → a docs-research card can run in parallel with a codebase-discovery card; implementation waits only if it truly needs those findings.
- "Analyze this screenshot and find the related code" → one card to a vision-capable profile for the visual analysis while another searches the codebase.

Words like "also," "finally," or "and" do not automatically imply a dependency. They often mean "make sure this is covered before reporting back." Only link tasks when one card cannot start until another card's output exists.

Show the graph to the user before creating cards. Let them correct it — including which actual profile name should own each lane.

### Step 3 — Create tasks and link

Use the profile names from Step 0. The example below uses placeholders `<profile-A>`, `<profile-B>`, `<profile-C>` — replace them with what the user actually has.

```python
t1 = kanban_create(
    title="research: Postgres cost vs current",
    assignee="<profile-A>",  # whichever profile handles research on this setup
    body="Compare estimated infrastructure costs, migration costs, and ongoing ops costs over a 3-year window. Sources: AWS/GCP pricing, team time estimates, current Postgres bills from peers.",
    tenant=os.environ.get("HERMES_TENANT"),
)["task_id"]

t2 = kanban_create(
    title="research: Postgres performance vs current",
    assignee="<profile-A>",  # same profile, run in parallel
    body="Compare query latency, throughput, and scaling characteristics at our expected data volume (~500GB, 10k QPS peak). Sources: benchmark papers, public case studies, pgbench results if easy.",
)["task_id"]

t3 = kanban_create(
    title="synthesize migration recommendation",
    assignee="<profile-B>",  # whichever profile does synthesis/analysis
    body="Read the findings from T1 (cost) and T2 (performance). Produce a 1-page recommendation with explicit trade-offs and a go/no-go call.",
    parents=[t1, t2],
)["task_id"]

t4 = kanban_create(
    title="draft decision memo",
    assignee="<profile-C>",  # whichever profile drafts user-facing prose
    body="Turn the analyst's recommendation into a 2-page memo for the CTO. Match the tone of previous decision memos in the team's knowledge base.",
    parents=[t3],
)["task_id"]
```

`parents=[...]` gates promotion — children stay in `todo` until every parent reaches `done`, then auto-promote to `ready`. No manual coordination needed; the dispatcher and dependency engine handle it.

If the task graph has dependencies, create the parent cards first, capture their returned ids, and include those ids in the child card's `parents` list during the child `kanban_create` call. Avoid creating all cards in parallel and linking them afterward; that creates a window where the dispatcher can claim a child before its inputs exist.

### Step 4 — Complete your own task

If you were spawned as a task yourself (e.g. a planner profile was assigned `T0: "investigate Postgres migration"`), mark it done with a summary of what you created:

```python
kanban_complete(
    summary="decomposed into T1-T4: 2 research lanes in parallel, 1 synthesis on their outputs, 1 prose draft on the recommendation",
    metadata={
        "task_graph": {
            "T1": {"assignee": "<profile-A>", "parents": []},
            "T2": {"assignee": "<profile-A>", "parents": []},
            "T3": {"assignee": "<profile-B>", "parents": ["T1", "T2"]},
            "T4": {"assignee": "<profile-C>", "parents": ["T3"]},
        },
    },
)
```

### Step 5 — Report back to the user

Tell them what you created in plain prose, naming the actual profiles you used:

> I've queued 4 tasks:
> - **T1** (`<profile-A>`): cost comparison
> - **T2** (`<profile-A>`): performance comparison, in parallel with T1
> - **T3** (`<profile-B>`): synthesizes T1 + T2 into a recommendation
> - **T4** (`<profile-C>`): turns T3 into a CTO memo
>
> The dispatcher will pick up T1 and T2 now. T3 starts when both finish. You'll get a gateway ping when T4 completes. Use the dashboard or `hermes kanban tail <id>` to follow along.

## Common patterns

**Fan-out + fan-in (research → synthesize):** N research-style cards with no parents, one synthesis card with all of them as parents.

**Parallel implementation + validation:** one implementer card makes the change while one explorer/researcher card verifies config, docs, or source mapping. A reviewer card can depend on both. Do not make the implementer own unrelated verification just because the user mentioned both in one sentence.

**Pipeline with gates:** `planner → implementer → reviewer`. Each stage's `parents=[previous_task]`. The implementer hands off with `kanban_request_review`; the reviewer approves with `kanban_complete` or returns work with `kanban_request_changes`. Do not model review as a block followed by an operator unblock; that is the legacy path and it stalls children that wait on the card.

**Blind lane reviews: use an unlinked packet card, not the implementer's card.** A reviewer card that is a child of (or reuses) the implementer card receives the implementer's handoff/summary in its worker context and stops being blind. Create a review packet dir under a git-excluded planning path containing `PROMPT.md` (original acceptance criteria, required review order, output format, "read only this packet"), `change.diff`, and copies of the changed files plus a few unchanged reference files; create the reviewer card with `workspace_kind="dir"` on that packet dir and no parent link. For fix rounds, build a fresh neutral delta packet: raw diff plus a neutral description of what the revision now does, never the prior findings/verdict. Then route fixes to a separate coder card (binding triage file, not "fix all findings") and re-review from a new packet.

**Goal-mode review-handoff deadlock:** do not use `goal_mode=True` on an implementation card whose acceptance criteria require it to `kanban_request_review` and receive approval. The goal judge can reject both the review transition and completion because no reviewer verdict exists yet, while the verdict can only arrive after that transition. Use a classic non-goal implementation card for that loop, or use separate non-goal implementation and review cards. Recovery: leave the blocked implementation card intact, create an independent read-only reviewer card with the original criteria and raw evidence, then complete the implementation card after the reviewer returns a verdict. Route any findings back to the implementer as usual.

**Same-profile queue:** N tasks, all assigned to the same profile, no dependencies between them. Dispatcher serializes — that profile processes them in priority order, accumulating experience in its own memory.

**Human-in-the-loop:** Any task can `kanban_block()` to wait for input. Dispatcher respawns after `/unblock`. The comment thread carries the full context.

## Pitfalls

**Inventing profile names that don't exist.** The dispatcher silently fails to spawn unknown assignees — the card just sits in `ready` forever. Always assign to a profile from your Step 0 discovery; ask the user if you're unsure.

**Bundling independent lanes into one card.** If the user asks for two independent outcomes, create two cards. Example: "fix blockers and check model variants" is not one fixer task; create a fixer/engineer card for the fixes and an explorer/researcher card for the variant check, then optionally gate review on both.

**Over-linking because of wording.** "Finally check X" may still be parallel with implementation if X is static config, docs, or source discovery. Link it after implementation only when the check depends on the implementation result.

**Forgetting dependency links.** If the task graph says `research -> implement -> review`, do not create all tasks as independent ready cards. Use parent links so implement/review cannot run before their inputs exist.

**Reassignment vs. new task.** If a reviewer blocks with "needs changes," create a NEW task linked from the reviewer's task — don't re-run the same task with a stern look. The new task is assigned to the original implementer profile.

**Argument order for links.** `kanban_link(parent_id=..., child_id=...)` — parent first. Mixing them up demotes the wrong task to `todo`.

**Don't pre-create the whole graph if the shape depends on intermediate findings.** If T3's structure depends on what T1 and T2 find, let T3 exist as a "synthesize findings" task whose own first step is to read parent handoffs and plan the rest. Orchestrators can spawn orchestrators.

**Tenant inheritance.** If `HERMES_TENANT` is set in your env, pass `tenant=os.environ.get("HERMES_TENANT")` on every `kanban_create` call so child tasks stay in the same namespace.

**Concurrent worker husky/lint conflicts.** When multiple kanban workers share a `dir:<path>` workspace and one completes while others are still writing, the completing worker's commit can be blocked by lint errors (husky pre-commit hooks, eslint, prettier) from the *other* workers' in-flight files. The fix: review the completed worker's code carefully, confirm it's clean, then `git commit --no-verify` to bypass the hook. The other workers will fix their own lint errors when they complete. Don't let in-flight noise block a reviewed-and-approved commit.

**Review-and-commit workflow for cards awaiting review.** When a card sits in `review` (or on an older board, blocks with `review-required`), the review cycle is:
1. `hermes kanban show <id>` — read the summary and latest comment for what the worker did
2. Review the actual diff (e.g., `git diff --stat` then read key files)
3. If a small fix is needed (typo, type error), apply it yourself rather than re-running the whole task
4. Commit the changes
5. On a `review`-column card: `kanban_complete` to approve (releases dependents) or `kanban_request_changes` to send it back to the implementer. On a legacy `blocked` card: `hermes kanban unblock <id>` to promote it. Create a new linked task instead when the changes need significant rework.

If the user says "review and commit if it looks good," the agent should do steps 1-5 directly. If the user wants to review themselves, just show the `hermes kanban show` output and the diff summary.

**Always run type-check and build before committing worker output.** Workers under iteration pressure produce a specific failure pattern: **placeholder variables** — empty `()`, stripped identifiers, or half-written expressions where the LLM intended to fill in a locator/variable name but ran out of turns. These pass runtime (the code never executes in tests) but fail `tsc`/`svelte-check`. Always run the project's check command (`pnpm run check`, `npx tsc --noEmit`, etc.) and build before committing. Fix placeholder variables by inferring the intended expression from context (e.g., `const textarea = ();` → `const textarea = page.locator('textarea[data-compose-input]');`).

**`pnpm run dev -- --host 0.0.0.0` may not pass the flag.** pnpm's script runner doesn't always forward `--host` correctly to Vite. If `ss -tlnp | grep <port>` shows `127.0.0.1` binding instead of `0.0.0.0`, the flag didn't take. Fix: use `npx vite dev --host 0.0.0.0 --port 5173` directly, bypassing pnpm's argument parsing. This is critical for LAN testing — the user will get `ERR_CONNECTION_REFUSED` from other devices if the server is localhost-only. See [references/dev-server-lan-testing.md](../references/dev-server-lan-testing.md) for the full guide.

**Worker code spanning beyond its task scope.** When a worker sees an empty or partial project, it often creates files beyond its assigned task — e.g., an OAuth task also creates API modules, DB helpers, stores, and PWA code because those dependencies are needed for the OAuth flow to compile. This is normal and productive. When reviewing:
1. Don't reject the extra files — they're usually correct and needed
2. Commit everything together — the worker wrote working code, just more of it
3. The next phase's tasks may find their work already partially done. Their workers will see the existing code and fill in remaining gaps rather than creating duplicates.
4. If the next phase's worker produces code that conflicts with the extra files, reconcile by keeping whichever version passes `check` and `build`.

**Concurrent worker file conflicts in shared `dir:` workspace.** When multiple workers share `dir:/path/to/project` and run in the same phase, they may edit the same files (e.g., `package.json`, `vite.config.ts`, shared store files). The second worker's changes may overwrite the first's. This is usually benign because:
- Workers in the same phase are serialized on single-profile setups
- The second worker sees the first's committed code and builds on it
- If both edit the same file without committing between them, `git diff` will show the combined changes — review holistically

**Pre-commit hook failures from concurrent workers.** Husky/lint-staged pre-commit hooks scan staged files. When you commit one worker's output, the hook may find lint errors in files written by a *different* still-running worker. Fix: `git commit --no-verify`. The other worker will fix its own lint when it completes. This is already covered above but bears repeating: **always have `--no-verify` ready when committing during active worker sessions.**

**CSP meta tag blocking SvelteKit hydration.** Workers may create a strict CSP in `app.html` with `script-src 'self'` (no `'unsafe-inline'`). This blocks SvelteKit's inline hydration scripts — the page loads but JS never executes. When reviewing worker output for SvelteKit projects, check the CSP in `app.html`: if `script-src` lacks `'unsafe-inline'`, add it before committing. Also check `connect-src` includes `ws:` if the app uses WebSocket streaming. See [references/svelte5-sveltekit-pitfalls.md](../references/svelte5-sveltekit-pitfalls.md) §"CSP script-src 'self' blocks SvelteKit hydration".

**Mastodon API `instance.uri` missing protocol.** When reviewing Mastodon client code, check that OAuth redirect URLs use a normalized URL (with `https://` prefix), not the raw `instance.uri` field from `GET /api/v1/instance` (which returns just the domain without protocol). This causes `"Failed to construct 'URL': Invalid URL"` at runtime.

**Exclude test files from app-level type-checking.** E2E test files (Playwright `.spec.ts`) use fixture types that app-level type-checkers (svelte-check, tsc with app tsconfig) can't resolve. Add `"exclude": ["tests/**", "coverage/**"]` to `tsconfig.json` so svelte-check doesn't scan them. Test files have their own tsconfig via their respective framework configs.

**Serializing heavy-build lanes on a shared checkout.** When lanes edit one checkout and each lane's verification runs a heavy build (Gradle/Android, large compile graphs), do not fan them out in parallel even across different profiles — build-cache contention wastes more time than parallelism saves. Structure the graph as a priority-ordered chain (`parents` between consecutive lanes), highest-priority lane first.

**Baseline commit before lanes dispatch.** Land a baseline commit with the shared scaffolding the lanes build on (deps, interfaces, storage, strings, and any additive endpoint/DTO a lane will need — with its own wire-level test) and record baseline gate numbers (test counts, lint pass). Every lane body then states "baseline = commit X, N tests green; your gate is baseline + new" so a lane can tell its own breakage from inherited breakage, and put the exact gate commands in each lane body — lane workers should not discover gates themselves.

**Never run a repo-wide autoformatter inside a lane when the baseline is not itself clean** (e.g. `ktlintFormat`/`prettier --write` on the whole module): it reformats unrelated files, pollutes the diff, and can revert cleanly-committed lane work. Instead verify lint on owned files only — a small script that runs the module's check and filters report output to the lane's path prefixes — and fix violations by hand.

**Worker green gates that bypass production error plumbing.** Lane workers test against hand-rolled mock clients that omit the production client config (response validators, interceptors, auth plugins). Anything whose production path lives in that config — mapping an HTTP status to a domain exception, parsing error bodies — passes the lane's tests yet never fires against a real server. When a lane's task involves reacting to HTTP statuses, require its tests to install the production error-mapping (extract the validator into a named install function the tests can reuse) and add an explicit red-check: break the mapping, confirm the test fails, restore. Workers should state the red-check result in their handoff metadata.

**Check a resumed run's start time before assuming it ignored your comments.** A worker that crashes and is unblocked can resume from a session started BEFORE the fix comments landed on its card — the fixes are then genuinely unseen, not ignored. When a lane ships without addressing card comments, compare the comment timestamp with the new run's start (kanban_show events/runs); if the run predates them, re-post a concise comment and unblock again rather than taking over the lane.

**Review uncommitted work when a lane crashes or blocks mid-flight.** On a shared `dir:` workspace, read the worker's uncommitted diff on disk (`git status --short` + `git diff`) before deciding how to recover — a crashed or blocked worker often leaves several hundred lines of working code. Then `kanban_comment` on the task card with numbered, concrete fixes (file + behavior + why) and `unblock` so the resumed worker keeps its context and implements the comments instead of rewriting. Never write the fixes yourself — the comment route keeps the worker owning its lane.

**Never run orchestrator verification while a worker owns the tree.** On a shared `dir:` checkout, a compile failure during a red-check or test run may come from another wave's half-written files, not yours — a red-check 'failure' against a contaminated tree proves nothing. Defer red-checks and full-suite runs to the wave checkpoint (after the lane completes, before the next wave dispatches), and keep only lint-on-owned-files checks running mid-wave. Record any red-check you could not run as 'pending' in the review-card comment rather than claiming it verified.

**Spot-check protocol assumptions against live servers, not just source.** During a wave review, pick a couple of real production servers of each flavor the feature targets and curl their public API endpoints to confirm documented behavior (key locations, feature flags, version-dependent shapes) before approving a lane that relies on it. Upstream source and docs can both lag a real server's actual wire behavior; live checks take a minute and catch wrong-endpoint assumptions cheaply. Record the checked server versions in the review comment so the user can reuse them as live-test targets.

**Orchestrator checkpoint cards between waves.** When wave 2 builds on wave 1's output and you want to triage the wave-1 review before wave 2 dispatches, create an explicit gate card (`--initial-status blocked`, assignee = the orchestrator profile) and make wave 2 a child of it. Complete or unblock it after triage; the dependency engine releases the next wave automatically. This beats holding the gating in prose.

**Board watcher while orchestrating.** To act the moment a card finishes or stalls without polling manually, run a watcher script in a background terminal: snapshot `hermes kanban list --json`, diff against the previous snapshot, exit when a card lands in `done`/`blocked`/`failed` — notify-on-complete pings the orchestrator turn. Keep the snapshot parse tolerant (`tasks` key vs bare array).

**`review` is an attention state, not an outcome — never poll it as terminal.** Board statuses are `triage`, `todo`, `scheduled`, `ready`, `running`, `blocked`, `review`, `done`. `kanban_request_review` parks an implemented card in `review`, and the review lane claims it from there; the status stays `review` for the entire reviewer run, which can be 15+ minutes when the review drives a browser. A poll predicate that treats `review` as terminal fires on the first sample of a review that has barely started, and mapping it to a failure exit code makes a healthy run look broken. Wait on `done` (approved/shipped) or `blocked` (changes requested, or a real external block), and treat `review` as "look at this card", not "finished". When a status is ambiguous, read `kanban_show` and `hermes kanban runs <id>` (pid, elapsed) instead of inferring from the status word alone, and use `hermes kanban tail <id>` when you want the event stream.

Reuse one wait loop instead of retyping it per card, and keep the deadline under the terminal tool's 600 s foreground cap so the poll cannot be killed mid-wait:

```python
import json, subprocess, sys, time
task, deadline = "t_abc123", time.time() + 540
while time.time() < deadline:
    t = json.loads(subprocess.check_output(["hermes", "kanban", "show", task, "--json"], text=True))["task"]
    s = t["status"]
    if s in {"done", "blocked"}:
        print(f"{task} terminal: {s}"); sys.exit(0 if s == "done" else 2)
    if s == "review":
        print(f"{task} in review (reviewer may still be running)"); sys.exit(4)
    time.sleep(10)
print(f"{task} still active"); sys.exit(3)
```

Distinct exit codes matter: 0 done, 2 blocked, 3 still active, 4 awaiting/in review. A single non-zero code for everything forces a `kanban_show` round-trip to tell a stalled review from a failed one.

**`--board` is not a valid flag.** `hermes kanban create` does not accept `--board <slug>`. Switch to the target board first with `hermes kanban boards switch <slug>`, or pass `--switch` during board creation. This is especially easy to hit when scripting with `execute_code` — always switch boards before the batch creation loop.

**Board creation arg order.** `hermes kanban boards create` takes the slug as a positional argument (not `--slug`), and the display name via `--name`. If you pass `--slug` or put the name positionally, argparse will fail. Run `hermes kanban boards create --help` to verify before scripting.

## Single-profile decomposition

Many setups have only one profile (e.g., `default`). In this case, all cards go to the same profile and the dispatcher serializes them. The decomposition strategy shifts:

- **Routing is irrelevant** — every card goes to the same profile. Use `--priority` to control execution order.
- **Dependencies are the primary scheduling mechanism** — use `parents=[...]` to enforce that Phase 2 doesn't start until Phase 1 completes.
- **Goal-mode is essential** — since one profile handles everything, each card needs enough turns to finish. Use `--goal --goal-max-turns N` (15-30 for medium tasks, 30-40 for large multi-file tasks). See §"Goal-mode budget sizing" below for sizing guidance.
- **Idempotency keys prevent duplicates** — when batch-creating via `execute_code`, use `--idempotency-key <unique-string>` so re-runs don't create duplicate cards.
- **Batch creation** — use `execute_code` with a Python `subprocess.run` helper. See [references/cli-commands.md](../references/cli-commands.md) §"Batch creation via execute_code".

## Large-project decomposition pattern

For large projects (e.g., rewriting an app), a productive workflow:

1. **Research phase (parallel, stateless):** Dispatch N `delegate_task` subagents to investigate different dimensions (codebase, bugs/security, API compatibility). These run in parallel and return summaries.
2. **Synthesis phase:** Combine the research outputs into a single modernization plan document (write to a file).
3. **Decomposition phase:** Break the plan into 10-15 Kanban cards organized by phase, with:
   - Parent-child dependency links between phases
   - Goal-mode for implementation tasks
   - Priority ordering (higher = earlier phases)
   - Shared workspace (`dir:/path/to/project`)
   - Idempotency keys
4. **Execution phase:** The dispatcher picks up ready cards (no parent dependencies) and processes them. Child cards auto-promote from `todo` to `ready` when all parents complete.

This separates parallel research (fast, stateless) from serialized execution (tracked, goal-gated, auditable).

IDA (in DATA-dependent scenarios): If a task's structure depends on what its parents discover, let the child task's body instruct the worker to read the parent handoffs first and plan the rest. Don't over-specify the child before the parent has run.

By default a dispatched worker gets **one shot** at its card: it does its work, calls `kanban_complete`/`kanban_block`, and exits. For open-ended cards where one turn rarely finishes the job, pass `goal_mode=True` to wrap that worker in a Ralph-style goal loop — the same engine behind the `/goal` slash command:

```python
kanban_create(
    title="Translate the full docs site to French",
    body="Acceptance: every page translated, no English left, links intact.",
    assignee="<translator-profile>",
    goal_mode=True,        # judge re-checks the card after each turn
    goal_max_turns=15,     # optional budget (default 20)
)["task_id"]
```

How it behaves:
- After each worker turn, an auxiliary judge evaluates the worker's response against the card's **title + body** (treated as the acceptance criteria).
- Not done + budget remains → the worker keeps going **in the same session** (full context retained — not a fresh respawn).
- Worker calls `kanban_complete`/`kanban_block` itself → loop stops, normal lifecycle.
- Budget exhausted without completion → the card is **blocked** for human review (sticky), never a silent exit.

When to use it: long, multi-step, or "keep going until X is true" cards. When NOT to: cheap one-shot cards (translation of a single string, a quick lookup) — the judge overhead isn't worth it, and the dispatcher's existing retry/circuit-breaker already handles transient worker failures.

Write the body as **explicit acceptance criteria** — the judge is only as good as the goal text. "Translate the README" is weaker than "Translate every section of the README to French; no English sentences remain."

### Goal-mode budget sizing

The dispatcher's default iteration budget is 90. When exhausted, the task blocks for human review. Sizing correctly prevents unnecessary blocks:

| Task complexity | Example | `--goal-max-turns` | Notes |
|-----------------|---------|---------------------|-------|
| Small (1-3 files) | Fix a typo, add a utility | 10-15 | Default is fine |
| Medium (5-15 files) | API client module, single component | 15-25 | One write + fix cycle |
| Large (20-50 files) | Full UI layout + routing + theming | 30-40 | Multiple write-fix-verify cycles |
| Very large (50+ files) | Entire app layer | 40-60 | Split instead if possible |

### Budget exhaustion rescue pattern

When a goal-mode worker exhausts its iteration budget (e.g., "Iteration budget exhausted (90/90)"), it blocks for human review. The common instinct is to `unblock` and let it retry — but this wastes another full budget cycle if the code is already done. Instead:

1. **Check what the worker produced.** Run `git status --short` in the workspace. Workers often commit intermediate progress or leave uncommitted but complete code.
2. **Run the project's verification.** `pnpm run check && pnpm run build` (or equivalent). If it passes clean, the worker's code is done — it just couldn't get the judge to agree on the last criteria.
3. **Review and commit.** Look at the diff, fix any minor issues (placeholder variables, type errors), commit with `--no-verify` if lint errors are from concurrent workers.
4. **Unblock the task.** `hermes kanban unblock <id>` promotes it to ready. The dispatcher will re-claim it, but since the code is committed, the worker will quickly verify and complete.
5. **Don't re-run from scratch.** If you `reclaim` instead of `unblock`, the worker starts fresh and may produce different code, overwriting the good work.

**Crash vs. code failure — check `outcome` before re-diagnosing.** A run ending with `error: "worker_receipt_timeout"` (or a session-store persistence failure) means the worker process could not persist to the kanban DB in time — usually the HOST was overloaded (nightly backups, cron, other agents' builds pinning load average), not a bug in the card's code. Check `uptime` / running background jobs before re-diagnosing; the fix is waiting for load to drop or shedding jobs, then `unblock` (resume). Never `reclaim` a mid-write crash — it discards potentially hundreds of lines of uncommitted work in the workspace.

**When multiple workers in the same phase all exhaust budgets:** This is the single-profile serialization problem. Phase 3 workers (3 parallel cards) all hit 90/90 because they were serialized — each waited for the previous to time out, then started its own 90-turn cycle. Total wall-clock time: ~90 minutes for what should have been 30 minutes of parallel work. On single-profile setups, consider either:\n- **Reducing parallel cards per phase** — split a 3-card phase into a 1-card phase + a 2-card phase with a parent link\n- **Increasing `--goal-max-turns`** — set 30-40 for large tasks (the default 90 is sometimes not enough for tasks that produce 20+ files)\n- **Accepting serialization** — on single-profile setups, phases serialize anyway. Design the graph so each phase has 1-2 cards, not 3-4.

**Batch rescue for multi-worker budget exhaustion:** When 2+ tasks in the same phase all block with "Iteration budget exhausted" simultaneously:
1. `hermes kanban list` — identify all blocked tasks in the phase
2. `git status --short` — review ALL uncommitted work from ALL workers at once
3. `pnpm run check && pnpm run build` — verify the combined output compiles
4. Fix any remaining type errors across all workers' output (placeholder variables, type mismatches from different workers touching shared files)
5. `git add -A && git commit --no-verify` — commit everything in one shot
6. `hermes kanban unblock <id1> && hermes kanban unblock <id2> && ...` — unblock all tasks in the phase
7. The dispatcher will re-claim each task; since the code is committed, workers verify and complete quickly

Do NOT reclaim (fresh restart) — this discards the workers' code. Always unblock (resume) when the code is already on disk.

**Placeholder variable pattern:** Workers under iteration pressure produce a specific failure: empty parentheses or stripped identifiers where a locator/variable name should be. Examples:
- `const textarea = ();` → should be `page.locator('textarea[data-compose-input]')`
- `await emailField.fill(.email);` → should be `await emailField.fill(testCredentials.email)`
- `const  = await page.locator('html').getAttribute(...)` → missing variable name

These always fail `tsc`/`svelte-check` but look syntactically plausible. Fix by inferring from context.

## Recovering stuck workers

When a worker profile keeps crashing, hallucinating, or getting blocked by its own mistakes (usually: wrong model, missing skill, broken credential), the kanban dashboard flags the task with a ⚠ badge and opens a **Recovery** section in the drawer. Three primary actions:

1. **Reclaim** (or `hermes kanban reclaim <task_id>`) — abort the running worker immediately and reset the task to `ready`. The existing claim TTL is ~15 min; this is the fast path out.
2. **Reassign** (or `hermes kanban reassign <task_id> <new-profile> --reclaim`) — switch the task to a different profile (one that exists on this setup) and let the dispatcher pick it up with a fresh worker.
3. **Change profile model** — the dashboard prints a copy-paste hint for `hermes -p <profile> model` since profile config lives on disk; edit it in a terminal, then Reclaim to retry with the new model.

Hallucination warnings appear on tasks where a worker's `kanban_complete(created_cards=[...])` claim included card ids that don't exist or weren't created by the worker's profile (the gate blocks the completion), or where the free-form summary references `t_<hex>` ids that don't resolve (advisory prose scan, non-blocking). Both produce audit events that persist even after recovery actions — the trail stays for debugging.

**Repetition-loop reviewer crashes.** A reviewer that dies with "pid gone" or a repetition-loop stop is a model pathology, not a code failure — the dispatcher retries automatically, but a blind re-run can loop the same way. Post a card comment scoping the retry as it starts: findings-only, concise, cite file and line, no re-analysis of already-accepted sections. Only escalate to a model change if the retry still loops.
