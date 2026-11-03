# Routing and Controllers

Source: `/routing-and-controllers`. Routes are data in `app/routes.ts`; controllers
in `app/actions/**` implement the actions for the direct leaves of one route map.

## Route maps and leaves

```ts
import { route } from "remix/routes";

export const routes = route({
  home: "/",
  albums: {
    show: { method: "GET", pattern: "/albums/:albumId" },
    edit: {
      index: { method: "GET", pattern: "/albums/:albumId/edit" },
      action: { method: "POST", pattern: "/albums/:albumId/edit" },
    },
  },
});
```

- A **leaf** has `method`, `pattern`, and `href(params)`. A **branch** is another
  route map.
- Two leaves may share a pattern when the method differs (`index` GET vs `action`
  POST).
- `href()` requires exactly the path variables in the pattern; renaming a variable
  breaks callers at typecheck time.
- The same `routes` object is imported by controllers, server views, browser
  modules, and tests, so URLs never live in string literals.

## Pattern syntax

Beyond `:param`, patterns support wildcards, optional groups, search constraints,
escaped literals, hostname variables, full origins, and specificity rules:

```ts
"/docs(/v:version)/:category/*slug.:format?preview";
// matches /docs/v2/guides/routing/route-maps.html?preview=1
```

Full grammar: `remix/route-pattern`, plus `remix/route-pattern/href` and
`remix/route-pattern/match` for lower-level use.

## Route builders

| Helper | Purpose |
|---|---|
| `get`, `post`, `put`, `patch`, `del`, `head`, `options` | One leaf narrowed to a method |
| `form(pattern)` | `index` GET + `action` POST at the same URL |
| `route(prefix, defs)` | Nested map whose child patterns are relative to a prefix |
| `resources(pattern)` | `index`, `new`, `show`, `create`, `edit`, `update`, `destroy` |
| `resource(pattern)` | Singleton routes; no `index` |

Options: `resources("/albums", { only: ["index", "show", "create"], param: "albumId" })`
(`param` defaults to `id`).

A bare string (`webhook: "/webhooks/github"`) matches every method, so the action
must branch on `context.method`. A route area can own its own names and relative
patterns and be composed by the app: `albums: route("/albums", albumRoutes)`.

```ts
// app/actions/albums/routes.ts
export const albumRoutes = route({ index: get("/"), show: get("/:albumId") });
// app/routes.ts
// albums: route("/albums", albumRoutes)  ->  GET /albums, GET /albums/:albumId
```

## Controllers and actions

```tsx
export default createController(routes.albums, {
  actions: {
    show(context) {
      return new Response(`Album: ${context.params.albumId}`);
    },
  },
});
```

Base context available to every action:

| Member | Provides |
|---|---|
| `request` | Original Web `Request` |
| `url` | Parsed `URL` |
| `method` | Effective method (after `methodOverride()`) |
| `params` | Typed values from the pattern |
| `headers` | Mutable `Headers` copy of request headers |
| `router` | The router handling the request |
| `set(key, value)` / `get(key)` / `has(key)` | Request-scoped context storage |

Middleware adds typed members such as `formData`, `render`, `db`, `auth`.
`context.headers` is the *request*; respond with headers by constructing a
`Response` (or using `remix/headers` helpers).

Per-action middleware (only the POST pays for body parsing):

```tsx
action: {
  middleware: [formData()],
  handler(context) {
    let title = String(context.formData.get("title") ?? "");
    return new Response(`Updated ${title}`);
  },
}
```

`context.params.albumId` is a `string` because the pattern matched before the
action ran; no URL parsing or missing-param guards are needed.

## Responses

Actions return Web `Response` objects; nothing else is required to "end" a request.

```ts
// text / status
return new Response("Album not found", { status: 404 });

// JSON
return Response.json(album, { headers: { "Cache-Control": "no-store" } });

// redirect (303 = POST-redirect-GET)
import { redirect } from "remix/response/redirect";
return redirect(routes.albums.show.href({ albumId }), 303);

// rendered page (needs render() middleware)
return context.render(<AlbumPage album={album} />, { status: 200 });

// HTML without the component runtime
import { html } from "remix/html-template";
import { createHtmlResponse } from "remix/response/html";
return createHtmlResponse(html`<p>${album.title}</p>`);
```

`redirect(...)` and `createHtmlResponse(...)` accept a `ResponseInit`; `303` is a
shorthand `redirect()` supports. Expected outcomes (400/404/409) are returned;
thrown errors are for unexpected failures and become `500` at the server boundary.

## Mapping controllers

A controller owns only the **direct leaves** of the map passed to
`createController`. Nested maps with their own actions need their own controller
and their own `router.map(...)` call:

```ts
router.map(routes, rootController);
router.map(routes.albums, albumsController);
router.map(routes.albums.edit, albumsEditController);
```

Direct handlers without a controller: `router.get("/health", () => new Response("OK"))`.

Consequences worth remembering:

- Controller middleware applies only to that controller's leaves, not to nested
  controllers.
- Router setup throws if a controller is missing an action for a leaf it owns.
- `rootController` handles `home`; it does not handle `albums.*`.

## Organizing route-owned code

```
app/actions/
├── controller.tsx          # routes
└── albums/
    ├── controller.tsx      # routes.albums
    ├── routes.ts           # albumRoutes (if the area owns its URLs)
    └── edit/
        ├── controller.tsx  # routes.albums.edit
        └── page.tsx        # route-local UI
```

Mirror the route map in the filesystem so each route owner is obvious from the
path. Route-local UI stays next to its controller; anything shared goes in `ui/`.
