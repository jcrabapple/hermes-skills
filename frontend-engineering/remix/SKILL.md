---
name: remix
description: Build full-stack TypeScript web apps without a bundler.
version: 0.1.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [Remix, TypeScript, FullStack, Web]
---

# Remix v3

Remix 3 is a full-stack TypeScript framework where one package (`remix`) supplies
the server runtime, typed routing, middleware, sessions/auth, data + validation,
UI components, asset compilation, and testing. Everything crosses boundaries as
standard Web `Request`/`Response`/`ReadableStream`/`File` objects, and TypeScript,
JSX and CSS compile on request, so there is no application build step.
This skill does NOT cover Remix v2 / React-Router-era Remix (`loader`, `action`
exports, `useLoaderData`, file-based routes); those APIs do not exist here.
Reference files cost nothing until needed: load one with
`skill_view(name="remix", file_path="references/<file>")`.

## When to Use

- Scaffolding or modifying a Remix 3 app (`npx remix new`, `app/routes.ts`, `app/actions/`)
- "Where does this handler live?" / adding a route, controller action, or middleware
- Forms, validation, redirects, pending UI, method overrides
- Deciding whether something should hydrate (`clientEntry`) or be a `<Frame>`
- Asset server questions (allow lists, import maps, `getHref`, transforms, HMR)
- Sessions, auth schemes, `requireAuth`, CSRF/CORS
- Testing at the router, browser-component, or end-to-end boundary
- A model or snippet that looks like Remix v2 and needs correcting

## Prerequisites

- Node with the bundled TypeScript loader: `node --import remix/node-tsx server.ts`.
  The loader transpiles but does not typecheck, add path aliases, or downlevel JS.
- `npm i` in the generated project; `remix` is the only runtime dependency.
- Playwright only for `browser`/`e2e` tests: `npm i -D playwright && npx playwright install`.
- `@remix-run/ui` is a separate, independently versioned, currently unstable
  package for headless primitives and animation: `npm i @remix-run/ui`.
- Authoritative docs ship inside the installed package. Read
  `node_modules/remix/INDEX.md`, or append `.md` to any docs URL
  (`https://docs.remix.run/routing-and-controllers.md`).

## How to Run

Invoke through the `terminal` tool:

```bash
npx remix new my-app && cd my-app && npm i
npm run dev          # dev server on http://localhost:44100
npx remix routes     # which route owns which action
npx remix doctor --strict
npm test -- --type server
```

Read and edit project files with `read_file`, `search_files`, `write_file`, and
`patch`. Use `web_extract` on `https://docs.remix.run/<chapter>.md` when the
installed docs are unavailable.

## Quick Reference

| Import | Provides |
|---|---|
| `remix/routes` | `route`, `get/post/put/patch/del/head/options`, `form`, `resources`, `resource` |
| `remix/router` | `createRouter`, `createController`, `RouterContext`, `createContextKey`, `createMiddleware`, `Middleware` |
| `remix/route-pattern` | Pattern grammar plus `route-pattern/href`, `route-pattern/match` |
| `remix/middleware/*` | `form-data`, `form-data/future`, `render`, `static`, `compression`, `logger`, `method-override`, `session`, `auth`, `csrf`, `cop`, `cors`, `async-context` |
| `remix/component` | `Handle`, `clientEntry`, `run`, `createRoot`, `css`, `on`, `ref`, `attrs`, `link`, `navigate`, `prefetch`, `Frame`, `createMixin`, `TypedEventTarget`, `unsafeHTML` |
| `remix/component/server` | `renderToStream`, `renderToString`, `ImportMap` |
| `remix/component/test` | `render` (browser component tests) |
| `remix/assets` | `createAssetServer`, `defineFileTransform`, `createFsFileCache` |
| `remix/data-table` | `table`, `column`, `query`, `sql`, `hasMany`, `belongsTo`, `hasOne`, `hasManyThrough`, `fail`, `TableRow` |
| `remix/data-table/{sqlite,postgres,mysql}` | `createSqliteDatabase`, `createPostgresDatabase`, `createMysqlDatabase` |
| `remix/data-table/migrations/node` | `loadMigrations` |
| `remix/data-schema` | `s.parse`, `s.parseSafe`, schema builders |
| `remix/data-schema/form-data` | `f.object`, `f.field`, `f.fields`, `f.file`, `f.files` |
| `remix/session`, `remix/session-storage/{cookie,fs,memory,memcache}` | Session API and storage backends |
| `remix/cookie`, `remix/auth`, `remix/headers` | Cookie signing, login providers, typed header helpers |
| `remix/response/{redirect,html,file}` | `redirect`, `createHtmlResponse`, `createFileResponse` |
| `remix/file-storage/{fs,s3,memory}` | `FileStorage` backends for uploads |
| `remix/html-template`, `remix/fs`, `remix/mime` | `html` tag, `openLazyFile`, `defineMimeType` |
| `remix/test`, `remix/assert` | `describe`, `it`, hooks, `t.mock`, `t.serve`, assertions |
| `remix/spa` | `render`, `run(router)` for a client-rendered SPA |
| `remix/node-fetch-server` | `createRequestListener`, `createRequest`, `sendResponse` |

