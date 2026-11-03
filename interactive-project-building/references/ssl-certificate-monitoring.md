# SSL/TLS Certificate Monitoring — Technique Guide

Captured from PulseBoard v0.2.0 (2026-07-09), built during the
`interactive-project-building` hourly improvement loop. This is the
"how I'd do it again" recipe for adding SSL certificate expiry checks
to any monitoring/checker project.

## The Problem

You want to inspect TLS certificates for expiry, issuer, and subject —
without necessarily validating trust. Classic case: uptime monitor that
warns when a cert is expiring soon.

## The Trap

```python
ctx = ssl.create_default_context()
ctx.verify_mode = ssl.CERT_NONE   # we don't care about chain trust
with ctx.wrap_socket(sock, server_hostname=host) as tls:
    cert = tls.getpeercert()       # returns {} when CERT_NONE
```

Python's stdlib `getpeercert()` returns an **empty dict** whenever
`verify_mode` is `CERT_NONE`. That setting is exactly what you want
for an inspector (you don't want short-circuiting on untrusted certs),
but it kills your ability to read the cert details.

You'll burn time thinking the cert is malformed when really the dict
is empty by design.

## The Fix

Fetch the raw DER and parse it yourself:

```python
from cryptography import x509

with ctx.wrap_socket(sock, server_hostname=host) as tls:
    der_bytes = tls.getpeercert(binary_form=True)   # real bytes

cert = x509.load_der_x509_certificate(der_bytes)
not_after = cert.not_valid_after_utc                # tz-aware datetime
issuer   = cert.issuer                              # x509.Name
subject  = cert.subject
serial   = cert.serial_number
sig_alg  = cert.signature_algorithm_oid._name      # e.g. 'sha256WithRSAEncryption'
```

`cryptography` (PyCA) is a justifiable runtime dependency for any
project doing SSL inspection. It's already in many ML/web stacks
transitively, and it's the right tool for the job.

## Subject/Issuer Name Formatting

`x509.Name` is iterable, but for a readable display you want
CN-then-O fallback:

```python
def name_short(name: x509.Name) -> str:
    try:
        cn = name.get_attributes_for_oid(NameOID.COMMON_NAME)
        if cn: return cn[0].value
    except Exception: pass
    try:
        o = name.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)
        if o: return o[0].value
    except Exception: pass
    # Fallback: format all attrs
    return ", ".join(f"{a.oid._name}={a.value}" for a in name)
```

`not_valid_after_utc` (the underscore-utc variant) returns a
timezone-aware `datetime` — always prefer it over `not_valid_after`
to avoid naive-vs-aware comparison bugs.

## Status Semantics

Map expiry state to your existing Status enum:

| Days left | Status | When to alert |
|-----------|--------|---------------|
| <= 0      | DOWN   | Already expired — critical |
| <= `ssl_expiry_warning_days` (default 14) | DEGRADED | Within warning window |
| otherwise | UP     | Healthy |

Make `ssl_expiry_warning_days` a per-service config field with a
sensible default. Different services have different renewal cadences
(short-lived Let's Encrypt vs long-lived enterprise certs).

## Architecture: How to Add to a Check Dispatcher

If your project has multiple check types (HTTP, TCP, etc.), add SSL as
a new enum value:

```python
class ServiceType(str, Enum):
    HTTP = "http"
    TCP  = "tcp"
    SSL  = "ssl"
```

In the dispatcher:

```python
async def run_check(service: ServiceConfig) -> CheckResult:
    if service.service_type == ServiceType.TCP: return await check_tcp(service)
    if service.service_type == ServiceType.SSL: return await check_ssl(service)
    return await check_http(service)
```

Put the SSL checker in its own module (`ssl_check.py`) — it's enough
code (cert parsing, SNI handling, error mapping, formatting) to
deserve its own file rather than being buried in `monitor.py`.

## Testing: Local Self-Signed Cert Server Fixture

You don't want tests hitting real production certs (flaky, slow,
changing expiry dates). Spin up a local TLS server in-process that
serves a cert with a specific expiry. See `scripts/local_tls_test_server.py`
in this skill for the full reusable implementation; key points:

1. **Generate the cert in the test fixture** using `cryptography.x509`:
   `CertificateBuilder().not_valid_after(now + timedelta(days=N)).sign(...)`.
   For "already expired" tests, set **both** `not_valid_before` and
   `not_valid_after` in the past — `cryptography` rejects
   `not_valid_after < not_valid_before`.

2. **Run a TLS server in a daemon thread** with
   `ssl.SSLContext(PROTOCOL_TLS_SERVER)` + `load_cert_chain()`,
   bound to `127.0.0.1:0` (OS-assigned port).

3. **Pass `port` from the bound socket** into your service config so
   the checker hits the local server.

4. **Tear down cleanly** in `finally:` — close the socket and
   `thread.join(timeout=2)`. Otherwise pytest's process teardown can
   hang on the listener thread.

The fixture is a template — copy and adapt the dates / CN for new tests.

## CLI Surface

Expose a focused command for the new check type, not just a flag on
`check`:

```python
@cli.command()
@click.option("--config", "-c", type=click.Path())
@click.option("--days", "-d", type=int, help="Filter to certs expiring within N days")
@click.option("--json", "as_json", is_flag=True)
def certs(config, days, as_json): ...
```

Filter by `--days N` is hugely useful for cron + alerting pipelines:
"alert only when something expires in the next 30 days." Exit code 1
when any cert is degraded/down — scriptable for `set -e` chains.

## Update the README

When you ship SSL monitoring:
- Add a feature bullet in the Features list
- Add a row to the Commands table
- Show a config example with `type: ssl`
- Add a v0.X.Y changelog entry
- Mark the roadmap checkbox `[x]`

The cron agent uses the roadmap + changelog to avoid re-doing work
and to pick what's next. Keep them honest.

## Quick Smoke Test Against Real Targets

Before declaring done, run against 2-3 real domains to make sure
the parsing is right:

```bash
python -c "
import asyncio
from pulseboard.ssl_check import check_ssl
from pulseboard.models import ServiceConfig, ServiceType
for host in ('github.com', 'google.com', 'letsencrypt.org'):
    svc = ServiceConfig(name=host, url=f'https://{host}', service_type=ServiceType.SSL, timeout=10)
    r = asyncio.run(check_ssl(svc))
    print(f'{host:20s} {r.status.value:8s} {r.details[\"days_until_expiry\"]} days  issuer={r.details[\"issuer\"]}')
"
```

If those all parse cleanly with realistic days-left values, the
checker is solid.