# App Anatomy (chapter 1: Getting Started)

Source: `/start-here`. Covers scaffold, file layout, the request path, and the
end-to-end feature walkthrough that every later chapter builds on (album store
example with `/albums/:albumId`).

## Scaffold

```bash
npx remix new my-remix-app
cd my-remix-app && npm i
npm run dev      # http://localhost:44100
```

`package.json` has exactly one runtime dependency:

```json
{ "name": "my-remix-app", "private": true, "type": "module", "dependencies": { "remix": "^3.0.0" } }
```

The starter ships an Agent Skill folder, a home page of copyable agent prompts,
and the docs: `node_modules/remix/INDEX.md` indexes the guides and every package
README for the installed version. Tell an agent to read those, not to recall an
older Remix.

## File layout

```
my-remix-app/
├── server.ts                  # runtime entrypoint (Node: http + createRequestListener)
└── app/
    ├── routes.ts              # route definitions, route map, URL helpers
    ├── router.ts              # middleware, routes, controller mapping, AppContext
    ├── middleware/            # request middleware and context providers
    ├── actions/               # controllers, route actions, route-local UI
    │   ├── controller.tsx     # root route controller
    │   ├── document.tsx       # app document shell
    │   └── public/
    │       └── entry.ts       # starts the browser runtime
    ├── ui/                    # shared views, layouts, components
    └── assets.ts              # asset server config + entry hrefs
```

Rule of thumb: route-local UI lives beside its controller (`actions/albums/edit/`),
components shared across route areas live in `ui/`. Browser-reachable source
lives in a `public/` directory beside its narrowest owner, so the server/browser
boundary is visible in the path.

## Request path

```
HTTP request
  → server.ts (adapter: Node request → Web Request)
  → app/router.ts router.fetch(request)
  → router middleware
  → route match against app/routes.ts
  → controller middleware → action middleware
  → action in app/actions/**
  → Web Response (HTML from components, or JSON/redirect/file/stream/error)
```

`server.ts` stays thin:

```ts
import * as http from "node:http";
import { createRequestListener } from "remix/node-fetch-server";
import { router } from "./app/router.ts";

const server = http.createServer(createRequestListener(router.fetch));
server.listen(44100, () => console.log("Server listening on http://localhost:44100"));
```

## Walkthrough: one feature across the stack

The docs' teaching sequence is: route → server-rendered page → form action →
hydrated component. Reproduce that order when explaining Remix to anyone.

**1. Route** (`app/routes.ts`)

```ts
import { form, get, route } from "remix/routes";

export const routes = route({
  assets: get("/assets/*path"),
  home: "/",
  albums: { show: get("/albums/:albumId"), edit: form("/albums/:albumId/edit") },
});
```

`routes.albums.show.href({ albumId: "thriller" })` → `/albums/thriller`.

**2. Controller** (`app/actions/albums/controller.tsx`)

```tsx
import { createController } from "remix/router";
import { routes } from "../../routes.ts";

export default createController(routes.albums, {
  actions: {
    async show(context) {
      let album = await getAlbum(context.params.albumId);
      if (album === undefined) return new Response("Album not found", { status: 404 });
      return context.render(<AlbumPage album={album} />);
    },
  },
});
```

Start with `new Response(...)` and upgrade to `context.render(...)` once the
`render()` middleware is installed — that is the smallest visible step from
"HTTP handler" to "page".

**3. Page component** (`app/actions/albums/show-page.tsx`)

```tsx
import type { Handle } from "remix/component";
import { Document } from "../document.tsx";

export function AlbumPage(handle: Handle<{ album: Album }>) {
  return () => {
    let { album } = handle.props;
    return (
      <Document title={`${album.title} — Albums`}>
        <main mix={css({ maxWidth: "44rem", margin: "0 auto", padding: "4rem 1.5rem" })}>
          <p mix={css({ color: "#666" })}>{album.artist} · {album.year}</p>
          <h1>{album.title}</h1>
        </main>
      </Document>
    );
  };
}
```

**4. Form action** (`form(...)` gives `index` for GET, `action` for POST at the
same URL). The `index` action loads the album and renders the edit page; the
`action` handler parses `context.formData`, applies the change, and redirects.
Map the nested map separately: `router.map(routes.albums.edit, albumsEditController)`.

**5. Hydrated component.** Move the form file into `actions/albums/edit/public/`
and wrap it:

```tsx
export const AlbumEditForm = clientEntry(
  import.meta.url,
  function AlbumEditForm(handle: Handle<{ album: Album }>) { /* ... */ },
);
```

`clientEntry` renders on the server, serializes props, and hydrates in the
browser once `run()` starts. The page itself stays server-only.

## Orientation checklist for an existing app

- `app/routes.ts` — the URL contract and typed `href()` helpers.
- `app/router.ts` — the middleware stack and every `router.map(...)` call.
- `app/actions/**` — one controller per route map, `public/` beside it for
  hydrating files.
- `app/assets.ts` — `createAssetServer` config, allow lists, base path.
- `server.ts` — runtime only (port, TLS, shutdown, proxy trust).

Use `npx remix routes` (or `remix routes --table --verbose --json`) to see which
controller owns each method/pattern instead of guessing from filenames; missing
owning files are marked `[missing]`.
