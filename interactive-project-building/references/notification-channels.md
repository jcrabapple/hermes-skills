# Notification Channels — Technique Guide

Captured from PulseBoard v0.7.0 (2026-07-09), built during the
`interactive-project-building` hourly improvement loop. Recipe for
adding multi-backend notification routing (Slack, Discord, Telegram,
generic webhook) on top of any alerting pipeline.

## The Problem

A single generic `POST https://example.com/hook` webhook works, but
real teams need:

- **Slack** — colored sidebar attachments with the service emoji
- **Discord** — embeds with status-coded colors and inline fields
- **Telegram** — bot-token chat_id pairs, Markdown formatting
- **Custom webhook** — the original payload shape, for self-hosted
  bridges / generic receivers

Each backend has a different payload schema, and a single failure in
one channel shouldn't suppress alerts to the others.

## The Design

A `NotificationChannel` dataclass carries only what each backend
needs; a `NotificationDispatcher` fans alerts out to N channels in
parallel using `asyncio.gather`. Per-service routing lets you send
"production-critical" alerts to PagerDuty (via webhook bridge) and
"everything else" to a noisy team Slack.

```yaml
# Settings (global)
settings:
  notification_channels:
    - name: ops-slack
      type: slack
      webhook_url: https://hooks.slack.com/services/T000/B000/xxx
    - name: oncall-discord
      type: discord
      webhook_url: https://discord.com/api/webhooks/xxx/yyy
    - name: ops-telegram
      type: telegram
      telegram_token: "123456:ABC-DEF"
      telegram_chat_id: "-1001234567890"

# Per-service override
services:
  - name: Production API
    url: https://api.example.com/health
    alert_channels: [ops-slack, oncall-discord]   # bypasses global list
  - name: Staging Blog
    url: https://staging.example.com
    # no alert_channels -> uses every configured channel
```

## Status Semantics: Reuse the Canonical Palette

Don't duplicate the status → color mapping across every backend. Put
it in `models.py` once as a `dict[Status, int]` (0xRRGGBB), then have
each renderer format it for its target (Slack wants `#RRGGBB` hex
strings, Discord wants the raw int, Telegram wants an emoji).

```python
# pulseboard/models.py
STATUS_COLOR = {
    Status.UP: 0x2ECC71,        # green
    Status.DOWN: 0xE74C3C,      # red
    Status.DEGRADED: 0xF1C40F,  # amber
    Status.UNKNOWN: 0x95A5A6,   # grey
}

STATUS_EMOJI = {
    Status.UP: "🟢",
    Status.DOWN: "🔴",
    Status.DEGRADED: "🟡",
    Status.UNKNOWN: "⚪",
}
```

Each renderer picks the format it needs:

| Backend  | Color format   | Example             |
|----------|----------------|---------------------|
| Slack    | `"#RRGGBB"`    | `"#E74C3C"`         |
| Discord  | int            | `0xE74C3C` (= 15158332) |
| Telegram | emoji prefix   | `🔴`                |

## Architecture: Pure Renderers + Thin Senders

Split the dispatcher into two layers so the renderers are unit-testable
without any I/O:

```python
# pulseboard/notifications.py

# 1. Pure renderers -- no httpx, no async
def render_slack_payload(alert: Alert) -> dict[str, Any]: ...
def render_discord_payload(alert: Alert) -> dict[str, Any]: ...
def render_telegram_payload(alert: Alert) -> dict[str, Any]: ...
def render_webhook_payload(alert: Alert) -> dict[str, Any]: ...

# 2. Thin async senders -- httpx, timeouts, error capture
async def _send_slack(channel, alert) -> ChannelSendResult: ...
async def _send_discord(channel, alert) -> ChannelSendResult: ...
async def _send_telegram(channel, alert) -> ChannelSendResult: ...
async def _send_webhook(channel, alert) -> ChannelSendResult: ...

# 3. Dispatcher -- picks channels, fans out in parallel
class NotificationDispatcher:
    async def dispatch(self, alert, service=None) -> list[ChannelSendResult]:
        targets = self.resolve_channels(service)
        return await asyncio.gather(
            *(_SENDERS[ch.channel_type](ch, alert) for ch in targets)
        )
```

