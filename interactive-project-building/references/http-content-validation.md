# HTTP Body Content Validation — Technique Guide

Captured from PulseBoard v0.4.0 (2026-07-09), built during the
`interactive-project-building` hourly improvement loop. Recipe for
adding body-level assertions (substring, regex, JSON path) on top
of any HTTP checker.

## The Problem

A 200 OK doesn't mean "OK". Modern APIs love returning:

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"status": "degraded", "indicator": "minor", ...}
```

Naive HTTP monitoring reports the service as healthy. You want to
catch the case where the status code lies.

## The Design

Four composable checks, all optional, all enabled by setting the
corresponding field on the service config:

| Field                  | Type   | Meaning                                           |
|------------------------|--------|---------------------------------------------------|
| `body_contains`        | string | Substring that must appear in the body            |
| `body_not_contains`    | string | Substring that must NOT appear (e.g. "outage")    |
| `body_regex`           | string | Regex that must match somewhere in the body       |
| `json_path`            | string | Dot path into a JSON body (`data.status`)         |
| `json_path_expected`   | string | If set, the resolved value must equal this literal |

## Status Semantics

The trick is the **UP → DEGRADED** downgrade:

| HTTP status | All checks pass | Any check fails |
|-------------|-----------------|-----------------|
| 2xx (expected) | UP          | **DEGRADED**    |
| 5xx            | DOWN        | DOWN            |
| timeout/error  | DOWN        | DOWN            |

Body validation is purely additive: a hard DOWN never gets upgraded,
but a soft UP can be downgraded to DEGRADED when the body indicates
a problem. This is what makes "200 OK with `{"status": "down"}`"
correctly alertable.

## Architecture: Keep Validation Standalone

The validation logic should be testable **without httpx**. Put it
in its own module with a pure function:

```python
# pulseboard/content_check.py
def validate_body(
    service: ServiceConfig, body: str, content_type: str | None = None
) -> ValidationReport:
    """Run all configured checks. Pure function, no I/O."""
```

Then in the HTTP checker, after a successful response:

```python
body_text = resp.text
if has_content_checks(service) and body_text:
    report = validate_body(service, body_text, resp.headers.get("content-type"))
    details["content_checks"] = report.checks
    if not report.passed and status == Status.UP:
        status = Status.DEGRADED
        error = "; ".join(report.failures)
```

This gives you:

- **Unit tests** for `validate_body` that don't touch the network
- **Integration tests** that mock `httpx.AsyncClient.get` and verify
  the full downgrade behavior end-to-end
- **A CLI command** (`pulseboard validate`) that filters to HTTP
  services with content checks and runs them, reusing the same
  dispatcher

## JSON Path Resolution: Keep It Simple

You can pull in `jsonpath-ng` or `jsonpath-python` for full
JSONPath spec support, but for 90% of monitoring use cases a tiny
dot-path resolver is enough:

```python
def _resolve_json_path(body: str, path: str) -> Any:
    try:
        data = json.loads(body)
    except (ValueError, json.JSONDecodeError):
        return _MISSING
    cur = data
    for segment in path.split("."):
        if isinstance(cur, dict):
            if segment not in cur: return _MISSING
            cur = cur[segment]
        elif isinstance(cur, list):
            try: idx = int(segment)
            except ValueError: return _MISSING
            if idx < 0 or idx >= len(cur): return _MISSING
            cur = cur[idx]
        else:
            return _MISSING
    return cur
```

Supports `status.indicator`, `data.0.name`, `errors.2.message`,
etc. — covers `$.foo.bar` style cases without a dependency.

**Comparison rule for `json_path_expected`**: coerce both sides to
strings so users can write `json_path_expected: "200"` and match a
JSON int `200`. Booleans and None get compared as their string
forms (`"true"`, `"false"`, `"null"`).

## Sentinel vs None for "Missing"

When the path doesn't resolve, return a sentinel object, not `None` —
because `None` is also a *valid* resolved value (a JSON `null`):

```python
_MISSING = object()

def _resolve_json_path(body: str, path: str) -> Any:
    ...
    if segment not in cur:
        return _MISSING   # path doesn't resolve
    ...
