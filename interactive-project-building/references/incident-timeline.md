# Incident Timeline — Durable State-Change History

A pattern for recording *events* (state transitions) rather than *checks* (individual data points) in a long-running monitor. Every UP→non-UP transition opens a row, every non-UP→UP closes it, and the CLI lets you query the resulting timeline with filters and aggregates.

This is the pattern that powered PulseBoard's `pulseboard incidents` command (v0.9.0). The general shape applies to any system where you want a durable, queryable history of "when things broke and when they got fixed" — uptime monitoring, deployment health, error budgets, queue backlogs, etc.

## Why a separate table from `checks`

The `checks` table has one row per probe — high cardinality, append-only, useful for percentile stats and uptime percentages. But for *outage analysis* you need rows that represent **spans**, not points. Without an `incidents` table:

- You can't easily say "show me every outage longer than 5 minutes last week"
- You can't compute MTTR without re-walking the full check history every time
- A long-running outage shows up as N consecutive DOWN rows instead of one event

The fix: a parallel `incidents` table that the live loops populate as state changes happen, plus a `reconstruct_incidents()` function that can rebuild the same timeline from raw check history if the table is missing or stale (e.g. fresh import, DB rebuild, pre-feature history).

## Schema

```sql
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    from_status TEXT NOT NULL,
    to_status TEXT NOT NULL,
    peak_status TEXT,            -- worst severity seen during the incident
    error TEXT,                  -- sample error from the first failing check
    UNIQUE(service_name, started_at)   -- makes re-recording a no-op
);

CREATE INDEX IF NOT EXISTS idx_incidents_service_started
    ON incidents(service_name, started_at DESC);

CREATE INDEX IF NOT EXISTS idx_incidents_open
    ON incidents(service_name) WHERE ended_at IS NULL;  -- partial index
```

Three things worth calling out:

1. **`UNIQUE(service_name, started_at)`** is the idempotency anchor. If the watcher restarts mid-outage and replays the same alert, the second insert silently fails and the existing row's id is returned. No application-level dedup needed.
2. **`ended_at IS NULL`** distinguishes open (still broken) from closed (recovered) incidents in a single column, no extra boolean.
3. **Partial index on `(service_name) WHERE ended_at IS NULL`** makes the "what's still broken right now" query an O(few-open-incidents) lookup, not an O(history) scan. SQLite supports partial indexes; PostgreSQL does too.

## The transition-only recording rule

**Do not** open a new incident on every failing check. Open one only on the *transition* from UP to a non-UP state. Same for closing: close the open incident only on the transition from non-UP back to UP. Stays-in-non-UP is a no-op.

```python
# Core rule, expressed as a state machine
def _record_state_change(storage, prev, result):
    if result.status in (Status.DOWN, Status.DEGRADED):
        # Open a new incident only on UP→non-UP
        if prev in (None, Status.UP, Status.UNKNOWN):
            storage.record_incident(
                service_name=result.service_name,
                started_at=result.timestamp,
                ended_at=None,
                from_status=prev or Status.UP,
                to_status=result.status,
                error=result.error,
                peak_status=result.status,
            )
    elif result.status == Status.UP and prev in (Status.DOWN, Status.DEGRADED):
        # Close on non-UP→UP
        storage.close_open_incident(
            service_name=result.service_name,
            ended_at=result.timestamp,
            peak_status=prev,
        )
    # else: same-state check, no-op
```

Why this matters:
- **Idempotency comes for free**: a re-recorded UP→DOWN gets caught by the `prev` check, not the UNIQUE constraint.
- **DEGRADED↔DOWN flapping stays one incident**: a service that goes DEGRADED → DOWN → DEGRADED → UP is one incident, not three.
- **UNKNOWN is not an outage**: an UNKNOWN status (no data — DNS timeout, no response, etc.) should not open an incident on its own. Treat it like UP for incident-tracking purposes; it gets its own row in `checks` for stats.

## Exposing `previous_status` on the alert manager

The `AlertManager` already tracks the last seen status in `_previous_status` but only exposes it via `evaluate()` (which also mutates state). Add a read-only accessor so the recorder can know the from-state *before* the alert manager advances:

```python
def previous_status(self, service_name: str) -> Status | None:
    """Return the last status observed for a service (or None)."""
    return self._previous_status.get(service_name)
```

Then in the watcher loop:

```python
for r in results:
    prev = alerter.previous_status(r.service_name)   # BEFORE evaluate()
    alert = alerter.evaluate(r)
    if alert:
        notifier.dispatch_sync(alert, svc)
    _record_state_change(storage, prev, r)           # durable record
```

