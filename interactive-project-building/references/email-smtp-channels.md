# Email / SMTP Notification Channels

Captured from PulseBoard v0.8.0 (2026-07-09). Recipe for adding
SMTP email as a notification backend to the
`interactive-project-building` notification-channel pattern.
Email is a special case because **it's not HTTP** — that distinction
matters more than any specific email feature, and several of the
techniques below generalize to any non-HTTP backend (syslog, MQTT,
SMS via Twilio, etc.).

## When Email Is the Right Choice

- The team has an existing email-on-call workflow you can't replace
- Compliance/audit requires an email archive of incidents
- Some users can't install Slack/Discord/Telegram but have email
- You need a "blast radius" channel that survives Slack outages

If none of those apply, stick with the HTTP backends
([notification-channels.md](notification-channels.md)) — they're
simpler, faster, and don't require a working SMTP relay.

## The Architecture Difference: Blocking I/O Offload

HTTP backends are async-friendly (httpx + asyncio). SMTP is
**intrinsically synchronous** — `smtplib.SMTP.send_message()` blocks
on TCP, STARTTLS, AUTH, and the DATA command. A slow relay
(60+ second AUTH timeout, a corporate mail server behind a VPN)
will stall the dispatcher's `asyncio.gather` indefinitely.

The fix: wrap the blocking call in `asyncio.to_thread`:

```python
import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import format_datetime

SMTP_TIMEOUT_SECONDS = 10.0
DEFAULT_SMTP_PORT = 587  # IANA submission port; STARTTLS-friendly

def _smtp_send(channel, message, smtp_class=None):
    """Blocking SMTP send. Run from a worker thread."""
    if smtp_class is None:
        smtp_class = smtplib.SMTP
    port = channel.smtp_port or DEFAULT_SMTP_PORT
    with smtp_class(channel.smtp_host, port, timeout=SMTP_TIMEOUT_SECONDS) as smtp:
        smtp.ehlo()
        if channel.smtp_use_tls:
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
        if channel.smtp_username:
            smtp.login(channel.smtp_username, channel.smtp_password or "")
        smtp.send_message(message)

async def _send_email(channel, alert):
    message = render_email_payload(alert, channel)
    try:
        await asyncio.to_thread(_smtp_send, channel, message)
        # 250 isn't literally returned, but "no exception" = accepted.
        return ChannelSendResult(channel=channel, success=True,
                                 status_code=250, error=None)
    except Exception as e:
        return ChannelSendResult(channel=channel, success=False,
                                 status_code=None,
                                 error=f"{type(e).__name__}: {e}")
```

`asyncio.to_thread` (Python 3.9+) is the modern equivalent of
`loop.run_in_executor(None, ...)`. The `smtp_class` parameter is a
test hook (see "Default-Argument Monkeypatching Trap" below).

## Pure-Renderer Pattern: Build an EmailMessage, Not a Dict

Unlike HTTP backends (where the payload is always a JSON dict that
goes in the POST body), the SMTP backend consumes an
`email.message.EmailMessage` — a full RFC 5322 message with headers,
a text part, and an HTML alternative. The renderer takes the
**channel** too (for From/To/Subject/prefix), which is different
from the HTTP renderers that only see the alert.

```python
def render_email_payload(alert, channel):
    title = _alert_title(alert)
    description = _alert_description(alert)
    assert channel.smtp_from_addr  # validate() guarantees this
    assert channel.smtp_to_addrs

    prefix = channel.smtp_subject_prefix or "[PulseBoard]"
    msg = EmailMessage()
    msg["Subject"] = f"{prefix} {title}"
    msg["From"] = channel.smtp_from_addr
    msg["To"] = ", ".join(channel.smtp_to_addrs)
    msg["Date"] = format_datetime(alert.timestamp)  # some MTAs reject without
    msg["X-PulseBoard-Alert"] = alert.alert_type
    msg["X-PulseBoard-Service"] = alert.service_name

    # Plain text first -- clients prefer text/plain when present.
    msg.set_content("\n".join([title, "", description, "", "-- PulseBoard"]))

    # HTML alternative. Color the heading using the same palette as
    # Slack/Discord embeds. ALWAYS escape -- a service name like
    # "<script>alert(1)</script>" is a real XSS vector for HTML
    # email clients.
    def _esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    color = f"#{STATUS_COLOR[alert.result.status]:06X}"
    html = (
        f'<!DOCTYPE html><html><body style="font-family:sans-serif">'
        f'<h2 style="color:{color}">{_esc(title)}</h2>'
        f'<pre style="white-space:pre-wrap;background:#f8f9fa;'
        f'padding:12px;border-radius:6px">{_esc(description)}</pre>'
        f'<p style="color:#7f8c8d;font-size:12px">— PulseBoard</p>'
        f"</body></html>"
    )
    msg.add_alternative(html, subtype="html")
    return msg
```

