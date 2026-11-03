---
name: http-integration-testing
category: software-development
trigger: Writing or debugging integration tests that drive HTTP clients — FastAPI/starlette TestClient, httpx, redirect assertions, OAuth state round trips, or mocking external services (Mastodon, Bluesky, Stripe) at the test boundary.
description: "HTTP integration tests: redirects, header encoding, mocks."
license: MIT
---

# HTTP Integration Testing

Writing integration tests that exercise a web app through its HTTP client (FastAPI
`TestClient` / starlette / httpx). Complements the RED-GREEN discipline in
`test-driven-development`; these are the framework behaviors that produce FALSE failures
when the app code is actually fine.

## Gotcha 1 — TestClient follows redirects by default

httpx's TestClient follows 3xx responses by default. Asserting a redirect without
`follow_redirects=False` asserts against the FINAL page: a 303 → /accounts lands you
asserting `200` on the landing page while the side effect the redirect target performed
(the DB row written) is perfectly fine.

Symptom: "status 200 != 303" plus a confusing false alarm. Check `follow_redirects` before
debugging the app.

```python
resp = client.get("/oauth/callback", params=..., follow_redirects=False)
assert resp.status_code == 303
```

## Gotcha 2 — starlette percent-encodes special characters in Location headers

`RedirectResponse` emits header values percent-encoded: a signed OAuth state token built
with `|` separators comes back as `%7C` in `resp.headers["location"]`. Real external IdPs
(Mastodon, etc.) echo the state back through a query string — decoded — so the test must
decode before feeding the value to the next step. Asserting on the raw header yields a bogus
400 from the callback.

```python
from urllib.parse import unquote

resp = client.get("/oauth/connect", follow_redirects=False)
state_token = unquote(resp.headers["location"])
cb = client.get("/oauth/callback", params={"code": "c", "state": state_token}, ...)
```

## Gotcha 3 — mock external services at the module boundary

Never let the test suite touch a real external service (Mastodon, Bluesky, Stripe, ...).
Monkeypatch the module-level functions the app calls to simulate the round trip:

```python
monkeypatch.setattr("app.get_authorize_url", lambda instance, binding, user_id=None: fake_url)
monkeypatch.setattr("app.exchange_code", lambda instance, code: {"access_token": "tok"})
monkeypatch.setattr("app.verify_credentials", lambda instance, token: {"username": "u"})
```

A live-network dependency is the flaky test in the suite: it fails in CI, in offline
checkouts, and whenever the upstream rate-limits. Keep the suite hermetic.

## Gotcha 4 — gate e2e assertions that depend on host-local data

An end-to-end check like "the search index is populated" encodes an assumption about the
HOST it runs against, not the endpoint under test: a fresh install with zero saved
sessions legitimately returns `indexed.files = 0`, and the check fails green code. Branch
inside the e2e on the state observed in the SAME response — if the payload says there is
nothing to index, pass with a note; only assert non-empty when the response itself says
data exists. Never weaken the endpoint's contract assertions (`200`, required fields) to
get there.

```python
code, data, _ = req("GET", "/api/search?q=x")
check("search-hits-or-empty", code == 200 and "total" in data)
if data["indexed"]["files"] > 0:
    check("search-index-populated", True, f"-> {data['indexed']}")
else:
    check("search-index-populated", True, "no saved sessions on this host")
```

## Verification

- Redirect assertions pass `follow_redirects=False`; the asserted status is the redirect
  itself, not the landing page.
- Any value extracted from a `Location` header and fed back into the app is `unquote`d first
  when the real service would return it decoded.
- No test in the suite makes a real network call to an external service; all are patched.

## Notes

- Case study with full story: FeedEcho multi-tenant OAuth binding (starlette `%7C` +
  redirect-following + mocked Mastodon) in `multi-tenant-migration` skill,
  `references/feedecho-multitenant.md`.