```

Then `value is _MISSING` is the "path not found" check. The
validation logic then knows:

- `value is _MISSING` → path failed
- `value is None` → path resolved to JSON null (legit result)
- `value == "anything"` → path resolved to a string

## Record Per-Check Outcomes

For dashboards and history, each check should record its own outcome
in `CheckResult.details["content_checks"]`:

```python
checks.append({
    "check": "json_path",
    "path": "status.indicator",
    "passed": False,
    "value": "major",
    "expected": "none",
    "value_matches_expected": False,
    "error": "value 'major' does not match expected 'none'",
})
```

This lets a future dashboard render "1/3 passed" without
re-running the validation, and lets users see *why* a check failed
in `pulseboard status` or the rich table.

## Regex Errors Are First-Class

Don't silently let a bad regex crash the checker. Catch
`re.error` and record it as a check failure with the actual error:

```python
try:
    pattern = re.compile(service.body_regex)
except re.error as e:
    checks.append({
        "check": "body_regex",
        "expected": service.body_regex,
        "passed": False,
        "error": f"invalid regex: {e}",
    })
    failures.append(f"invalid regex {service.body_regex!r}: {e}")
else:
    ...
```

Otherwise one typo in config takes down the whole monitor.

## Testing Strategy

### Unit tests (no I/O)

For each check type, cover:
- Pass case
- Fail case
- Edge cases (empty body, non-JSON body for json_path, missing key,
  out-of-bounds list index, navigation into a scalar)
- Invalid regex / invalid match mode (config validation can also
  catch some of these at load time)
- Coercion (`json_path_expected: 200` in YAML → `"200"` string)
- Case sensitivity (substring is intentionally case-sensitive)
- `has_content_checks()` correctly distinguishes "no checks set"
  from "checks set but all None/empty"

### Integration tests (httpx mocked)

Mock `httpx.AsyncClient.get` with `AsyncMock(return_value=resp)` where
`resp` is a `MagicMock` with `status_code`, `text`, `headers`, `url`:

```python
def _mock_response(self, status_code: int, body: str) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = body
    resp.headers = {"content-type": "application/json"}
    resp.url = httpx.URL("https://example.com/api")
    return resp

async def _run() -> CheckResult:
    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=resp)):
        return await check_http(svc)
```

Verify:
- Passing body check → status stays UP
- Failing body check on 200 → status DOWNGRADES to DEGRADED, with
  the failure recorded in `details["content_checks"]`
- 5xx → stays DOWN, but body checks are still recorded for
  diagnostic value

### The "What to Assert" Pitfall

When integration-testing the checker, **assert what the user-visible
contract guarantees, not what internal `details` dict keys get
populated**. If you write a test like:

```python
# WRONG — over-constrains internal behavior
assert "content_checks" not in result.details
```

…and the implementation correctly records `content_checks` for
diagnostic value even on 5xx, the test fails for a *good* reason:
the implementation is more useful than the test expects. Fix the
test, not the implementation.

The contract is: **the `status` field reflects the right outcome,
the `error` field explains what happened**. Internal details dict
shape is implementation freedom.

## CLI Surface

Add a focused command that filters to only services with content
checks:

```python
@cli.command()
@click.option("--config", "-c", type=click.Path())
@click.option("--json", "as_json", is_flag=True)
def validate(config, as_json):
    services = parse_services(load_config(config))
    http_with_checks = [
        s for s in services
        if s.service_type == ServiceType.HTTP and has_content_checks(s)
    ]
    ...
```

This is much more useful than a flag on `check` because:

- It's fast to run on a tight loop ("are my health endpoints still
  healthy?")
- It exits 1 when any validation fails — scriptable for cron
- The `--json` flag makes it composable with other tools

## Zero New Dependencies

`re` and `json` are stdlib. Don't pull in `jsonpath-ng` unless you
actually need full JSONPath spec support (recursive descent,
filters, wildcards). For monitoring use cases — resolve one path,
compare to one literal — a 20-line dot-path resolver is right-sized.

## Smoke Test Against Real APIs

```python
import asyncio
from pulseboard.monitor import check_http
from pulseboard.models import ServiceConfig, ServiceType

svc = ServiceConfig(
    name="GitHub Status",
    url="https://www.githubstatus.com/api/v2/status.json",
    service_type=ServiceType.HTTP,
    json_path="status.indicator",
    json_path_expected="none",
)
result = asyncio.run(check_http(svc))
print(f"{result.status.value}: {result.error}")
# Expect: up: None  (when GitHub is healthy)
# Expect: degraded: "json_path 'status.indicator' check failed"  (when there's an incident)
```

This is a much better canary than uptime alone — GitHub's status
page can return 200 OK while reporting `indicator: "major"`, and
your monitor will catch it.