**Always escape user-supplied content in HTML emails.** Gmail,
Outlook, and Apple Mail all render HTML, and a malicious service
name (`<img src=x onerror=...>`) is a genuine XSS vector if you
splice it raw into a `<h2>`.

## Config: List Fields, Not Strings

`smtp_to_addrs` is the most error-prone field because YAML lets
you write a bare string and Python's `list()` will silently
turn it into a list of characters:

```yaml
# WRONG -- YAML accepts this, Python list() turns it into ['c','@','d','.','c','o','m']
- name: bad
  type: email
  smtp_from_addr: alerts@example.com
  smtp_to_addrs: c@d.com   # <-- string, not list
```

`from_config` must reject this explicitly:

```python
to_addrs_raw = entry.get("smtp_to_addrs")
if to_addrs_raw is not None and (
    not isinstance(to_addrs_raw, list)
    or not all(isinstance(x, str) for x in to_addrs_raw)
):
    raise ValueError(
        f"smtp_to_addrs must be a list of strings (got "
        f"{type(to_addrs_raw).__name__})"
    )
```

Same pattern applies to any list-typed config field
(`alert_channels`, `tags`, `dns_expected`, etc.). Don't trust
`list(value)` to enforce shape.

## Validation: Per-Channel-Type Required Fields

Each email field has different requirements than the HTTP backends.
Validate at config-load time so a missing `smtp_host` doesn't
surface as an obscure DNS error on the first alert:

```python
# In NotificationChannel.validate()
elif self.channel_type == ChannelType.EMAIL:
    if not self.smtp_host:
        raise ValueError(f"... requires 'smtp_host'")
    if self.smtp_port is not None and not (1 <= int(self.smtp_port) <= 65535):
        raise ValueError(f"... smtp_port must be 1-65535")
    if not self.smtp_from_addr:
        raise ValueError(f"... requires 'smtp_from_addr'")
    if not self.smtp_to_addrs:
        raise ValueError(f"... requires at least one entry in 'smtp_to_addrs'")
```

The port range check (1-65535) catches typos like `smtp_port: 5870`
or `smtp_port: -1` that would otherwise surface as cryptic
`OverflowError` deep in the smtplib call.

## Default-Argument Monkeypatching Trap

**The #1 SMTP-test gotcha.** This will burn 5-10 minutes of
debugging if you don't know about it.

```python
# WRONG -- default arg is bound at function definition time
def _smtp_send(channel, message, smtp_class: type = smtplib.SMTP):
    with smtp_class(channel.smtp_host, channel.smtp_port) as smtp:
        ...

# Then in tests:
monkeypatch.setattr("pulseboard.module.smtplib.SMTP", _FakeSMTP)
# _smtp_send still calls the original smtplib.SMTP because the
# default arg captured it BEFORE monkeypatch ran.
```

The fix: use `None` as the default and resolve at call time:

```python
# RIGHT -- resolved at call time, so monkeypatch works
def _smtp_send(channel, message, smtp_class: type | None = None):
    if smtp_class is None:
        smtp_class = smtplib.SMTP
    with smtp_class(channel.smtp_host, channel.smtp_port) as smtp:
        ...
```