This shape gives you:

- **Unit tests** for every renderer (assert shape of the dict, no
  network)
- **Mockable senders** — patch `httpx.AsyncClient` to route through
  `MockTransport` and assert what URL/body each backend receives
- **Integration tests** that go end-to-end through the dispatcher

## Per-Service Routing: Resolve At Dispatch Time

Don't store resolved channels on the service at config-load time.
Resolve them per-alert so that channel changes take effect without a
restart:

```python
def resolve_channels(self, service):
    channels = []
    if service is not None and service.alert_channels:
        for name in service.alert_channels:
            if name in self._by_name:
                channels.append(self._by_name[name])
            # else: silently skip -- bad config shouldn't crash the loop
    else:
        channels = list(self.channels)
    return channels
```

**Silently skipping unknown channel names is the right call** — the
watcher loop runs forever; a typo in `alert_channels: ["opp-slack"]`
should not crash it. Surface the issue via a one-time warning at
config-load time, or via a "ghost channels" stat in `notify-list`.

## Backwards Compatibility With Legacy `alert_webhook`

If your project already has a per-service `alert_webhook: <url>`
field, don't break it. Synthesize an ad-hoc webhook channel inside
`resolve_channels`:

```python
if service is not None and service.alert_webhook:
    already_has_webhook = any(
        c.channel_type == ChannelType.WEBHOOK
        and c.webhook_url == service.alert_webhook
        for c in channels
    )
    if not already_has_webhook:
        channels.append(
            NotificationChannel(
                name=f"{service.name}:alert_webhook",
                channel_type=ChannelType.WEBHOOK,
                webhook_url=service.alert_webhook,
            )
        )
```

The duplicate-prevention check (`already_has_webhook`) matters — if a
service both lists `alert_webhook: <url>` AND has a matching channel
in `notification_channels:`, you don't want to fire twice.

## Validation At Config-Load Time

Each channel type has different required fields. Catch missing/wrong
fields at parse time so the user gets a clean error instead of a
runtime POST failure on the first alert:

```python
# In NotificationChannel.validate()
if self.channel_type in (ChannelType.SLACK, ChannelType.DISCORD, ChannelType.WEBHOOK):
    if not self.webhook_url:
        raise ValueError(f"... requires 'webhook_url'")
    if not self.webhook_url.startswith(("http://", "https://")):
        raise ValueError(f"... webhook_url must start with http:// or https://")
elif self.channel_type == ChannelType.TELEGRAM:
    if not self.telegram_token:
        raise ValueError(f"... requires 'telegram_token'")
    if not self.telegram_chat_id:
        raise ValueError(f"... requires 'telegram_chat_id'")
```

Call this from `NotificationDispatcher.from_config()` so the
error surfaces during `parse_services()` / `load_config()`.

## Telegram Special Cases

Telegram's Bot API differs from webhook-style backends:

1. **URL is constructed, not configured** — `f"https://api.telegram.org/bot{token}/sendMessage"`
2. **`chat_id` is a query parameter, not a body field** — pass via
   `httpx.post(url, params={"chat_id": chat_id}, json=payload)`. If
   you put it in the JSON body, Telegram returns 400.
3. **`ok: false` in a 200 response is a failure** — Telegram returns
   HTTP 200 with `{"ok": false, "description": "chat not found"}`
   for chat-level errors. Check both:
   ```python
   if not ok:
       err = resp.text[:200]
   else:
       try:
           body = resp.json()
           if isinstance(body, dict) and body.get("ok") is False:
               err = body.get("description", "telegram ok=false")
               ok = False
       except Exception:
           pass
   ```

## Result Reporting: Always Capture The Channel Name

