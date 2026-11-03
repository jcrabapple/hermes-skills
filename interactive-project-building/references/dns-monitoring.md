# DNS Monitoring with dnspython — Pitfalls and Patterns

## Core Gotcha: Record Type Conversion

```python
# WRONG — dns.rdatatype.RdataType() only accepts ints, not strings
rdtype = dns.rdatatype.RdataType("A")  # raises TypeError

# RIGHT — use from_text()
rdtype = dns.rdatatype.from_text("A")  # returns dns.rdatatype.A (int enum)
rdtype = dns.rdatatype.from_text("cname")  # case-insensitive
```

The `RdataType` enum inherits from `int`. Its `__new__` path checks `isinstance(value, int)` and raises `TypeError` for strings. The `_missing_` hook that normally handles string lookups delegates to `_check_value` which also rejects non-ints. Always use `from_text()` for string→enum conversion.

## Core Gotcha: dns.name.Name Is Not a String

`dns.resolver.resolve()` returns rdata objects where hostname fields are `dns.name.Name` instances, not Python strings. These objects:

- **Have no `.rstrip()`** — calling `rdata.exchange.rstrip('.')` raises `AttributeError`
- **Render as `foo.example.com.`** (trailing dot) via `str()` 
- **Must be converted before string operations**

Affected record types and fields:

| Record Type | Field | Object Type |
|-------------|-------|-------------|
| MX | `rdata.exchange` | `dns.name.Name` |
| NS | `rdata.target` | `dns.name.Name` |
| CNAME | `rdata.target` | `dns.name.Name` |
| PTR | `rdata.target` | `dns.name.Name` |
| SRV | `rdata.target` | `dns.name.Name` |

**Pattern**: Always wrap in `str()` before string methods:
```python
str(rdata.exchange).rstrip('.')  # ✓ correct
rdata.exchange.rstrip('.')      # ✗ AttributeError
```

## TXT Record Handling

TXT records come in byte chunks via `rdata.strings` (a tuple of `bytes`). Join and decode:
```python
text = "".join(s.decode("utf-8", "replace") for s in rdata.strings)
```

## CAA Record Handling

CAA tag and value are `bytes`, not strings:
```python
f"{rdata.flags} {rdata.tag.decode()} {rdata.value.decode()}"
```

## PTR Queries Need Reverse Name Construction

PTR queries require a reverse-lookup name (`x.x.x.x.in-addr.arpa`), not an IP address:
```python
import dns.reversename
name = str(dns.reversename.from_address("1.2.3.4"))
# → "3.2.1.4.in-addr.arpa"
```

## Async Pattern

DNS resolution is blocking I/O. Wrap in `asyncio.to_thread()`:
```python
answers = await asyncio.to_thread(_query_blocking, name, rdtype, server, timeout)
```

## Testing Strategy

### Real resolver tests (integration)
- Test A, AAAA, MX record resolution against live DNS
- For expected-answer tests, query the actual IP first, then use it as expected
  (hardcoded IPs for public services change frequently)
- Use a `pytest.fixture(autouse=True)` that checks `socket.gethostbyname()` works
  and skips if no DNS is available

### Mocked tests (unit)
- Patch `pulseboard.dns_check._query_blocking` for deterministic failures
- Test: `dns.resolver.Timeout`, `dns.resolver.NoAnswer`, `dns.resolver.NoNameservers`,
  `dns.resolver.NXDOMAIN`, generic `Exception`
- Test all match modes with mock return values

### MagicMock for rdata objects
When mocking rdata for record types with `dns.name.Name` fields:
```python
rdata = MagicMock()
rdata.rdtype = dns.rdatatype.MX
rdata.preference = 10
rdata.exchange = MagicMock()
rdata.exchange.__str__ = lambda self: "mail.example.com."
# str(rdata.exchange) now returns "mail.example.com."
# and str(rdata.exchange).rstrip('.') returns "mail.example.com"
```

## Answer Matching Modes

| Mode | Full Match | Partial Match | Result |
|------|-----------|---------------|--------|
| `any` | ≥1 expected in answers | same as full | UP if full, else DOWN |
| `any` | 0 expected in answers | — | DOWN |
| `all` | all expected ⊆ answers | some expected ∈ answers | UP if full, else DOWN |
| `exact` | answers set == expected set | — | UP if full, else DOWN |

Degraded status only occurs when `mode == "any"` and `partial_match` is True
(meaning at least one expected answer appeared, but not all expected were tested —
this is by design: "any" is the loosest mode, so a partial hit means "something
is working but not everything we checked for").

## Dependencies

Add `dnspython>=2.6` to `pyproject.toml` dependencies. It has no transitive deps.
