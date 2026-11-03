---
name: web-app-security-hardening
description: Use when auditing or implementing web app backend security.
license: MIT
metadata:
  tags: security, ssrf, oauth, hmac, secret-masking, auth, backend
---

# Web Application Security Hardening

This skill provides practical implementation patterns for auditing and hardening backend web applications, APIs, and administrative interfaces.

## 1. SSRF (Server-Side Request Forgery) Prevention

When fetching user-provided URLs (e.g., RSS feeds, webhooks, avatars, API instance endpoints):

- **Scheme Validation**: Allow only `http://` and `https://`.
- **IP Range Blocking**: Block direct IP requests and resolved hostnames that point to private/reserved IP ranges:
  - IPv4: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `127.0.0.0/8`, `169.254.0.0/16`, `0.0.0.0/8`
  - IPv6: `::1/128`, `fc00::/7`, `fe80::/10`
- **DNS Resolution Check**: Perform DNS resolution *before* HTTP dispatch and check all returned IP addresses.
- **Redirect Hop Validation (CRITICAL)**: Do not rely on automated HTTP client redirect tracking (`follow_redirects=True`). Malicious servers can respond to initial public URL checks with a 302/307 redirecting to internal targets (e.g., `http://169.254.169.254/`). Use a manual redirect loop: inspect the `Location` header, resolve relative URLs, and run `validate_outbound_url()` on every single hop before fetching. Cap maximum redirects (e.g., 5).
- **Validate at USE time, not only SAVE time (TOCTOU)**: if the client library re-resolves the hostname at dial (smtplib does), save-time validation is cosmetic — a host can resolve publicly when saved and privately when dialed. Re-run the SSRF check in the dial/send path immediately before the client connects. When a protocol has NO pinned transport (SMTP), a strict port allowlist (e.g., 25/465/587/2525) plus dial-time re-validation is the pragmatic bound: residual risk shrinks to internal listeners on those ports (verified 2026-09-02, FeedEcho v1.38.0).
- **Never return raw client-library exception text from a test endpoint that takes a user-supplied host:port.** The error string is a banner/port scanner (`smtplib str(e)` tells the caller what an internal host answered). Scrub to a generic failure string and log the detail server-side.
- **Per-IP throttles on unauthenticated/self-service test endpoints need an atomic check-and-record under one lock and a hard bucket cap that FAILS CLOSED for new IPs.** A periodic sweep that only evicts *stale* buckets never bounds dict growth during an active source-IP spray.
- **`not ip.is_global` is NOT a safe SSRF allowlist complement on modern Pythons.** Empirically on Python 3.14, multicast (224.0.0.0/4, ff00::/8) and NAT64 (64:ff9b::/96) are neither private nor excluded from the public net ranges, so a naive `not is_global` regresses versus an explicit blocklist. Keep an explicit special-range blocklist (include 100.64.0.0/10 CGNAT) instead of the negation of `is_global`.
- **Client-side login to a user-supplied origin gets the same treatment in the browser.** In an SPA whose users point it at their own server (e.g. a fediverse web client), the URL-normalize step must enforce HTTPS (allow `http:` only when the page itself is served from localhost) and reject loopback/private-IP hostnames (`127.*`, `10.*`, `192.168.*`, `172.16-31.*`, `169.254.*`, `0.*`, `::1`) unless the app is running on a private origin. OAuth codes and app secrets for a user's token otherwise flow to whatever host the visitor typed, and a public SPA becomes a free intranet probe.
- **All Outbound Destinations**: Apply SSRF validation to ALL user-supplied external hostnames (e.g. Mastodon/OAuth instance URLs, webhook targets, API endpoints), not just dedicated feed/import forms.
- **Authentication on Outbound Endpoints**: Require auth on endpoints that trigger outbound network fetches (e.g., `/oauth/connect`). Keep only essential callback URLs (e.g. `/oauth/callback`) exempt.
- **Public Repo / Distribution Hygiene**: Before open-sourcing or publishing codebases, scan all source code, templates, tests, and documentation for local environment details: personal names, developer email addresses (e.g. `jason@example.com`), private home directory paths (`/home/...`, `%h/projects/...`), internal domains (`*.snakepit.us`), and internal review notes (`*-review.md`). Ensure default callback URLs and user-agent strings use generic placeholders (`example.com`, `yourusername`).
- **Delimiter Awareness**: Ensure custom exceptions (e.g. `SSRFError`) inherit cleanly or are caught distinctly from general `ValueError` where appropriate.