The recorder runs *regardless of whether an alert fires* — alerts are in-memory state, incident rows are durable state, and they should not be coupled (alert suppression shouldn't silently lose the incident log).

## Peak-severity tracking

When a long incident starts as DEGRADED and then escalates to DOWN, you want the row to record "this got bad" not "this stayed medium". Track the worst severity in `peak_status`:

```python
def _status_severity(s: Status) -> int:
    return {Status.UP: 0, Status.UNKNOWN: 0, Status.DEGRADED: 1, Status.DOWN: 2}.get(s, 0)

# During reconstruction, while iterating an in-flight incident:
if _status_severity(r.status) > _status_severity(current.peak_status or r.status):
    current.peak_status = r.status
```

Update the `peak_status` on every check that goes more-severe than the current peak. Same for `error` — prefer the longer/more-descriptive string from later samples (the original error might be "timeout" and the eventual cause might be "500 Internal Server Error: database connection refused").

## Reconstructing from history (the self-healing path)

`reconstruct_incidents()` walks raw check history and produces the same `Incident` objects the live recorder would have written. Two purposes:

1. **Fresh import** — user has a `checks` table from before the feature shipped; we can backfill incidents in one pass.
2. **Post-mortem analysis** — fix bugs in the recorder, then rebuild affected windows without touching live data.

The function accepts results in any order, sorts them, walks pairs:

```python
def reconstruct_incidents(results, check_ids=None, *, reference_now=None):
    chronological = sorted(results, key=lambda r: r.timestamp)
    incidents = []
    current = None

    for r in chronological:
        if r.status in (Status.UP, Status.UNKNOWN):
            if current is not None:
                current.ended_at = r.timestamp
                incidents.append(current)
                current = None
            continue

        if current is None:
            current = Incident(...)  # new incident
        else:
            # Already in outage — update peak
            if _status_severity(r.status) > _status_severity(current.peak_status):
                current.peak_status = r.status

    # Trailing outage handling
    if current is not None:
        current.ended_at = None  # default: leave open
        incidents.append(current)

    return incidents
```

The `reference_now` knob is the contract: when set, the trailing outage is *closed* (zero-duration, "we know the window ended"); when not set, the trailing outage is *open* ("the service may still be down — we don't have a closing event"). For historical queries, you want closed; for live dashboards, you want open.

## Format helpers (the human layer)

`format_duration(seconds)` is the small but high-leverage piece:

```python
def format_duration(seconds):
    if seconds is None: return "—"
    s = int(seconds)
    days, s = divmod(s, 86400)
    hours, s = divmod(s, 3600)
    minutes, secs = divmod(s, 60)
    if days:   return f"{days}d {hours}h"
    if hours:  return f"{hours}h {minutes}m"
    if minutes: return f"{minutes}m {secs}s"
    return f"{secs}s"
```

`45s` / `2m 5s` / `1h 2m` / `1d 1h`. Don't roll your own — the unit-rounding is a small thing that's easy to get subtly wrong (off-by-one minutes, zero-handling for sub-second values).

For *open* incidents, compute the duration at display time (`now - started_at`) and append a marker like `●` so the user can see "this one is still happening":

```python
if inc.is_open:
    live = (now - inc.started_at).total_seconds()
    duration_str = format_duration(live) + " [yellow]●[/yellow]"
else:
    duration_str = format_duration(inc.duration_seconds)
```

## The CLI: rich table + JSON + summary

Three modes, switched by flags:

- **Default**: Rich table with the timeline (Started / Service / Severity / Duration / Error).
- **`--summary`**: aggregate stats — total, open, closed, down, degraded, total downtime, average duration, longest. Suitable for piping into a pager or weekly digest.
- **`--json`**: both the incident list AND the summary block, so a downstream dashboard can pull MTTR without re-implementing the math.

Filters that prove useful in practice:

| Flag          | Purpose                                       |
|---------------|-----------------------------------------------|
| `--service`   | Focus on one service                          |
| `--hours N`   | Last N hours (alias for `--from now-Nh`)      |
| `--from`/`--to` | ISO timestamp range                          |
| `--type`      | `down` / `degraded` / `all` (peak severity)   |
| `--open`      | Only currently-broken services                |
| `--limit`     | Cap row count after filtering                 |

The `--open` filter is the killer feature: it powers "what's still on fire right now" without any extra logic — it's just `WHERE ended_at IS NULL` (and that partial index we added).

## Testing checklist

For any incident-timeline feature, the tests should cover:

- **Reconstruction**: empty history, all-UP, single down→up, multiple incidents, peak-severity mid-incident, peak-error selection, DEGRADED↔DOWN flapping treated as one incident, UNKNOWN doesn't open, unsorted input is sorted, mismatched check_ids raises, open-with-reference-now vs open-without.
- **Storage**: record-and-query round trip, idempotency via UNIQUE, close-open-incident happy path, close-with-no-open is a 0-row no-op, get_incidents filters (service / since / until / types / open_only / limit / order), prune_incidents respects the cutoff, schema migration creates the table on a fresh DB.
- **AlertManager.previous_status**: returns None initially, returns last observed, integration with storage shows exactly N rows for an N-incident sequence.
- **Format helper**: None, sub-second, seconds, minutes+seconds, hours+minutes, days+hours, negative clamped to 0.
- **Summarize**: empty list, mixed open/closed, all-DOWN, all-DEGRADED.
- **CLI**: help text, no data (human + JSON), with data (human + JSON + summary), each filter individually, missing config returns exit 1.

The CLI tests use `click.testing.CliRunner` against a `tmp_path` config — see the parent skill's "Smoke-test CLI commands" pitfall for the pattern.

## Wiring it into the existing loops

Two callsites, both identical: `watch` and `dashboard`. In each, after the alert-evaluation loop, add:

```python
for r in results:
    prev = alerter.previous_status(r.service_name)
    alert = alerter.evaluate(r)
    if alert:
        notifier.dispatch_sync(alert, svc)
    _record_state_change(storage, prev, r)
```

Same code, copy-pasted between the two loops. Don't try to factor it out — the loops diverge in their post-check behavior (sleep + live, vs `Live.update`) and a shared helper will grow conditionals that hurt readability.

## What this isn't

- **Not a replacement for `checks`**: incidents are *spans*, checks are *points*. Keep both.
- **Not a real-time pub/sub feed**: if you need that, layer a WebSocket or SSE endpoint on top; the table is the source of truth, the feed is a derived view.
- **Not a replacement for proper error tracking** (Sentry, Honeycomb). PulseBoard tracks "the service is down"; those tools track "this specific request failed because of X". Different layers.
