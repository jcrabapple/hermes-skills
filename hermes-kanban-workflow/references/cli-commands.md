# Hermes Kanban CLI Command Reference

Full reference for `hermes kanban` CLI commands and their flags. Use this when the tool-level `kanban_*` functions aren't available or when scripting batch operations via `execute_code` + `subprocess.run`.

> **Always switch to the target board first** with `hermes kanban boards switch <slug>` before creating tasks. There is no `--board` flag on `kanban create`.

## Board management

### Create a board

```
hermes kanban boards create <slug> [--name "Display Name"] [--description "..."] [--color "#8b5cf6"] [--icon "emoji"] [--switch] [--default-workdir /path]
```

- `slug` (positional, required) — kebab-case board slug
- `--name` — human-readable display name (defaults to Title Case of slug)
- `--description` — optional description
- `--color` — hex color for dashboard
- `--icon` — emoji or single character
- `--switch` — switch to the new board after creating
- `--default-workdir` — default workspace path for tasks on this board

### List / switch boards

```
hermes kanban boards list
hermes kanban boards switch <slug>
hermes kanban boards show
hermes kanban boards current
```

## Task management

### Create a task

```
hermes kanban create "Title" \
  --assignee <profile> \
  --body "Task body / acceptance criteria" \
  --workspace <workspace-kind> \
  --priority <int> \
  --parent <task-id> \
  [--parent <task-id> ...] \
  --goal --goal-max-turns <int> \
  --skill <skill-name> \
  --idempotency-key <string> \
  --max-retries <int> \
  --max-runtime <duration> \
  --branch <branch-name> \
  --project <project-slug> \
  --tenant <tenant-name> \
  --created-by <author-name> \
  --initial-status {blocked,running} \
  --triage \
  --json
```

### Key flags

| Flag | Description |
|------|-------------|
| `--assignee` | Profile name (must exist — check with `hermes profile list`) |
| `--body` | Task body (opening post with context, tasks, acceptance criteria) |
| `--workspace` | `scratch`, `worktree`, `worktree:<path>`, `dir:<path>` (default: scratch) |
| `--priority` | Priority tiebreaker (higher = claimed first, default 50) |
| `--parent` | Parent task ID (repeatable for multiple parents) |
| `--goal` | Enable goal-mode (Ralph-style judge loop) |
| `--goal-max-turns` | Turn budget for goal-mode (default 20) |
| `--skill` | Force-load a skill into the worker (repeatable) |
| `--idempotency-key` | Dedup key — if a non-archived task with this key exists, its ID is returned instead of creating a duplicate |
| `--max-retries` | Override consecutive-failure circuit breaker (default 2) |
| `--max-runtime` | Per-task runtime cap: `300`, `90s`, `30m`, `2h`, `1d` |
| `--branch` | Branch name for worktree tasks (e.g., `wt/t6-wire`) |
| `--project` | Link to a project (id or slug) |
| `--initial-status` | `blocked` or `running` (default: normal lifecycle) |
| `--triage` | Park in triage for a specifier to flesh out |

### JSON output

Pass `--json` to get machine-readable JSON output. The response includes `task_id` (or `id` / `slug` depending on version). Use `json.loads(result.stdout)` in Python to parse.

### List tasks

```
hermes kanban list [--json]
hermes kanban ls [--json]
```

### Show a task

```
hermes kanban show <task-id> [--json]
```

### Complete a task

```
hermes kanban complete <task-id> [--summary "..."] [--metadata '{"key": "value"}']
```

### Block a task

```
hermes kanban block <task-id> "reason"
```

### Unblock / promote

```
hermes kanban unblock <task-id>
hermes kanban promote <task-id>
```

### Reclaim / reassign

```
hermes kanban reclaim <task-id>
hermes kanban reassign <task-id> <new-profile> --reclaim
```

### Comment

```
hermes kanban comment <task-id> "comment text"
```

### Link / unlink parent-child

```
hermes kanban link --parent <parent-id> --child <child-id>
hermes kanban unlink --parent <parent-id> --child <child-id>
```

**Pitfall:** Parent first, child second in `link`. Swapping them demotes the wrong task.

### Archive

```
hermes kanban archive <task-id>
```

### Tail (live event stream)

```
hermes kanban tail <task-id>
```

### Stats

```
hermes kanban stats
```

## Batch creation via execute_code

For creating a task graph with many cards and dependencies, use `execute_code` with a Python helper:

```python
import json, subprocess

def kcreate(title, body, assignee="default", parents=None, workspace="scratch",
            priority=50, goal=False, goal_max_turns=20, idempotency_key=None):
    cmd = ["hermes", "kanban", "create", title,
           "--assignee", assignee,
           "--body", body,
           "--workspace", workspace,
           "--priority", str(priority),
           "--json"]
    if parents:
        for p in parents:
            cmd.extend(["--parent", p])
    if goal:
        cmd.append("--goal")
        cmd.extend(["--goal-max-turns", str(goal_max_turns)])
    if idempotency_key:
        cmd.extend(["--idempotency-key", idempotency_key])

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        print(f"ERROR: {result.stderr[:500]}")
        return None
    data = json.loads(result.stdout)
    tid = data.get("task_id") or data.get("id")
    print(f"  Created {tid}: {title}")
    return tid

# Create parent cards first, capture IDs, then pass as parents to children
t1 = kcreate("Phase 0: Setup", "body...", priority=100, goal=True, idempotency_key="phase0")
t2 = kcreate("Phase 1: Implementation", "body...", parents=[t1], priority=80, goal=True, idempotency_key="phase1")
```

### Tips for large project boards

- **Switch to the board first:** Run `hermes kanban boards switch <slug>` before creating tasks.
- **Use idempotency keys:** Prevents duplicate cards if the script is re-run.
- **Use goal-mode (+goal-max-turns):** For implementation tasks that need multiple turns to reach acceptance criteria. Size to the task: 15-25 for medium (5-15 files), 30-40 for large (20-50 files). The dispatcher default of 90 is often too high — workers burn iterations on verification loops. For very large tasks (50+ files), split into smaller cards instead of increasing the budget.
- **Use `--workspace dir:/path/to/project`:** So all workers operate in the same project directory.
- **Create parents before children:** Capture the parent's `task_id` from the JSON response and pass it via `--parent` in the child's create call. Children with unfinished parents start in `todo` and auto-promote to `ready` when all parents complete.
- **Use `--priority`:** Higher priority cards are claimed first when multiple are ready (default 50).
