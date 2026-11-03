# Auth, Sessions, and Security

Source: `/auth-sessions-security` — **upstream this chapter is an outline**, not full
prose. APIs below are the authoritative names; verify signatures in the installed
package READMEs (`node_modules/remix/packages/*/README.md` or
`github.com/remix-run/remix/tree/main/packages/{session,auth,auth-middleware,csrf-middleware}`).

## Build in layers

A signed cookie, a session, and an authenticated identity are three different
things. Build them in that order, then add authorization and browser-origin
defenses around state-changing routes.

| Layer | Use | Import |
|---|---|---|
| Cookie | Browser-controlled preference or one small signed value | `remix/cookie` |
| Session | Server-managed lifecycle, flash, ID rotation, tamper resistance | `remix/session` + `remix/session-storage/*` |
| Identity | Verified credentials or OAuth profile resolved per request | `remix/auth` + `remix/middleware/auth` |

## Cookies

Set `httpOnly`, `sameSite`, `secure`, `path`, and expiry deliberately. Require
secrets outside tests. During rotation, put the **newest** signing secret first.
Signing prevents tampering; it does not hide contents.

## Session storage

`session(cookie, storage)` reads state into request context and writes changes onto
the response. Backends:

- `remix/session-storage/cookie` — `createCookieSessionStorage()`; no extra storage,
  capped by the ~4096-byte cookie limit.
- `remix/session-storage/fs` — `createFsSessionStorage('/tmp/sessions')`; needs a
  persistent filesystem, scales well, good production default.
- `remix/session-storage/memory` — `createMemorySessionStorage()`; tests and dev,
  lost on restart.
- `remix/session-storage/memcache` — shared state across processes.

Low-level use is `storage.read(cookie)` → mutate → `storage.save(session)`.

## Session API

| Call | Behavior |
|---|---|
| `session.get(k)` / `set(k, v)` / `unset(k)` | Normal values |
| `session.flash(k, v)` | Available on the **next** request only; `undefined` on the request that sets it and after it is read |
| `session.regenerateId()` | New ID, keeps data; rotate after login |
| `session.regenerateId(true)` | New ID **and delete old data** on save (session-fixation defense; may break flaky mobile resumes) |
| `session.destroy()` | Clear storage on next save, clear client session ID; use on logout |

Rotate on any privilege change. Destroy or rotate on logout instead of removing
one identity field.

## Credentials login

1. Parse the submission with a form schema.
2. `createCredentialsAuthProvider()` + `verifyCredentials()` verify the credential.
3. `completeAuth()` rotates the session ID **before** writing the app-owned auth record.
4. The route owns redirects and user-facing failures; the provider owns verification.

## OAuth / OIDC

Create providers once at module scope. `startExternalAuth()` begins the redirect,
`finishExternalAuth()` completes the callback, then resolve the provider profile to
a local account and complete the session. Also available: built-in providers, custom
OIDC providers, stored token bundles, `refreshExternalAuth()`.

## Request identity

```ts
import { auth, createSessionAuthScheme, requireAuth } from "remix/middleware/auth";

let router = createRouter({
  middleware: [
    session(sessionCookie, sessionStorage),
    auth({
      schemes: [
        createSessionAuthScheme<User, { userId: string }>({
          read(session) { return session.get("auth") as { userId: string } | null; },
          verify(value) { return users.getById(value.userId); },
          invalidate(session) { session.unset("auth"); },
        }),
      ],
    }),
  ],
});
```

- `auth({ schemes })` tries schemes in order (session, bearer token, API key,
  custom) and stores `{ ok: true, identity, method }` or `{ ok: false, error? }`
  at `context.auth` (also `context.get(Auth)`).
- A scheme is any object with `name` and `authenticate(context)`.
- `requireAuth<User>()` without prior `auth()` **throws**; otherwise it returns
  `401` or `onFailure(context, auth)` for a redirect, frame HTML, or JSON body.
- A `challenge` is forwarded to `WWW-Authenticate` automatically.
- Protection on one controller does **not** flow into controllers mapped for
  nested route maps — protect each one, or protect the router.

Keep login protocol work in `remix/auth` and request-time resolution in
`remix/middleware/auth`.

## Authorization

Authentication says who; authorization says whether this identity may read or
mutate this record. Check ownership, role, tenant, and legal state transitions
inside the action or the data write even when `requireAuth()` already ran.

## CSRF

```ts
let router = createRouter({ middleware: [session(sessionCookie, sessionStorage), csrf()] });
let token = getCsrfToken(context);   // render as <input type="hidden" name="_csrf" value={token} />
```

- Session middleware must run before `csrf()`; form parsing must run before token
  extraction from `_csrf`.
- Default token sources, in order: headers `X-Csrf-Token`, `X-Xsrf-Token`,
  `Csrf-Token`, then the `_csrf` form field.
- `value(context)` **replaces** both default lookups (it does not add a fallback).
- Unsafe methods (`POST`/`PUT`/`PATCH`/`DELETE`) also get origin validation;
  `allowMissingOrigin` defaults to `true` — set `false` if your deployment always
  sends `Origin`.
- Method overrides do not change whether CSRF validation applies.
- Query-parameter tokens are opt-in and discouraged (logs, history, copied URLs).

## Tokenless cross-origin protection

`cop()` (from `remix/middleware/cop`) checks `Sec-Fetch-Site` / `Origin`. Use it when
the deployment can rely on those headers, or before `csrf()` as an early provenance
check. Trusted-origin and insecure-bypass settings are narrow exceptions, not
defaults.

## CORS

`cors()` is for endpoints browsers must call cross-origin. Configure exact origin,
credentials, headers, and preflight. CORS headers do not authorize a caller and do
not stop non-browser clients.

## Browser trust boundaries

The initial document and any frame HTML are **trusted application content**: they
can select client entry modules and add import maps, styles, and nested frames. Remix
does not sanitize them, and same-origin user-generated content is not safe. Render
user content as escaped text, pass raw HTML to `unsafeHTML()` only after sanitizing,
and enforce module source policy in `loadModule`.