This is the same gotcha as the `httpx.AsyncClient` recursion trap
in [notification-channels.md](notification-channels.md#mocking-httpx-asyncclient-in-tests)
— any time you pass a class as a default argument for the purpose
of test injection, the class gets frozen at import time and your
test patches never reach the production code path.

## Testing SMTP Without a Network

Build a fake `smtplib.SMTP` class that records every interaction.
It needs to support the context-manager protocol (`__enter__`/
`__exit__`) because `_smtp_send` uses `with smtp_class(...) as smtp:`.

```python
class _FakeSMTP:
    instances: list = []

    def __init__(self, host, port, timeout=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.ehlo_calls = 0
        self.starttls_called = False
        self.tls_context = None
        self.login_args = None
        self.sent_message = None
        self.quit_called = False
        _FakeSMTP.instances.append(self)  # append LAST (after attrs set)

    def __enter__(self): return self
    def __exit__(self, *a): self.quit_called = True; return None

    def ehlo(self): self.ehlo_calls += 1; return (250, b"OK")
    def starttls(self, context=None):
        self.starttls_called = True
        self.tls_context = context
        return (220, b"Ready")
    def login(self, user, password):
        self.login_args = (user, password)
        return (235, b"OK")
    def send_message(self, msg):
        # serialize the way smtplib would: flattened str
        self.sent_message = msg.as_string()

@pytest.fixture
def fake_smtp(monkeypatch):
    _FakeSMTP.instances = []
    monkeypatch.setattr("pulseboard.module.smtplib.SMTP", _FakeSMTP)
    return _FakeSMTP
```

Test categories (mirror the HTTP tests, but for the SMTP-specific
behaviors):

| Test                           | What it asserts                                       |
|--------------------------------|-------------------------------------------------------|
| Host/port passed correctly     | `_FakeSMTP.instances[0].host == "smtp.example.com"`   |
| Default port (587) used        | No `smtp_port` → `_FakeSMTP.instances[0].port == 587` |
| STARTTLS by default            | `starttls_called == True`, `ehlo_calls == 2`          |
| STARTTLS off when disabled    | `starttls_called == False`, `ehlo_calls == 1`         |
| Login called when username set | `login_args == ("user", "pass")`                      |
| Login skipped when no user     | `login_args is None`                                  |
| Quit called (context exit)     | `quit_called == True`                                 |
| Message content                | Parsed back via `email.message_from_string`           |
| Auth failure surfaces          | `SMTPAuthenticationError` → `success=False`           |
| Connection refused surfaces    | `OSError` in constructor → `success=False`            |

### Test Fixtures Don't Cross Files

A common mistake: write a `_Recorder` / `MockTransport` helper in
`test_notifications.py` and try to use it in `test_email.py` via
parameter name. **Fixtures defined in one test file aren't
available in another** — only fixtures in `conftest.py` are shared.
Either:
- Move the shared fixture to `conftest.py`
- Define a local copy in the new test file (cheap, ~10 lines)
- Build the mock inline in the test that needs it

For SMTP, defining a local `_FakeSMTP` in `test_email.py` is the
right call — it's only ~30 lines and the independence keeps the
test files readable.

### Asserting on Parsed Email, Not Raw Bytes

The serialized message is a string with weird line endings and
quoted-printable-encoded headers. Don't grep the raw string —
parse it back through `email.message_from_string`:

```python
from email import message_from_string
from email.utils import getaddresses

def test_to_header_lists_all_recipients(self):
    msg = render_email_payload(alert, channel_with_3_recipients)
    parsed = message_from_string(msg.as_string())
    addrs = [a for _, a in getaddresses([parsed["To"]])]
    assert addrs == ["a@x.com", "b@y.com", "c@z.com"]
```

`getaddresses` handles the "Name <addr>, addr2" forms that
real-world `To:` headers produce. Asserting on substring
membership in the raw serialized form breaks the moment you
add a long address that gets folded.

### Disambiguating Auth Failures From Other Errors

If your fake SMTP raises in `login()`, you have to actually
*configure* auth on the test channel (`smtp_username` set), or
your sender skips login and never sees the error. The test
fixture's `username`/`password` params make this easy:

```python
def test_auth_failure_surfaces(self, monkeypatch):
    class _ExplodingSMTP:
        def login(self, *a):
            raise smtplib.SMTPAuthenticationError(535, b"auth failed")
        # ... other methods
    monkeypatch.setattr("pulseboard.module.smtplib.SMTP", _ExplodingSMTP)

    # IMPORTANT: username must be set, otherwise login() is skipped
    ch = _email_channel(username="alerts", password="wrong")
    results = dispatcher.dispatch_sync(alert)
    assert results[0].success is False
    assert "SMTPAuthenticationError" in results[0].error
```

## Status Code Reporting: 250 is the Universal "OK"

SMTP doesn't return a numeric status code to the sender — the
absence of an exception is the signal that the server accepted
the message (a 250-equivalent). For consistency with the HTTP
backends (which report `resp.status_code`), the email sender
hardcodes `status_code=250` on success and `status_code=None`
on failure. This makes the `notify-test` CLI output uniform:

```
Channel        Type     Status   HTTP    Detail
ops-slack      slack    OK       200
oncall-email   email    OK       250
oncall-email2  email    FAIL     -       SMTPSenderRefused: (530, ...)
```

## Choosing a `from_addr` Strategy

- **Send-as-the-user**: Set `from_addr` to the alerting mailbox
  (`alerts@yourdomain.com`). The user gets bounce notifications
  if delivery fails. Best for low-volume alerts.
- **Send-as-a-shared-mailbox**: Set `from_addr` to a no-reply
  address and have the SMTP relay rewrite it. Bounces go to a
  monitored mailbox. Best for high-volume / multi-recipient.
- **Use SMTP AUTH as the from_addr**: For Gmail and most
  consumer relays, the `from_addr` MUST match the authenticated
  user or the relay rejects the message. Set
  `smtp_username == smtp_from_addr`.

## Quick Sanity Check (No Network)

Before running the full SMTP dialogue in tests, just verify the
config parses and validates:

```python
from pulseboard.notifications import NotificationDispatcher
d = NotificationDispatcher.from_config([{
    "name": "ops",
    "type": "email",
    "smtp_host": "smtp.gmail.com",
    "smtp_from_addr": "alerts@gmail.com",
    "smtp_to_addrs": ["oncall@example.com"],
}])
assert d.channels[0].channel_type.value == "email"
assert d.channels[0].smtp_use_tls is True  # default
assert d.channels[0].smtp_port is None  # default -> 587 at send time
```

And a live-network smoke test (only when the user provides
real credentials):

```python
# This actually attempts to connect. Only run with real creds.
d = NotificationDispatcher.from_config([{
    "name": "live",
    "type": "email",
    "smtp_host": "smtp.gmail.com",
    "smtp_username": "alerts@gmail.com",
    "smtp_password": os.environ["GMAIL_APP_PASSWORD"],
    "smtp_from_addr": "alerts@gmail.com",
    "smtp_to_addrs": ["oncall@example.com"],
}])
results = d.dispatch_sync(test_alert)
# Expecting success=False with auth-required error if creds missing
# Expecting success=True with status_code=250 if creds valid
```

## When Email Sits Alongside HTTP Channels

The dispatcher already supports mixed backends — `notify-test`
fans out to all configured channels in parallel via
`asyncio.gather`. The integration test pattern is the same as
for Slack+Discord:

```python
def test_dispatch_fans_out_to_email_and_http(self, fake_smtp, monkeypatch):
    """Email + Slack firing concurrently should each see a real send."""
    import httpx as _httpx
    http_requests = []
    def _handler(request):
        http_requests.append(request)
        return _httpx.Response(200, json={"ok": True})
    _orig_async = _httpx.AsyncClient
    def _factory(*a, **kw):
        if "transport" in kw:
            return _orig_async(*a, **kw)
        return _orig_async(*a, transport=_httpx.MockTransport(_handler), **kw)
    monkeypatch.setattr("pulseboard.module.httpx.AsyncClient", _factory)

    slack = NotificationChannel(name="slack", channel_type=ChannelType.SLACK,
                                webhook_url="https://hooks.slack.com/x")
    email = _email_channel(name="email")
    d = NotificationDispatcher(channels=[slack, email])
    results = d.dispatch_sync(test_alert)
    assert all(r.success for r in results)
    assert len(http_requests) == 1
    assert len(_FakeSMTP.instances) == 1
    assert "GitHub" in _FakeSMTP.instances[0].sent_message
```

The SMTP sender runs in a thread, the Slack sender runs in the
event loop, and `asyncio.gather` returns once both finish. The
thread pool is bounded by `asyncio.to_thread`'s default (the
loop's `_default_executor`, 8 threads on a typical Linux box) —
plenty for a handful of channels.

## Reference

- [notification-channels.md](notification-channels.md) — HTTP
  backends (Slack, Discord, Telegram, generic webhook) plus the
  status-color palette, dispatcher architecture, and the
  `httpx.AsyncClient` recursion trap
- Python `email.message` docs — multipart construction
- Python `smtplib` docs — `SMTP.starttls`, `SMTP.login`,
  `SMTP.send_message`