## 2. Cryptographic OAuth State & CSRF Protection

- **HMAC Signatures**: Secure state parameters with HMAC-SHA256 (`hmac.compare_digest`) using a secret key.
- **State Payload Structure**: Combine a random nonce, target parameters (e.g. instance URL), and the HMAC signature.
- **Delimiter Selection**: Use non-conflicting delimiters (e.g., pipe `|` instead of colon `:` when payload strings like `https://` contain colons).
- **Origin/Referer CSRF middleware must not reject `Origin: null` outright.**
  Under a page-level `Referrer-Policy: no-referrer`, browsers serialize the
  origin of even a SAME-origin form POST as the literal string `"null"`
  (WHATWG Fetch: an opaque origin serializes to "null"), so a naive
  origin-host match 403s every legitimate login. Observed 2026-09-03 on
  FeedEcho: mobile Firefox showed a BLANK page, Chrome a "403 Forbidden" —
  one server-side cause, two browser looks; the server log (`POST /login
  403`) is the ground truth, not the browser rendering. Fixes, in order of
  preference: (1) send `Referrer-Policy: strict-origin-when-cross-origin`
  (HTTP header AND `<meta>`), so same-origin posts carry a real Origin
  while cross-site traffic still leaks only origin, never path/query;
  (2) harden the check so a null Origin is accepted ONLY when Fetch
  Metadata proves the request is same-origin — `Sec-Fetch-Site:
  same-origin` is set by the browser and unforgeable from cross-site JS (a
  forger sends `cross-site`/`same-site`) — else fall back to a Referer
  host match, else FAIL CLOSED. A bare `Origin: null` with no evidence and
  no Referer stays rejected. SameSite=Lax cookies remain the primary CSRF
  defense; the Origin check is the second layer.

## 3. Secret Masking in Forms & Settings

- **Masking on Retrieval**: Mask sensitive strings (SMTP passwords, API keys) as `********` when rendering templates or JSON endpoints.
- **Preservation on Save**: When form POST requests receive the mask placeholder `********`, preserve the pre-existing secret in storage rather than overwriting it with asterisks.

## 4. Shared-Secret Authentication Middleware

- **Dual Auth Paths**: Support cookie-based authentication for browser UI flows and token headers (e.g., `X-Auth-Token`) for programmatic API calls.
- **Explicit Route Exemptions**: Maintain an explicit list of unauthenticated routes for external callbacks (OAuth callbacks, incoming webhooks), relying on cryptographic token/signature verification on those endpoints instead of session cookies.

## 4. Auth Middleware (shared token → username/password)

- **When migrating a live site from a shared token to user/password auth, treat the 'credentials unset = gate off' fallback as an exposure window.** If the new code disables the gate when either the username or the password hash is missing, and the service restarts before the hash lands in the secret store, the internet-facing site is wide open. Set both secrets FIRST, then restart; never restart in between.
- **Do not take the password in chat or set it on the user's behalf.** Provide a CLI (`<app> set-password`) that prompts twice locally and prints a hash; the user runs it and stores the hash themselves.
- **Key the signed session cookie to the password hash, not just the username.** A cookie HMAC derived from the hash makes any password change automatically invalidate every existing session — no session table or explicit revocation needed.
- **`secrets.compare_digest` requires both arguments to be the same type.** Encode both strings (`a.encode()`) before comparing; a str/bytes mix raises TypeError at login time, not lint time.
- **Never `str.format` an HTML login/template page that contains CSS.** Curly braces in `style` blocks collide with format fields (`KeyError: 'font-family'`) and only fire on the error-render path, so green happy-path tests hide it. Use `.replace()` with unique placeholders like `{error}` for each substitution point instead.
- **Test both the failure path and the legacy artifact**: assert wrong-password renders the error page (exercises the template path above), and assert a cookie minted under the OLD scheme is rejected, so a stale shared token left in a browser can't masquerade as a session.

