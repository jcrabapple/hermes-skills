# Request Handling, Runtimes, and Middleware

Source: `/request-handling`. The router is a fetch handler; runtimes only bridge
their native server API to `Request`/`Response`.

## The contract

```ts
let response = await router.fetch(new Request("https://albums.example/albums/thriller"));
```

Per call, Remix: builds request context → runs router middleware → matches method
and URL → runs controller then action middleware → calls the action → unwinds the
chain → resolves with the final response. No match returns `404`; a throw rejects
`router.fetch(...)` and the server entry turns it into `500`.

Bodies stay Web streams: read `request.body`, return a `Response` over a
`ReadableStream`, and honor `request.signal` (an `AbortSignal` that fires when the
client disconnects) instead of dropping to a runtime-specific request object.

## Node entry

```ts
import * as http from "node:http";
import { createRequestListener } from "remix/node-fetch-server";
import { router } from "./app/router.ts";

const port = process.env.PORT ? Number.parseInt(process.env.PORT, 10) : 44100;
http.createServer(createRequestListener(router.fetch)).listen(port);
```

`server.ts` owns port, TLS, shutdown signals, and raw Node integrations;
`app/router.ts` owns middleware, routes, and controllers. Keep the boundary narrow.

`createRequestListener` builds the full URL, exposes headers/body as a Web
`Request`, aborts `request.signal` on disconnect, streams the response back, and
logs errors with a generic `500` by default. Options:

| Option | Use |
|---|---|
| `host` / `protocol` | Fixed values when constructing `request.url` |
| `trustProxy` | Read `Forwarded` / `X-Forwarded-*` for URL and client address |
| `onError(error)` | Log and return the replacement `Response` instead of the default 500 |

`trustProxy` is only safe when clients cannot reach the app except through a proxy
that overwrites those headers. A handler can also take a second `client` argument
(`address`, `port`). Lower-level `createRequest(...)` / `sendResponse(...)` exist
for integrations that must work between those steps.

## Other runtimes

```ts
// Bun
Bun.serve({ port: 44100, fetch: (request) => router.fetch(request) });
// Deno
Deno.serve({ port: 44100 }, router.fetch);
// Cloudflare Workers / any Fetch handler
export default { fetch: (request) => router.fetch(request) } satisfies ExportedHandler;
```

These entries omit the Node error logging; add `try`/`catch` when the platform's
defaults are not enough. The router contract is portable but the middleware stack
may not be: the current static-file and compression middleware use Node filesystem
and compression APIs, so on a worker serve assets and compression through the
platform.

## Middleware ordering

```
request  → first → second → action
response ← first ← second ← action
```

```ts
function timing(): Middleware {
  return async (context, next) => {
    let start = performance.now();
    let response = await next();
    console.log(`${context.method} ${context.url.pathname} ${(performance.now() - start).toFixed(1)}ms`);
    return response;
  };
}
```

Before `await next()` runs on the way in; after it, on the way out (inspect or
replace the response). Returning without calling `next()` stops the chain — that is
how static files, CORS preflights, auth checks, and caches answer early.

Three scopes:

1. **Router middleware** — before route matching, every request.
2. **Controller middleware** — only that controller's direct leaves.
3. **Action middleware** — one action.

Order: router → controller → action → handler. Controller and action middleware
only run after a match, and controller middleware does not flow into nested
controllers.

Ordering rules:

- Provider before consumer: `formData()` before `methodOverride()`.
- Wrapper before the early response it must transform: `compression()` before
  `staticFiles()`.
- Work a fast path does not need goes after that fast path: `render()` after
  `staticFiles()`.
- Same logic for sessions (before readers), CSRF (after form parsing), auth
  (before `requireAuth()`).

## Common middleware

| Middleware | Import | Provides | Placement |
|---|---|---|---|
| `formData()` | `remix/middleware/form-data` | `context.formData` | Before CSRF form checks or actions that read it |
| `render()` | `remix/middleware/render` | `context.render(...)` | After middleware that may answer without rendering |
| `staticFiles()` | `remix/middleware/static` | GET/HEAD files from a directory | Early |
| `compression()` | `remix/middleware/compression` | Brotli/gzip/deflate negotiation | Before what it should wrap |
| `logger()` | `remix/middleware/logger` | Request/response log, `context.logger(...)` | Usually first |

```ts
export const router = createRouter({
  middleware: [
    logger(), compression(), staticFiles("./public", { index: false }), formData(), render({ assets }),
  ],
});
```

Scope note: if only one action accepts a form or upload, put `formData()` on that
action instead of the router. `staticFiles()` serves the root `public/` as-is;
compiled browser source under `app/**/public/` goes through `remix/assets` instead.

## Typed request context

Middleware adds request-scoped values with `context.set(key, value)`; built-in
middleware carries its additions in its type (`context.formData`,
`context.render`). Derive the app context from the router and make it the default
for controllers via module augmentation:

```ts
export const router = createRouter({
  middleware: [logger(), compression(), staticFiles("./public", { index: false }), formData(), render({ assets })],
});

export type AppContext = RouterContext<typeof router>;

declare module "remix" {
  interface RouterTypes {
    context: AppContext;
  }
}
```

`RouterContext<typeof router>` follows the inline middleware tuple in order, so
controllers mapped to this router know `context.formData` and `context.render`
exist. Apps with several routers should pass explicit context types instead of a
global default. To store a reusable chain in a variable, `createMiddleware(...)`
preserves the tuple and `MiddlewareContext<typeof middleware>` derives its context.

Context is per request, never global. If a helper outside middleware/action needs
it, add `asyncContext()` from `remix/middleware/async-context` and call `getContext()`
(backed by Node `AsyncLocalStorage`); passing the value as an argument stays the
portable option.

## Custom middleware

```ts
import { createContextKey, type Middleware } from "remix/router";

export const RequestId = createContextKey<string>();

export function requestId(): Middleware<{ key: typeof RequestId; value: string }> {
  return async (context, next) => {
    let id = crypto.randomUUID();
    context.set(RequestId, id);
    let response = await next();
    let headers = new Headers(response.headers);
    headers.set("X-Request-Id", id);
    return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
  };
}
```

The `Middleware<{ key, value }>` type records what it adds, so downstream
`context.get(RequestId)` is `string`, not `string | undefined`. A middleware that
rejects returns a response without calling `next()`.

Keep custom middleware to one lifecycle concern (request IDs, sessions, auth,
security headers, database access). Route-specific loading and validation belongs
in the action.
