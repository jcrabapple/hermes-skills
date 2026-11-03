---
description: Use when a FeedEcho feed fetch dies where curl succeeds.
name: alpn-edge-proxy-drop
---

# Feed fetch failure: edge proxies that drop ALPN-advertising TLS clients (v1.62.2)

Sibling failure class to the datacenter-IP 403/429 block (`feed-source-403-datacenter-block.md`).

## Symptom

Feed fetch fails with `httpx.RemoteProtocolError: Server disconnected without sending a response`
(every attempt), while the SAME URL fetched with curl from the SAME host returns 200 and desktop
RSS readers work fine. First seen on Tumblr custom domains (binarydigit.art, ticket #6) — EchoFeed
reportedly failed on the same feed the same way.

## Root cause

Tumblr's custom-domain edge proxy accepts the TLS handshake, then closes the connection without a
response when the ClientHello advertises **ALPN `http/1.1`** — which httpcore sends unconditionally
(`httpcore/_sync/connection.py:146` calls `ssl_context.set_alpn_protocols(["http/1.1"])` at connect
time, silently overwriting any caller-set ALPN). Negotiating h2 instead gets a StreamReset
(PROTOCOL_ERROR) — the edge's HTTP/2 is broken too. Only a ClientHello with NO ALPN extension gets
served (plain HTTP/1.1). curl succeeded only because the VPS curl was built without nghttp2.

## Diagnosis recipe

Raw-socket probe (no ALPN → 200; `set_alpn_protocols(['http/1.1'])` → empty recv) isolates ALPN as
the trigger in one call. Do not chase headers: httpx's request is byte-for-byte ordinary.

## Fix (shipped v1.62.2)

`feed_parser.fetch_feed` catches `httpx.RemoteProtocolError` and retries once with
`ssrf_client(urls, no_alpn=True)`. `_ssl_context()` builds the no-ALPN variant by **reassigning
`ctx.__class__`** on the httpx context to a subclass whose `set_alpn_protocols` is a no-op — full
parity of verify flags, trust store, and SSL_CERT_FILE/DIR handling. SSRF pinning + redirect-hop
validation are fully re-applied on the retry (fresh client). Do NOT reconstruct a second context
with `ssl.PROTOCOL_TLS_CLIENT`: you lose `VERIFY_X509_PARTIAL_CHAIN|VERIFY_X509_STRICT` and
trust_env CA overrides (review-gate HIGH).

No-ALPN is safe generally: Cloudflare, nginx, and GitHub edges all default to HTTP/1.1 when the
extension is absent. The MED accepted tradeoff: the broad catch retries on mid-stream disconnects
too (double-fetch of redirect hops) — acceptable for feed GETs.

Tests: `tests/test_no_alpn_retry.py` (retry semantics + `_ssl_context` parity).