## 5. Content Security Policy & Cross-Origin Handoffs

- **`form-action` is checked against EVERY hop of a form-triggered navigation, not just the form's own `action`.** A non-JS payment handoff is `POST /subscribe` → `303` → `checkout.stripe.com`; with `form-action 'self'` the browser cancels the redirect *after* the server has already created the checkout session, so the server logs look healthy and the app appears broken only in a browser. The violation report names the blocked URI as the same-origin form action, which makes the console look like it blames your own page — do not conclude the form is at fault. Reproduce in a real browser and confirm the POST reached the server to learn which hop was blocked.
- **When adding or tightening a CSP, enumerate every cross-origin navigation the app performs** (payment `checkout.stripe.com` / `billing.stripe.com`, customer portal, OAuth IdPs) and list them explicitly in `form-action` (plus `connect-src`/`frame-src` where the flow needs them). "The flow is a server 302, so it is exempt" is wrong for form submissions.
- **When the destination origin is USER-SUPPLIED, no fixed allowlist can cover it — scope a scheme-level allowance (`form-action 'self' https:`) to exactly the pages whose forms leave the origin, never globally.** The "connect an arbitrary OAuth/Mastodon instance" flow is the canonical case: the host is chosen by the user, so origins cannot be enumerated, and `form-action 'self'` cancels the redirect client-side with only a console error while the server logs look perfectly healthy. Widening it on every response throws away the directive's actual job (protecting credential pages), so gate the wide directive on the request path and key it to the pages that render that form — plus the route's own error render, which serves the same form. A reviewer's alternative of navigating via JS to dodge `form-action` is worse: it breaks no-JS and removes CSP from the hop entirely.
- **Verify a CSP change in a browser, not by reading the header string.** Serve a stand-in app that imports the REAL header middleware, A/B the old and the new directive behind a query param, and confirm a `securitypolicyviolation` listener fires for the old one and the navigation completes for the new one. A mode-override middleware that keys on `if not in headers` can silently be testing the header it was meant to replace when middleware ordering puts it downstream of the writer — check which value each mode actually served before trusting the A/B.
- **Normalize and validate the user-supplied origin before it reaches a redirect.** Prefix a missing scheme with `https://`, reject `http://` for OAuth endpoints (RFC 6749 3.1.3), and reduce input to scheme+netloc so the authorize URL is always `{origin}/authorize` — a pasted `host/path?query` otherwise builds a corrupt URL and a corrupt cache key. Convert URL-parse failures to a 4xx with the friendly page instead of an unhandled 500, and never echo embedded `user:pass@` credentials back into an error banner.
- **Compute security headers from runtime config, not as a static string.** Emit the widened directive only for the deployment that needs it (`form-action 'self' https://checkout.stripe.com` when billing is enabled, `'self'` otherwise) so self-hosted installs never silently inherit a third-party allowance.
- **Pin both states in tests**: one assertion on the enabled-deployment header (exact directive, so a loosened header fails loudly) and one asserting the disabled deployment stays strict. Confirm the enabled-state test is RED against the pre-fix code before trusting it. Assert the parsed directive TOKEN SET, never a substring: `"form-action 'self'"` is a prefix of `"form-action 'self' https:"`, so a substring assertion for the strict state passes vacuously on the widened header and the regression ships green — likewise `assert "https:" not in csp` self-defeats once a legitimate origin contains `https:`. Pin the strict/wide DIFFERENCE between two pages as its own test.
- A tightened CSP is a behavior change to live flows: check it against every user-facing journey that navigates away (subscribe, upgrade, portal, SSO) before shipping it in a "security headers" release.
