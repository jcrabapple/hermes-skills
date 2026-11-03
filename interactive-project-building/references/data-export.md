# Data Export (CSV/JSON) — Technique Guide

Captured from PulseBoard v0.5.0 (2026-07-09), built during the
`interactive-project-building` hourly improvement loop. Recipe for
adding CSV/JSON history export to any tool with SQLite storage.

## Architecture

Three layers, each independently testable:

```
pulseboard/export.py   # Pure serialization (no I/O beyond Path writes)
pulseboard/storage.py  # get_history() query with filters
pulseboard/cli.py      # export CLI command wiring
```

### Layer 1: Storage Query (`get_history`)

Add a flexible query method with optional filters:

```python
def get_history(
    self,
    service_name: str | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    order: str = "asc",
) -> list[CheckResult]:
```

Build WHERE clauses dynamically from non-None params. SQLite does
**lexicographic comparison** on ISO 8601 timestamps, which works
correctly as long as you store `+00:00` consistently. Test with
explicit expected row counts and timestamps, not just `>= N`:

```python
# GOOD — tests the actual filter logic
rows = storage.get_history(since=cutoff)
assert len(rows) == 2
assert {(r.service_name, r.timestamp) for r in rows} == {("a", ...), ("b", ...)}
```

### Layer 2: Export Module (`export.py`)

Composable, no-I/O helpers:

```python
to_rows(results: Iterable[CheckResult | dict]) -> list[dict]
to_csv(results: Iterable[...]) -> str
to_json(results: Iterable[...], indent=2) -> str
write_export(results, path, fmt) -> int       # file
write_export_stream(results, stream, fmt) -> int  # stdout
infer_format(path) -> str  # "csv" or "json" from extension
```

#### Accept Both CheckResult and dict

`to_rows` should handle both raw objects and already-flattened dicts.
This prevents the **double-conversion bug** when helpers compose:

```python
def to_rows(results):
    for item in results:
        if isinstance(item, CheckResult):
            out.append(item.to_export_row())
        elif isinstance(item, dict):
            out.append(item)
        else:
            raise TypeError(...)
```

Without this, `write_export` calls `to_rows` then `to_json` calls
`to_rows` again — the second call tries `.to_export_row()` on dicts
and crashes.

#### CSV Design

- **Stable column order**: tuple of field names, used in `csv.DictWriter`.
- **`extrasaction="ignore"`**: prevents KeyError if rows have extra keys.
- **Null → empty string**: `None` serializes as `""` in CSV, not `"None"`.
  `csv.DictWriter` handles this automatically.
- **Quoting**: `csv.QUOTE_MINIMAL` (default) handles commas and quotes
  in error messages correctly.

#### JSON Design

Wrap records in an envelope:

```json
{
  "exported_at": "2026-07-09T15:30:00+00:00",
  "count": 42,
  "records": [...]
}
```

- File output: compact (`indent=None`) to keep files small.
- Stdout output: pretty (`indent=2`) for human inspection.
- `ensure_ascii=False` preserves Unicode/emoji in error messages.

### Layer 3: CLI Command

```python
@cli.command()
@click.option("--output", "-o")  # file path
@click.option("--format", "fmt")  # csv|json, overrides extension
@click.option("--service", "-s")  # filter by name
@click.option("--hours")          # relative time window
@click.option("--from", "since_iso")  # absolute start
@click.option("--to", "until_iso")    # absolute end
@click.option("--limit")              # caps + switches to desc order
def export(...):
```

**Default behavior**: CSV to stdout (pipe-friendly for `column`, `awk`,
`grep`, redirects). When `--output` is given, format inferred from
extension unless `--format` overrides.

**`--limit` implies desc**: When the user asks for "the last 100", they
mean most recent first. Automatically set `order="desc"` when limit is
active, then slice.

**`sys.stdout` for streaming**: Use `write_export_stream(results, sys.stdout, fmt)`
for the stdout path — no intermediate string needed, works with piping.

## Pitfalls

### Double-conversion on already-flattened data

If `write_export` pre-converts to rows, then `to_json` converts again,
it calls `.to_export_row()` on dicts. Fix: `to_rows` accepts both types
(see above).

### SQLite timestamp comparison is lexicographic

ISO 8601 with consistent timezone (`+00:00`) sorts correctly as strings.
But if some rows have `Z` and others `+00:00`, the comparison breaks.
Always store as `datetime.isoformat()` with `timezone.utc` — Python
produces `+00:00` not `Z`.

### Click `--from` / `--to` need ISO parsing

These are freeform strings to Click. Parse them with
`datetime.fromisoformat(since_iso)` in the handler, not in Click's
type system (which would reject non-standard formats).

### Test fixture: CliRunner + temp DB

Build a fixture that creates a temp config pointing at a temp DB,
populates it with a few rows, and yields the config path. Close the
storage explicitly to avoid SQLite locking:

```python
@pytest.fixture
def config_with_db(tmp_path, monkeypatch):
    cfg = tmp_path / "config.yaml"
    cfg.write_text(f"settings:\n  db_path: {tmp_path}/test.db\nservices: []\n")
    storage = Storage(tmp_path / "test.db")
    storage.store(CheckResult("svc", datetime.now(tz=timezone.utc), Status.UP, 42))
    storage.close()  # IMPORTANT: close before CLI opens it
    yield cfg
```

## Testing Strategy

1. **Unit tests** for `to_rows`, `to_csv`, `to_json` (no DB, no CLI)
2. **Storage tests** for `get_history` with all filter combos
3. **File tests** for `write_export` (tmp_path, both formats)
4. **Stream tests** for `write_export_stream` (StringIO)
5. **CLI tests** for `export` command (CliRunner + seeded DB)
6. **Edge cases**: empty history, service filter returning nothing,
   invalid format, commas in error fields, Unicode, null status_code

44 tests total, all passing. Zero new dependencies.
