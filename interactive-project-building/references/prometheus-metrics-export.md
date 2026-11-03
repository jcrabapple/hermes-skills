# Prometheus text-format exporter pattern

Building a Prometheus metrics endpoint from stdlib (no `prometheus_client`
dependency). Useful when you want to expose application state — uptime
monitor, queue depth, custom counters — to an existing Prometheus
scrape pipeline without adding a heavyweight client library.

## When to use this

- You have a Python project that already stores state in SQLite or memory
- You want Prometheus to scrape it (node_exporter textfile collector,
  Prometheus directly, VictoriaMetrics, Mimir, etc.)
- You don't want a `prometheus_client` dependency
- You're adding this as a new feature to an existing iterative project
  (the pattern is small, self-contained, and ships in one cron iteration)

## Architecture

Two modes, both from a single `MetricsExporter` dataclass:

```
MetricsExporter(storage, hours=24)
  .render() -> str            # the full text payload
  .write_textfile(path)       # atomic write to .prom file
serve_metrics(exporter, host, port)   # stdlib ThreadingHTTPServer
```

Textfile mode is the safest default — it works with any existing
Prometheus pipeline that already uses node_exporter. HTTP mode is for
when you want to expose `/metrics` directly without the node_exporter
hop.

## Format spec compliance essentials

The Prometheus text exposition format is stable since 2014 and is plain
text. The hard parts are:

1. **Label escaping**: `\` → `\\`, `"` → `\"`, `\n` → `\n`. Apply to both
   label values and HELP text.
2. **Alphabetical label order**: Not strictly required by the spec but
   makes diffs and tests deterministic. Sort labels in the renderer.
3. **HELP / TYPE preamble dedup**: A given metric family gets one HELP
   line and one TYPE line, even if it has hundreds of label
   combinations. Track which families have been seen in the renderer.
4. **Bool as 0/1**: `True` is an `int` subclass in Python; explicitly
   handle bool before the int/float branch.
5. **Atomic write**: `.tmp` + `Path.replace()` so a scrape never sees a
   half-written file.

Minimal `MetricSample` + `render_samples` skeleton:

```python
@dataclass
class MetricSample:
    name: str
    value: float
    labels: Mapping[str, str] = field(default_factory=dict)
    help_text: str | None = None
    metric_type: str | None = None  # "gauge" / "counter"

    def render(self) -> str:
        lines = []
        if self.help_text is not None:
            lines.append(f"# HELP {self.name} {_esc(self.help_text)}")
        if self.metric_type is not None:
            lines.append(f"# TYPE {self.name} {self.metric_type}")
        labels = self._format_labels(self.labels)  # PASS self.labels EXPLICITLY
        lines.append(f"{self.name}{labels} {_val(self.value)}")
        return "\n".join(lines)

def render_samples(samples):
    buf = StringIO()
    seen = set()
    for s in samples:
        if s.name not in seen:
            if s.help_text: buf.write(f"# HELP {s.name} {_esc(s.help_text)}\n")
            if s.metric_type: buf.write(f"# TYPE {s.name} {s.metric_type}\n")
            seen.add(s.name)
        buf.write(f"{s.name}{s._format_labels(s.labels)} {_val(s.value)}\n")
    return buf.getvalue()
```

## Metric families that work for an uptime monitor

A typical per-service set:

| Family | Type | Notes |
|---|---|---|
| `pulseboard_up` | gauge | 1 if latest check is UP, else 0 |
| `pulseboard_status` | gauge | numeric encoding: up=1, degraded=2, down=3, unknown=4 |
| `pulseboard_status_code` | gauge | HTTP status code, 0 if not applicable |
| `pulseboard_latency_seconds` | gauge | Most recent check latency in seconds |
| `pulseboard_last_check_timestamp_seconds` | gauge | Unix timestamp |
| `pulseboard_checks_total` | counter | Lifetime check count |
| `pulseboard_incidents_total` | counter | Lifetime incident count |
| `pulseboard_uptime_ratio` | gauge | 0.0-1.0 (decimal fraction, NOT percent) |
| `pulseboard_avg_latency_ms` | gauge | Mean latency in ms |
| `pulseboard_p95_latency_ms` / `p99_latency_ms` | gauge | Percentile latencies |
| `pulseboard_open_incidents` | gauge | Currently-open incident count |

Plus exporter self-metrics:
- `pulseboard_scrape_duration_seconds` — how long the render took (catches exporter regressions)
- `pulseboard_services_exported` — number of services in this export

Labels: every service-labeled metric carries `{service="name", type="http|tcp|dns|ssl|unknown"}`. The `type` label is best-effort — read it from the configured `ServiceConfig` when available, fall back to `last_result.details["service_type"]`, then `unknown`.

## Pitfalls

### `_format_labels(labels=None)` silently drops data

If your static helper is `def _format_labels(labels=None)`, then
`self._format_labels()` (no args) hits the default and returns `""`.
Result: every rendered metric has zero labels, no error, just silent
loss