The dispatcher returns a list of `ChannelSendResult` so the CLI can
show "ops-slack: OK 200, oncall-discord: FAIL 404". To keep the
senders simple, the result dataclass carries a reference to the
`NotificationChannel` itself, not just a name string:

```python
class ChannelSendResult:
    __slots__ = ("channel", "success", "status_code", "error")

    def __init__(self, channel, success, status_code=None, error=None):
        self.channel = channel    # full NotificationChannel -- has name + type
        self.success = success
        ...
```

Then `r.to_dict()` produces:
```python
{"channel": "ops-slack", "type": "slack", "success": True, "status_code": 200, "error": None}
```

This is much nicer for debugging than threading the channel name
through every layer via payload-internal sentinel keys.

## CLI Surface: `notify-test` + `notify-list`

Two focused commands beat one flag-stuffed command:

```bash
# Show what's configured (with webhook URLs masked)
pulseboard notify-list
pulseboard notify-list --json

# Send a synthetic DOWN alert through every channel (or one)
pulseboard notify-test
pulseboard notify-test --channel ops-slack
pulseboard notify-test --json
pulseboard notify-test --service "My Test"   # custom service name in alert
```

`notify-test` is huge for setup — without it, users have to either
wait for an actual outage or write their own curl command to verify
their webhook URLs. The command should:

- Build a synthetic `Alert` with `Status.DOWN`
- Send to every channel (or `--channel NAME`)
- Render a rich table with per-channel success/failure + HTTP code
- Exit non-zero if any channel failed (scriptable for cron)
- Print webhook URLs masked in `notify-list` so secrets don't leak
  into shell scrollback

## Mocking httpx AsyncClient In Tests

Use `httpx.MockTransport` for tests — no `respx` dependency needed
(it may not be installed in the test venv). The trap: **if the
factory function you install via monkeypatch re-resolves
`httpx.AsyncClient` from the patched module, it recurses infinitely**:

```python
# WRONG -- infinite recursion
def factory(*a, **kw):
    return httpx.AsyncClient(*a, transport=httpx.MockTransport(handler), **kw)
monkeypatch.setattr("pulseboard.notifications.httpx.AsyncClient", factory)

# CORRECT -- capture the real class in a closure first
import httpx as _httpx
_orig = _httpx.AsyncClient
def factory(*a, **kw):
    if "transport" in kw:
        return _orig(*a, **kw)
    return _orig(*a, transport=httpx.MockTransport(handler), **kw)
monkeypatch.setattr("pulseboard.notifications.httpx.AsyncClient", factory)
```

The `_orig` closure variable holds the real class so when the factory
calls back into `httpx.AsyncClient`, it hits the real one, not
itself.

## Testing Strategy

### Unit (no I/O)

For each renderer:
- Required keys present (`attachments` for Slack, `embeds` for
  Discord, `parse_mode` for Telegram)
- Color/emoji matches status
- Status code field appears when `result.status_code` is set,
  absent when None
- Webhook renderer produces the same keys as the legacy
  `alert_webhook` payload (regression-proof)

For `NotificationChannel.validate()`:
- Each channel type's required-field error
- Webhook URL scheme check (`http://` or `https://`)
- Telegram token + chat_id both required

For `NotificationDispatcher.resolve_channels()`:
- No service → all channels
- Service with `alert_channels: [...]` → only those (that exist)
- Unknown channel name → silently skipped
- Legacy `alert_webhook` → synthesized as a webhook channel
- Legacy webhook not duplicated when already in channel list

### Integration (httpx mocked)

For each backend, assert what URL and body gets POSTed:
- Slack: POST to webhook URL with `attachments[0].color` matching
  status hex
- Discord: POST with `embeds[0].color` matching status int, and
  inline `Status code` field when status_code is set
- Telegram: POST to `api.telegram.org/bot{TOKEN}/sendMessage` with
  `?chat_id=` query param and Markdown body

For failure handling:
- HTTP 4xx/5xx → `success=False`, `status_code` preserved
- Network error (`httpx.ConnectError`) → `success=False`,
  `status_code=None`, error string contains exception class name