## Core Mental Model

1. **A request is a `Request`, a response is a `Response`.** `router.fetch(...)`
   is the whole contract: adapter → router middleware → route match → controller
   middleware → action middleware → action → response.
2. **Routes are the URL contract, controllers are behavior.** `app/routes.ts`
   declares methods/patterns and yields typed `href()` helpers; `createController`
   supplies one action per direct leaf; `router.map` connects them. A controller
   missing an action for a leaf it owns throws at setup.
3. **Three middleware scopes, one order.** Router (before matching, every
   request) → controller (only its direct leaves) → action → handler; the
   response unwinds back out. Returning a `Response` without `next()` short-circuits.
4. **Components are setup + render.** Setup runs once and holds state in plain
   variables; the returned function renders JSX. No hooks, no state container.
5. **Updates are explicit.** Mutate the variable, then `handle.update()`; await it
   when the next step needs the new DOM. `handle.update()` throws on the server.
6. **Hydrate the smallest boundary.** `clientEntry(import.meta.url, fn)` marks a
   component for the browser; `run()` in the browser entry hydrates the ranges.
   Props cross the wire, so they must be serializable.
7. **Data loading lives in actions, never in components.** Components are
   synchronous; a region that needs its own data gets its own route and a `<Frame>`.
8. **Frames are route-owned HTML regions.** They resolve on the server through
   `render()`, can stream behind a `fallback`, reconcile into the live document,
   and reload independently.
9. **No build step.** `remix/assets` compiles one file at a time, imports stay as
   written and resolve through an import map, and caching is per module.
10. **Server owns trust.** Frame HTML is reconciled without sanitizing;
    `unsafeHTML()` authorizes markup without escaping it; same-origin
    user-generated content is not safe by default.

## Procedure: one feature, top to bottom

1. Scaffold: `npx remix new my-app && cd my-app && npm i && npm run dev`.
2. Declare the URL in `app/routes.ts`:
   ```ts
   import { form, get, route } from "remix/routes";
   export const routes = route({
     assets: get("/assets/*path"),
     albums: { show: get("/albums/:albumId"), edit: form("/albums/:albumId/edit") },
   });
   ```
   `form(p)` yields `index` (GET) and `action` (POST) at the same pattern.
3. Create `app/actions/albums/controller.tsx` with
   `createController(routes.albums, { actions: { async show(context) { ... } } })`.
   `context.params.albumId`, `context.url`, `context.method`, `context.request` are
   typed from the pattern.
4. Map it in `app/router.ts`: `router.map(routes.albums, albumsController)` — one
   `map` per route map, including nested ones.
5. Render a page: install `render({ assets })` in the router middleware, then
   `return context.render(<AlbumPage album={album} />)` from the action. Pages wrap
   in the shared `Document` shell (`app/actions/document.tsx`).
6. Add the mutation: `formData()` middleware (router or action scope), a
   `remix/data-schema/form-data` schema, `s.parseSafe(albumForm, context.formData)`,
   render the page with `{ status: 400 }` plus `parsed.issues` on failure, and
   `return redirect(routes.albums.show.href({ albumId }), 303)` on success.
7. Hydrate only what interacts: put the file under the route's `public/` directory
   and wrap with `clientEntry(import.meta.url, function SameName(handle) {...})`.
8. Boot the browser runtime once in `app/actions/public/entry.ts`: `run({ loadModule,
   processClientEntryPreloads })`, then `await app.ready()`.
9. Give a region its own route plus `<Frame src={...} fallback={...} />` only when
   it must stream, reload alone, or be shared across pages.
10. Prove it with a router test: build a `Request` from the `routes.*.href(...)`
    helper and assert on `await router.fetch(request)`.

## Pitfalls

- **v2 reflexes.** No `loader`/`action` exports, no `useLoaderData`, no hooks, no
  `useState`. Data loads in actions; state is a variable plus `handle.update()`.
- **`context.render` is missing** unless `render()` from `remix/middleware/render`
  is in the router middleware stack.
- **Expectation handling:** return a `Response` with the right status for invalid
  input, conflicts, and 404s. Thrown errors reject `router.fetch` and become a
  `500` at the server boundary.
- **Post-redirect-GET uses `303`**, and failed validation must re-render with
  `400` — redirecting back to the GET loses the user's edits and the errors.
