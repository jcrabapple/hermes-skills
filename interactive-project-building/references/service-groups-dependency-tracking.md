# Service Groups & Dependency Tracking

Reusable architectural pattern for any monitoring/infrastructure tool that needs to organize services into logical groups and track inter-service dependencies.

## Data Model

```python
@dataclass
class ServiceConfig:
    # Existing fields...
    groups: list[str] = field(default_factory=list)       # e.g. ["production", "backend"]
    depends_on: list[str] = field(default_factory=list)   # service names
```

Both fields are optional. A service can belong to multiple groups and depend on multiple services.

## Config Validation (at parse time)

1. **Type check**: Both must be `list[str]` with non-empty string elements.
2. **Self-dependency**: Reject `depends_on` containing the service's own name.
3. **Target existence**: Every `depends_on` target must exist in the service list (typo guard).
4. **Cycle detection**: DFS with WHITE/GRAY/BLACK coloring. Report the full cycle path in the error message so users can fix it without debugging.

```python
def _validate_dependency_graph(services):
    by_name = {s.name: s for s in services}
    # 1. Check targets exist
    for svc in services:
        for dep in svc.depends_on:
            if dep not in by_name:
                raise ConfigError(f"Service '{svc.name}': depends_on references unknown service '{dep}'")
    # 2. DFS cycle detection with path reporting
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {s.name: WHITE for s in services}
    # ... standard DFS with parent tracking for path reconstruction
```

## Group Aggregation

Build `GroupSummary` objects that roll up health across group members:

```python
@dataclass
class GroupSummary:
    name: str
    total: int = 0
    up: int = 0
    degraded: int = 0
    down: int = 0
    unknown: int = 0
    services: list[str] = field(default_factory=list)

    @property
    def status(self) -> Status:
        # Worst-case: DOWN > DEGRADED > UNKNOWN > UP
```

## Dependency Impact (runtime)

After a check run, annotate results based on dependencies:

- **Conservative downgrade**: DEGRADED dep → dependent UP becomes DEGRADED; DOWN dep → dependent becomes DOWN.
- **No upgrade**: A service already DOWN is never upgraded.
- **Transparent details**: Write `details["dependency_impact"]` (list of failing deps) and `details["original_status"]` so dashboards/exports can show *why* a status changed.
- **Missing deps**: If a dependency wasn't checked in this run, leave the dependent unchanged (don't guess).

```python
def apply_dependency_impact(services, results):
    result_by_name = {r.service_name: r for r in results}
    for svc in services:
        if not svc.depends_on:
            continue
        result = result_by_name.get(svc.name)
        if result is None:
            continue
        failing = [{"name": d, "status": result_by_name[d].status.value, "error": result_by_name[d].error}
                   for d in svc.depends_on
                   if d in result_by_name and result_by_name[d].status != Status.UP]
        if not failing:
            continue
        result.details["dependency_impact"] = failing
        result.details["original_status"] = result.status.value
        worst = Status.DOWN if any(f["status"] == "down" for f in failing) else Status.DEGRADED
        if result.status == Status.UP:
            result.status = worst
        elif result.status == Status.DEGRADED and worst == Status.DOWN:
            result.status = Status.DOWN
```

## Topological Sort

Useful for ordering check runs so dependencies are checked before dependents:

```python
def topological_sort(services):
    in_degree = {s.name: sum(1 for _ in s.depends_on) for s in services}
    queue = [n for n, d in in_degree.items() if d == 0]
    order = []
    while queue:
        node = queue.pop(0)
        order.append(node)
        for svc in services:
            if node in svc.depends_on:
                in_degree[svc.name] -= 1
                if in_degree[svc.name] == 0:
                    queue.append(svc.name)
    return order
```

## CLI Command Design

Three modes in one command:
1. **Default** (no flags): Run checks, apply dependency impact, show group summary table.
2. **`--graph`**: Show topological dependency view without running checks.
3. **`--service NAME`**: Show a single service's groups, deps, and what depends on it.

All modes support `--json` for machine-readable output.

## Testing Strategy

- Config validation: self-dep, missing target, cycle detection (A→B→C→A), valid DAG.
- Group aggregation: empty groups, multi-group membership, worst-case roll-up.
- Dependency impact: UP with failing dep → downgrade, DEGRADED dep → DEGRADED, already DOWN → no upgrade, missing dep → no change.
- Topological sort: linear chain, diamond, disconnected components.
- CLI: `--help`, `--json`, `--graph`, `--service`, missing service name, no groups configured.

## Pitfalls

- **Don't cascade transitively at runtime**: Only check direct `depends_on` entries. The cycle check at config-load time ensures the graph is a DAG, but transitive impact walking would amplify noise.
- **Don't couple dependency recording to alerting**: The dependency impact annotation should happen regardless of whether an alert fires — it's metadata for dashboards and exports, not an alert trigger.
- **`groups` field conflicts with `tags`**: Groups are for logical organization (roll-up views), tags are for filtering. Don't use them interchangeably. A service can have both.

