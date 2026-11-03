# v2 Priors, Glossary, and Hallucination Traps

Remix 3 is a rewrite, not a version bump of Remix 2 / React Router Remix. Most model
training data describes v2. When a snippet uses anything in the left column, translate
it before writing code.

## v2 → v3 translation

| v2 / React Router prior | v3 reality |
|---|---|
| `export function loader({ params }) {}` | Data loads in the controller action: `show(context) { let x = await get(...); return context.render(...) }` |
| `export async function action({ request })` | `createController(routes.x, { actions: { action(context) {...} } })` returning a `Response` |
| `useLoaderData()`, `useActionData()` | No hooks. Server loads and passes plain props to components |
| `useState`, `useEffect`, `useMemo`, dependency arrays | Setup-scope variables + `handle.update()`; `handle.queueTask` for post-render work |
| `useNavigate`, `<Link>`, `<NavLink>` | Real `<a href={routes.x.href(...)}>` enhanced by `run()`; `navigate()` / `link()` mixin for code |
| `<Form>`, `useNavigation`, `useFetcher` | Native `<form action method>`; `data-rmx-target` or a `fetch` submit handler; `handle.frame.reload()` |
| `useSubmit`, `useSearchParams` | `FormData` from the event; `context.url.searchParams` on the server |
| File-based routes (`app/routes/foo.$id.tsx`) | Explicit route map in `app/routes.ts` + controllers in `app/actions/` |
| `remix.config.js`, Vite plugin, `build/` output | No build step: `createAssetServer` compiles on request; `remix.json` for static config |
| `<Links>`, `<Meta>`, `<Scripts>`, `<ScrollRestoration>` | One `Document` component with explicit `<head>`, `<ImportMap>`, preloads, and the entry `<script type="module">` |
| `ErrorBoundary`, `useRouteError` | Return a `Response` with the right status; thrown errors reject `router.fetch` and become `500` at the entry |
| `json()`, `defer()`, `<Await>`, `Suspense` | `Response.json(...)`, `<Frame fallback>` streaming, `renderToStream()` |
| `redirect()` from `@remix-run/node` | `redirect(url, 303)` from `remix/response/redirect` |
| `createCookieSessionStorage` from `@remix-run/node` | `remix/session-storage/{cookie,fs,memory,memcache}` + `session(cookie, storage)` middleware |
| `@remix-run/react`, `@remix-run/node`, `@remix-run/server-runtime` | One `remix` package with subpath imports (`remix/router`, `remix/component`, ...) |

## Glossary

| Term | Meaning |
|---|---|
| **Route map** | Nested object from `route(...)`; branches are maps, leaves are routes with `method`, `pattern`, `href()` |
| **Leaf** | A single method+pattern route; the unit a controller action implements |
| **Controller** | `createController(map, { actions, middleware })`; owns the direct leaves of that map only |
| **Action** | One handler function in `actions`, or an object `{ middleware, handler }` |
| **Router middleware** | Runs before route matching, for every request |
| **Context key** | `createContextKey<T>()` handle used with `context.set/get` to add typed request state |
| **Setup / render** | The two phases of a component: setup runs once, render runs per update |
| **Handle** | Per-instance object: `props`, `context`, `update()`, `queueTask()`, `signal`, `frame`, `frames`, `id` |
| **Client entry** | `clientEntry(import.meta.url, fn)` — a hydration boundary marked with `<!-- rmx:h:... -->` ranges |
| **Frame** | `<Frame src fallback name>`; a route-owned HTML region reconciled into the document |
| **Top frame** | The implicit frame holding the whole document; follows the browser URL |
| **Asset server** | `createAssetServer` fetch handler that compiles and serves browser source on request |
| **Import map** | `<script type="importmap">` mapping bare specifiers to asset URLs; keeps fingerprints fine-grained |
| **Fingerprint** | Content-hash in an asset URL (`cart.@k3x9f2.ts`); requires `watch: false` |
| **Public directory** | `app/**/public/**`; the only app source the browser can download |
| **Migration journal** | `data_table_migrations`; stores checksums so edited migrations fail loudly |

## Hallucination traps

Things models invent that do not exist in Remix 3:

- `useLoaderData`, `useActionData`, `useFetcher`, `useNavigation`, `useRevalidator`,
  `useMatches`, `useRouteLoaderData`, `<Await>`, Suspense-based data loading.
- `loader` / `action` / `meta` / `links` / `ErrorBoundary` route exports.
- `remix.config.js`, a Vite plugin for Remix, `@remix-run/dev`, `@remix-run/react`,
  `@remix-run/node` imports.
- `context.json(...)`, `context.redirect(...)` — redirects and JSON are plain Web APIs
  (`redirect(...)` from `remix/response/redirect`, `Response.json(...)`).
- `context.render` without `render()` middleware in the stack.
- `getServerSideProps`, Next-style data functions.
- Async components, `async function Page()` with `await` in render.
- React-specific APIs: `"use client"` directives, Suspense, `React.lazy`, `forwardRef`,
  `useContext` (use `handle.context`), `useRef` (use `ref(...)`), `useEffect`
  (use `handle.queueTask`).
- A bundler requirement: there is no build step, and adding one is an optimization.

## Correcting a model mid-task

1. Name the version mismatch explicitly ("that is Remix 2 / React Router API").
2. Point at the v3 equivalent from the table above.
3. Have it read `node_modules/remix/INDEX.md` or `https://docs.remix.run/<chapter>.md`
   before continuing, so it stops pattern-matching on old docs.
4. Sanity-check the result: if the diff touches `use*` hooks or `@remix-run/*` imports,
   it is still wrong.
