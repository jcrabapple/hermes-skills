# Latency & Error-Rate Threshold Monitoring (SLO downgrades)

A reusable pattern for adding per-service SLO thresholds to any uptime/health-monitoring project: downgrade a service based on **how well** it's responding, not just whether it returned at all.

When to use: the existing checker only reports UP/DOWN, but you also want to surface "slow but not broken" (latency threshold) and "flaky but mostly working" (error-rate threshold over a rolling window).

## The four-field shape

Two independent checks, each with warning and critical levels:

| Field | Type | Effect |
|-------|------|--------|
| `latency_warning_ms` | float | latency ≥ this → UP downgrade to DEGRADED |
| `latency_critical_ms` | float | latency ≥ this → UP downgrade to DOWN |
| `error_rate_window` | int | rolling window size (default 50) |
| `error_rate_warning_pct` | 0-100 | failures-in-window ≥ this → DEGRADED |
| `error_rate_critical_pct` | 0-100 | failures-in-window ≥ this → DOWN |

## The non-upgrade rule

**A DOWN result from the underlying check is never upgraded by a threshold.** This single rule keeps the math sane: thresholds only ever make things worse, never better. Tests should assert this explicitly.

## Module shape

Put threshold evaluation in its own module with a pure function — no I/O, no httpx, no DB:

```python
# pulseboard/thresholds.py
@dataclass
class ThresholdOutcome:
    status: Status
    reasons: list[str]
    latency_violation: str | None  # "warning" | "critical" | None
    error_rate_violation: str | None
    error_rate_pct: float | None
    error_rate_sample_size: int

def evaluate_thresholds(
    result: CheckResult,
    service: ServiceConfig,
    history: Sequence[CheckResult] | None = None,
) -> ThresholdOutcome:
    ...
```

Two reasons for keeping it pure:
- Unit tests run without any storage or network.
- It's reusable from a CLI command (e.g. `pulseboard validate`), from the `watch` loop, and from the TUI dashboard.

## Integration pattern

The cleanest wiring: a thin async wrapper in `monitor.py` that calls `run_check` then `evaluate_thresholds`, plus a `HistoryProvider` callback so the error-rate check can pull from storage without the monitor knowing about storage.

```python
HistoryProvider = Callable[[str], Iterable[CheckResult]]

async def run_check_with_thresholds(
    service: ServiceConfig,
    history_provider: HistoryProvider | None = None,
) -> CheckResult:
    result = await run_check(service)
    if not service.has_any_threshold():
        return result
    history = list(history_provider(service.name)) if history_provider else []
    outcome = evaluate_thresholds(result, service, history)
    if outcome.status != result.status:
        result.status = outcome.status
        if not result.error and outcome.reasons:
            result.error = "; ".join(outcome.reasons)
    result.details["thresholds"] = outcome.to_dict()
    return result
```

In the watch/dashboard loops, provide a closure that pulls from `Storage.get_recent(name, limit=200)`. The limit should be larger than the largest `error_rate_window` to keep all configurations covered.

## Severity merging

When both latency and error-rate fire, take the **worst** of the two violations (critical > warning > none). Use a severity rank dict, not nested if/else:

```python
_SEVERITY_RANK = {Status.UP: 0, Status.DEGRADED: 1, Status.DOWN: 2}

def _worst(a, b):
    return a if _SEVERITY_RANK[a] >= _SEVERITY_RANK[b] else b
```

This composes cleanly: combine latency violation, error-rate violation, and the original status through the same `_worst` reducer.

## Config validation at load time

Validate threshold invariants in `parse_services` with a single block that raises `ConfigError` for:
- Negative latency values
- `latency_warning_ms > latency_critical_ms`
- `error_rate_*_pct` outside 0-100
- `error_rate_warning_pct > error_rate_critical_pct`
- `error_rate_window < 1`

Don't validate at check time — fail loudly at config load so the user sees the error before the loop starts.

## Test plan

A test file (`test_thresholds.py`) should cover each axis as a class:

1. **`TestComputeErrorRate`** — empty, all up, all down, mixed, rounding
2. **`TestLatencyThresholds`** — below warning, at warning, between, at critical, above, critical-only (no warning set)
3. **`TestErrorRateThresholds`** — no history (skip), below warning, at warning, at critical, window truncation, `history=None` vs `history=[]`
4. **`TestCombined`** — DOWN never upgraded, multiple violations compose via `_worst`, DEGRADED + warning stays DEGRADED, `to_dict()` shape
5. **`TestServiceConfigHelpers`** — the convenience methods (`has_latency_thresholds`, etc.)
6. **`TestConfigThresholds`** — parsing, validation error messages
7. **`TestRunCheckWithThresholds`** — the integration wrapper, no-threshold no-op, threshold outcome attached to `details["thresholds"]`

The integration test class should monkeypatch `monitor.run_check` to return a canned `CheckResult` so the test doesn't actually touch the network.

## README section shape

Add a "## Latency & Error-Rate Thresholds" subsection right after the existing feature sections. Use a short table of fields, a YAML example, and a one-paragraph explanation of the DOWN-never-upgraded rule. Don't forget to:
- Add a feature bullet to the top Features list
- Bump the version (semver minor) and add a v0.X.Y changelog entry at the TOP of the changelog
- Tick the corresponding roadmap checkbox
