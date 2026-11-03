# Testing and Tooling

Sources: `/testing`, `/cli-and-tooling` (the CLI chapter is an outline upstream; verify
flags with `remix help` / `remix <cmd> --help` and the `packages/cli` README).

## Choose the narrowest boundary

| Boundary | Use for | How | Runner |
|---|---|---|---|
| Unit | Helper, schema, utility | Import and assert | `server` |
| Router | Action, response, middleware, session, DB-backed request | `router.fetch(request)` | `server` |
| Browser component | Event, DOM update, browser API | `render()` from `remix/component/test` | `browser` |
| End-to-end | Navigation or full browser/server flow | Router on a test server + Playwright | `e2e` |

`server`/`browser`/`e2e` describe **where** a test runs, not how much code it covers.
Wrong status code → router test. Button never enters pending state → browser component
test. Form → POST → redirect → updated page must all work → e2e.

## Runner

```json
{ "scripts": { "test": "remix test" } }
```

| Type | File pattern | Execution |
|---|---|---|
| `server` | `**/*.test.{ts,tsx}` | Server-side worker |
| `browser` | `**/*.test.browser.{ts,tsx}` | Isolated frame via Playwright |
| `e2e` | `**/*.test.e2e.{ts,tsx}` | Worker driving a Playwright browser |

`describe`, `it`, hooks, `t.mock` mirror `node:test`; `remix/assert` is a compatible
subset of `node:assert/strict`. Each `it((t) => ...)` gets a context with `t.mock.fn`,
`t.mock.method`, `t.after`, and `t.serve`; effects are undone when the test ends.

```sh
npm test -- --type server
npm test -- --type browser --project chromium
npm test -- --type e2e --project chromium
npm test -- --watch
npm test -- --coverage
npm test -- --config ./config/remix.ci.json
```

## Router tests

```ts
const origin = "https://albums.test";

describe("album show", () => {
  it("renders the requested album", async () => {
    let request = new Request(new URL(routes.albums.show.href({ albumId: "thriller" }), origin));
    let response = await router.fetch(request);
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("Content-Type"), "text/html; charset=UTF-8");
    assert.match(await response.text(), /Thriller/);
  });
});
```

Mutations: build `FormData`, do **not** set `Content-Type` (Request adds the multipart
boundary), and assert on the redirect:

```ts
let response = await router.fetch(new Request(new URL(routes.albums.edit.action.href({ albumId }), origin), {
  method: "POST", body: formData,
}));
assert.equal(response.status, 303);
assert.equal(response.headers.get("Location"), routes.albums.show.href({ albumId }));
```

Uploads: `formData.set("cover", new File(["fake image bytes"], "cover.jpg", { type: "image/jpeg" }))`.

Middleware is tested through the app's real stack; assert on its observable result
(status, header, persisted session value, context value used by the action).

## Isolate stateful tests

Middleware values (sessions, DB, upload storage, caches, module arrays) leak between
tests. Export a `createAppRouter(options)` factory alongside the production `router`,
and build a test router with injected infrastructure:

```ts
export function createTestRouter() {
  return createAppRouter({
    sessionCookie: createCookie("session", { secrets: ["test-secret"] }),
    sessionStorage: createMemorySessionStorage(),
  });
}
```

- SQLite: use `:memory:`, apply migrations, seed only what the test needs.
- Postgres/MySQL: dedicated test database or schema; reset changed rows.
- Uploads: `createMemoryFileStorage()` or a fresh temp dir.
- Multi-request session flows: read the cookie from one response and send it back:

```ts
export function getResponseCookie(response: Response, name: string): string {
  let setCookie = response.headers.getSetCookie().find((h) => h.startsWith(`${name}=`));
  assert.ok(setCookie, `Expected a ${name} cookie`);
  return setCookie.split(";", 1)[0];
}
```

Register `t.after(...)` cleanup for connections, servers, and files that outlive the request.

## Browser component tests

Requires Playwright (`npm i -D playwright && npx playwright install`).

```tsx
let { $, act, cleanup } = render(<FavoriteButton albumTitle="Thriller" />);
t.after(cleanup);
let button = $("button");
assert.equal(button.getAttribute("aria-pressed"), "false");
await act(() => button.click());
assert.equal(button.getAttribute("aria-pressed"), "true");
```

`render` mounts, flushes the initial render, and returns query/interaction helpers.
`act(...)` around any interaction that may call `handle.update()` or finish async work.
Always register `cleanup` so a failing assertion still disposes the component.

## End-to-end tests

```ts
let router = createTestRouter();
let page = await t.serve(await createTestServer(router.fetch));
await page.goto(routes.albums.edit.index.href({ albumId }));
await page.getByLabel("Year").fill("1982");
await page.getByRole("button", { name: "Save album" }).click();
await page.getByRole("heading", { name: "Thriller" }).waitFor();
assert.equal(new URL(page.url()).pathname, routes.albums.show.href({ albumId }));
```

`createTestServer` binds an available local port; `t.serve(...)` gives the Playwright
page that base URL and closes both afterwards. For a SPA (router in the browser) there
is no server router: pass `t.serve(...)` your own `{ baseUrl, async close() }`
(e.g. Vite `preview`). Keep validation statuses, redirects, and middleware branches in
router tests; one representative e2e flow proves the layers work together.

## Config (`remix.json`, JSONC)

```jsonc
{
  "$schema": "./node_modules/remix/schema/remix.json",
  "test": {
    "exclude": ["node_modules/**", "tmp/**"],
    "setup": "./test/setup.ts",
    "playwright": { "configFile": "./playwright.config.ts", "projects": ["chromium", "firefox"] },
    "coverage": {
      "enabled": false, "dir": ".coverage",
      "include": ["app/**/*.{ts,tsx}"],
      "exclude": ["app/**/*.test{,.browser,.e2e}.{ts,tsx}"],
      "statements": 80, "lines": 80, "branches": 70, "functions": 80
    }
  }
}
```

`setup` may export `globalSetup()` / `globalTeardown()` (e.g. migrate a test DB).
Coverage numbers are minimums; failing one fails the run. Flags override the config.
The `assets` section of `remix.json` is what `remix assets` reads.

## CLI and TypeScript

| Command | Purpose |
|---|---|
| `npx remix new <dir>` | Scaffold (`--app-name`, `--force`) |
| `remix routes` | Method, pattern, and owning controller (`--table`, `--no-headers`, `--verbose`, `--json`; `[missing]` marks absent files) |
| `remix doctor` | Environment, project setup, action/controller conventions (`--json`, `--strict`) |
| `remix doctor --fix` | Low-risk repairs: metadata, missing controller files/placeholders. Never rewrites app logic |
| `remix test` | Test runner (see above) |
| `remix assets [inspect <url-or-file>]` | Asset reachability and mappings |
| `remix help`, `remix version`, `--no-color`, `remix completion bash` or `zsh` | Basics |
| `node --import remix/node-tsx server.ts` | Run TS + Remix JSX directly in Node |
| `runRemix(argv, options)` from `remix/cli` | Programmatic CLI dispatch |
| `remix/terminal` | Color detection, ANSI, cursor control, injectable streams for project CLIs |

TypeScript setup in generated projects: `NodeNext` modules, `.ts` extensions in
relative imports, type-only imports, `jsx: "react-jsx"`, and
`jsxImportSource: "remix/component"`. Keep `tsc --noEmit` as a separate typecheck — the
runtime loader transpiles but never typechecks, adds path aliases, changes resolution,
or downlevels JS.