- Telegram `{"ok": false, "description": "..."}` → `success=False`,
  error contains the description

## Smoke Test Against Real Services

```python
import asyncio
from pulseboard.notifications import (
    NotificationDispatcher, render_slack_payload,
)
from pulseboard.alerting import Alert, AlertType
from pulseboard.models import CheckResult, Status, NotificationChannel, ChannelType
from datetime import datetime, timezone

result = CheckResult(
    service_name="GitHub",
    timestamp=datetime.now(timezone.utc),
    status=Status.DOWN,
    latency_ms=150,
    status_code=500,
    error="HTTP 500",
)
alert = Alert(
    service_name="GitHub",
    alert_type=AlertType.DOWN,
    result=result,
    message="🔴 GitHub went DOWN: HTTP 500",
)

# Render-only smoke test (no network)
import json
print(json.dumps(render_slack_payload(alert), indent=2))

# End-to-end smoke test (DO set a real webhook URL!)
dispatcher = NotificationDispatcher([
    NotificationChannel(
        name="ops",
        channel_type=ChannelType.SLACK,
        webhook_url="https://hooks.slack.com/services/REAL/URL",
    ),
])
results = dispatcher.dispatch_sync(alert)
for r in results:
    print(r.to_dict())
```

## Bumping Version & Documenting

When this lands as a release:

1. Bump `pyproject.toml` version (`v0.6.0` → `v0.7.0`, semver minor
   since it adds a new feature)
2. Add `### v0.7.0 — Notification Channels (DATE)` to the changelog
   in README, with bullet list of what landed
3. Add a "Notification Channels" section to README with:
   - Field table (channel types, required fields)
   - YAML example showing settings + per-service override
   - Quick-start for each backend (how to get a webhook URL)
4. Update the Commands table with `notify-test` and `notify-list`
5. Tick the roadmap checkbox for "Notification channels"

## Picking Up Partial Work From the Prior Cron Session

A common situation: the previous run started a feature, wrote some
code, then exited without committing. The working tree has modified
tracked files plus new untracked files. Triage protocol:

1. `git status` and `git diff --stat HEAD` — see exactly what changed.
2. `pytest tests/ -v` — see what passes vs. fails. Note new untracked
   test files; the previous run may have started them but not run them.
3. Read every diff before doing anything. Understand the intent.
4. Decide: (a) finish and commit, (b) revert and restart, (c) keep
   the working bits, drop the broken ones.

For notification channels specifically, the prior session wrote
`pulseboard/notifications.py` (414 lines) plus 23 unit tests for the
renderers and `NotificationChannel.validate()`. But the `mock_async`
fixture (built around `httpx.MockTransport`) had **no tests using it**
— every existing test exercised pure functions, not the actual async
dispatch. The fix:

- Add a `TestDispatcherRouting` class covering
  `NotificationDispatcher.from_config` and `resolve_channels`
  (no I/O, fast)
- Add a `TestDispatch` class with `dispatch_sync` calls that route
  through the `mock_async` fixture; assert URL, body, status code,
  and failure-mode capture

This pattern generalizes: **if a test file has helpers / fixtures
that no test actually exercises, the feature has a coverage hole
shaped exactly like that helper**. The 30-second audit is to grep
the test file for the helper's name and confirm at least one usage.

Two more debugging lessons from picking up the partial work:

- **Verify dataclass field names before writing fixtures.** The first
  fixture used `ServiceConfig(..., check_type="http")` — the real
  field is `service_type`. `grep "class ServiceConfig" models.py` to
  confirm before constructing.
- **Be flexible on URL-path assertions when the path includes user
  data.** A Telegram token like `"123:abc"` produces
  `/bot123:abc/sendMessage` (no URL-encoding of `:`), so asserting
  `path.endswith("/boteabc/sendMessage")` is wrong even when the
  behavior is correct. Assert on the bounded parts instead
  (`startswith("/bot")` and `endswith("/sendMessage")`).