- **Pending state on a normal form submit** belongs on the containing frame's
  `reloadStart`/`reloadComplete` events, not a `submit` handler; a validation
  response re-renders the same component and leaves it stuck on "Saving…".
- **Method override** (`_method` + `methodOverride()`) must be router-level,
  immediately after `formData()`, because it rewrites `context.method` before
  route matching.
- **Browser source only exists under `app/**/public/**`** (plus `app/routes.ts`),
  every local import must also be allowed, `denyFiles` wins, and packages must be
  listed in `allowPackages`. ES modules only; CommonJS fails to compile.
- **`clientEntry` props must be serializable** (strings, numbers, booleans, null,
  undefined, plain objects/arrays, JSX). No functions, class instances, or DB rows
  with prototypes. Name the inner function the same as the export.
- **Server/browser split:** do not touch `window`, `document`, or `localStorage`
  during setup/render; use event handlers or `handle.queueTask`. `queueTask` is a
  no-op and `handle.update()` throws during server rendering.
- **`staticFiles`** serves only GET/HEAD from the root `public/`; use
  `index: false` so `/` reaches the home route.
- **Uploads:** `formData()` default `maxFileSize` is 2 MiB; `uploadHandler` runs
  while the body is parsed, so authenticate and authorize in middleware BEFORE
  `formData()`, and store files in the action under a server-generated key.
- **`trustProxy: true`** only behind a proxy that overwrites `Forwarded` /
  `X-Forwarded-*`; otherwise clients can spoof protocol, host, and address.
- **Asset fingerprints require `watch: false`**, and open pages may request a
  fingerprint that a new deploy no longer serves, so expect a reload after deploy.
- **Shut down cleanly:** `await db.close()` and `assets.close()` after the HTTP
  server closes, or a watching asset server keeps the process alive.
- **Auth chapter is unfinished upstream.** For the actual APIs, read the package
  READMEs in `node_modules/remix` (`session`, `auth`, `auth-middleware`,
  `csrf-middleware`).

## Reference Files

- `references/01-app-anatomy.md` — scaffold, file layout, request path, first feature walkthrough. Load when starting a project or orienting in one.
- `references/02-routing-controllers.md` — route maps, builders, pattern syntax, controllers, responses, mapping, code layout. Load when defining or debugging routes.
- `references/03-request-middleware.md` — Request/Response contract, Node/Bun/Deno/Workers entries, middleware ordering, typed context, custom middleware. Load when writing middleware or changing the server entry.
- `references/04-data-validation.md` — `table()`, SQL migrations, DB on context, data schemas, queries, relations, hooks, transactions, Postgres/MySQL. Load for persistence or input parsing.
- `references/05-forms-mutations.md` — native form → validation → 303 → pending UI → method override. Load when building a write flow.
- `references/06-auth-sessions-security.md` — cookie vs session vs identity, storage, flash, credentials/OAuth, `requireAuth`, authorization, CSRF, `cop`, CORS, trust boundaries. Load for login, sessions, or hardening.
- `references/07-assets-and-files.md` — static files, asset server, allow lists, import maps, CSS/images/fonts, transforms, HMR, production settings, uploads, storage, file responses. Load for anything the browser downloads.
- `references/08-components-rendering.md` — component model, `Handle`, props/state/context, server vs browser, `context.render`, Document shell, `css()`, cascade layers, UI primitives, raw HTML. Load for UI structure or styling.
- `references/09-interactivity.md` — `clientEntry`, `run()`, `createRoot`, updates/tasks, `on`, `mix`, refs, abort signals, app models, navigation, prefetch, enhanced forms, custom mixins. Load for browser behavior.
- `references/10-frames-streaming.md` — `Frame`, fallbacks, server/browser resolvers, named frames, form targeting, cross-frame coordination, SPA mode, failure handling. Load for partial or streamed page regions.
- `references/11-animation.md` — CSS-first states, entrance/exit, layout animation, springs/tweens/easing, interruption, reduced motion. Load for motion work.
- `references/12-testing-cli.md` — test boundaries and runner types, `router.fetch` tests, state isolation, component and e2e tests, `remix.json`, CLI commands, tsconfig. Load when adding tests or tooling.
- `references/13-v2-priors-and-glossary.md` — v2→v3 translation table, term glossary, and commonly hallucinated APIs. Load when a snippet or model output smells like old Remix.

## Verification

One command proves the project's wiring, routes and conventions are coherent:

```bash
npx remix doctor --strict
```

Then confirm the app actually serves the route: `curl -s http://localhost:44100/albums/thriller`
returns the rendered HTML (or the expected status), and `npm test -- --type server`
passes the router tests written with `router.fetch`.
