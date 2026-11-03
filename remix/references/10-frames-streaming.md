# Frames and Streaming UI

Source: `/streaming-ui-with-frames`. A `<Frame>` renders another route's HTML inside
the current page: it has a `src`, the route returns HTML, and Remix reconciles that
HTML into the live DOM (not an iframe), so focus, input values, and client-entry
state survive a reload.

## When a frame is right

Components render synchronously — there are no async components, and data loading
happens in actions. A frame is how one region gets its own action and data loading.
Reach for one only when the region:

- can arrive after the surrounding page,
- must reload independently after a mutation,
- is rendered by several pages, or
- has data/error responses that belong to a separate request.

Otherwise use ordinary composition plus whole-page navigation.

## Route + action

```ts
// app/routes.ts
albums: route("/albums", {
  show: get("/:albumId"),
  recommendations: get("/:albumId/recommendations"),
  edit: form("/:albumId/edit"),
}),
```

The frame action renders **only the region** — no `Document` shell:

```tsx
async recommendations(context) {
  let album = await getAlbum(context.params.albumId);
  if (!album) return new Response("Album not found", { status: 404 });
  return context.render(<AlbumRecommendations albums={await getRecommendations(album)} />);
}
```

```tsx
<Frame src={routes.albums.recommendations.href({ albumId: album.id })} />
```

Without `fallback` the frame is blocking: Remix waits for that response before sending
any HTML. The browser still gets one complete page.

## Stream a fallback first

```tsx
<Frame src={...} fallback={<p>Loading recommendations…</p>} />
```

The fallback ships in the initial HTML; the region's HTML streams in and replaces it.
Use a fallback when the page is useful before the region arrives; keep it blocking when
the page does not make sense without it. A fallback is loading UI, not a generic error
boundary — the frame resolver and app error handling decide failures.

## Server-side resolution

Frames resolve through `render()` from `remix/middleware/render`:

```ts
createRouter({
  middleware: [render({ assets, onError(error) { console.error(error); } })],
});
```

It gives actions `context.render(...)`, streams trees, and sends frame requests back
through the same router. It forwards same-origin request headers needed by frame
routes, strips body/transport headers from internal GETs, follows redirects, cancels
pending frame work when the outer request is canceled, and resolves client entries via
the asset server.

`renderWith(...)` when you need a different renderer or response type.
`renderToString()` from `remix/component/server` when code needs the whole HTML value
before continuing (email preview, embedded fragment). Prefer `context.render` for pages:
it streams, supports client entries, and defers fallback frames.

## Browser resolution

`run()` installs a default resolver: fetches same-origin HTML, follows redirects,
preserves form method/encoding, cancels on removal or supersession, and keeps the
redirect destination so the URL updates after a form saves. Pass a custom `resolveFrame`
to `run()` for different encoding or deploy-pinning headers; start from a copy of the
default `fetch` call.

**Remix does not sanitize returned HTML before reconciling it.** Same-origin
user-generated HTML is not implicitly safe.

## Named frames and reloads

```tsx
<Frame name="album-recommendations" src={...} fallback={...} />
```

```ts
await handle.frame.reload();                              // containing frame
await handle.frames.get("album-recommendations")?.reload(); // by name (undefined if unmounted)
await handle.frames.top.reload();                          // whole document
```

After a reload, matching client entries keep setup state and receive current server
props.

## Forms and links targeting frames

```tsx
<form action={routes.albums.recommendations.href({ albumId })} method="get" data-rmx-target="album-recommendations">
  <button type="submit">Refresh recommendations</button>
</form>
```

No client entry or submit handler needed. Before `run()` this is a normal document
navigation; native constraint validation and the `submit` event run before
interception; submit-button values win over form values.

Navigation attributes: `data-rmx-target`, `data-rmx-src`, `data-rmx-history`,
`data-rmx-reset-scroll`, `data-rmx-reset-focus`, `data-rmx-document`.

- Default resolver sends `X-Remix-Frame: true` on every frame request and
  `X-Remix-Target` for named frames, so a route serving both a page and a frame can branch.
- Non-GET forms keep method, body, and encoding; the action should return frame HTML
  for frame requests and its normal document response/redirect otherwise.
- Non-GET to the current URL replaces history; GET or a different URL pushes. Override
  with `data-rmx-history`.
- A link can keep its public `href` while filling a frame from `data-rmx-src`; the
  address bar moves to `href`, and `data-rmx-prefetch` works on that source+target.

## Coordinating a mutation with a separate frame

When the mutation response and the region are different requests, intercept the
native form, POST its `FormData`, then reload the other frame:

```tsx
mix={on("submit", async (event, signal) => {
  let form = event.currentTarget;
  event.preventDefault();
  let response = await fetch(form.action, { body: new FormData(form), method: form.method, signal });
  if (signal.aborted) return;
  if (!response.ok) { /* render validation/request error */ return; }
  await handle.frames.get("album-recommendations")?.reload();
})}
```

Prefer `data-rmx-target` whenever the form action itself returns the target region's HTML.

## Choose per-region frames or whole-page navigation

- **Whole-page navigation** (start here): regions are ordinary components, links/forms
  reload the top frame, every action returns a complete document, route code stays in
  one place. Cost: every interaction re-renders the whole page server-side.
- **Per-region frames**: only that region renders/reloads. Cost: indirection — you
  follow `src` to find what renders, and shared routes must distinguish frame requests.

## Frames without a server (SPA)

```tsx
import { createRouter } from "remix/router";
import { render, run } from "remix/spa";

const router = createRouter({ middleware: [render()] });
router.map(routes, controller);
const app = run(router, { fallback: <p>Loading…</p> });
await app.ready();
```

Two changes: `render()` from `remix/spa` sends the tree straight to the browser runtime
(pass it a function to wrap every route in a layout), and `run(router)` resolves the URL
and later frame navigations by calling `router.fetch(...)` in the page. Routes and
controllers are shared unchanged; infrastructure differs — actions read a browser store
or call an API instead of opening a database.

## Failures and cancellation

`onError` on the server renderer and the app's `error` event in the browser are
reporting hooks. The default resolver renders HTML validation responses (`400`), but
reports `500`+ and non-HTML errors through `error`. If a deferred frame fails after its
fallback was sent, the server cannot replace the page — report it and keep the page
usable. Pass `request.signal` through server frame work; a custom resolver should
forward its cancellation signal to `fetch()`.