## Lessons From the Iterative Ship (v0.10.0)

Concrete corrections and refinements observed while shipping this feature as one of many cron iterations:

- **`apply_dependency_impact` does NOT require topological scheduling**: The naive instinct is to reorder `run_all_checks_with_thresholds` to put dependencies first, "so the impact pass has fresh statuses." It doesn't need to — `asyncio.gather()` returns the fully-populated result list, and `apply_dependency_impact` then reads statuses from that list in one synchronous pass. Adding a `topological_sort()` call to the scheduler is dead complexity. The only thing ordering affects is the visual order of `print_status_line` output during the run. Don't optimize what the post-pass already handles correctly.
- **`groups` CLI: three modes, not four**: A natural design surface is `--default` (roll-up table), `--graph` (topological), `--json` (machine), and `--service NAME` (single-service detail). In practice the third physical mode is `--group NAME` for group filtering, not service detail. Service-detail belongs in `pulseboard status --service` (or the upcoming `pulseboard show` command) because the *use case* is different: "filter the roll-up table" is a roster query, "show one service in full" is a deep-dive query. Conflating them produces a CLI option that does both poorly.
- **Rich Table arity is checked at render time, not construction time**: When a Table has 4 columns and you call `table.add_row(a, b, c, d, e)` with 5 values, Rich does NOT raise at construction — it raises later when rendering, often from a `console.print(table)` that looks fine in isolation but explodes inside a Click command. The fix: one logical group per physical row, with `table.add_section()` as a separator between groups. This keeps each row's column-count matching the table's column-count by construction.
- **`description="..."` ordering matters for Click help text, but the help-test reads `result.output` literally**: When writing CLI tests against `--help`, the test reads `result.output` from a `CliRunner()` invocation and asserts substrings. The substring for the option must match exactly — including whether the long form is written as `--graph` or `--graph `. A trailing space in the assertion (`"--graph "`) silently fails every time. Use `assert "--graph" in result.output` and rely on Click's automatic spacing, OR inspect `result.output` once with `print(repr(result.output))` to find the exact format.
- **`build_groups_table` with "two physical rows per group" renders cleanly but reads terribly**: I first wrote it with a header row + counts/members row + visual separator row. It rendered fine, but the row count (3 × N groups) made pagination and screen-scraping impossible. The cleaner pattern: ONE row per group (group name | status emoji | counts string | member list), with `table.add_section()` between groups. Same information density, half the rows, and a stable index for any downstream tooling that maps group → row.
- **The "feature already built but unintegrated" pattern is a cron-iteration goldmine**: When the iteration starts, check `git log --oneline -20` and `git diff --stat HEAD~5` to see what shipped. Then `grep -n "from .groups import" pulseboard/*.py` to see which functions are imported-but-unused. A mature-but-incomplete project often has full modules sitting idle (`pulseboard.groups` was 318 lines with no tests and no CLI exposure at v0.9.0). Each such orphan is a complete, shippable vertical slice: write the CLI command, add the test file, wire the runtime integration, bump version. The pattern recurs at every iteration on a long-running project this age.
- **Watch for stray duplicate files at well-known paths**: When modules get moved from `groups.py` → `pulseboard/groups.py`, the old file often lingers as a tracked ghost — visible in `git ls-files`, not imported anywhere, still contributing to the line count. Each iteration should `ls -la` the project root and `grep -n "from groups import\|import groups"` to spot these. Remove with `git rm` (not `rm`) so the deletion is staged for the next commit. This session burned ~5 minutes discovering that `groups.py` was a real tracked file predating the package move.
- **`list_services_in_group` for `--group NAME` filtering, not `build_group_summaries(services_with_only_that_group)`**: When the user filters to one group, the natural instinct is to construct a fake "all-services-just-this-group" view and run the same roll-up. Cleaner: filter the service list to group members first, then call the existing `build_group_summaries()`. The output is identical, but the test surface stays simple (one helper, one purpose) and the JSON output's `filter` field cleanly states which group was requested.

## Verification Recipie

After shipping this kind of feature, verify in three places:

1. **Module tests**: `pytest tests/test_groups.py -v` — all pass, including the CLI tests for every flag and the worst-case dependency impact edge cases.
2. **Full suite**: `pytest tests/ -v` — no regressions; counts should INCREASE by the number of new tests, not stay flat (a flat count means the new tests silently didn't run).
3. **Real CLI**: `python -m pulseboard.cli groups --help` shows the new flags; `python -m pulseboard.cli groups -c /tmp/test-config.yaml --graph` against a real config file shows the topological output. The two together catch: import errors in the new command, missing Click option declarations, typos in help text, and missing runtime wiring of the helper.

A feature is shipped when all three checks pass and one `git log -1` shows a clean commit.
