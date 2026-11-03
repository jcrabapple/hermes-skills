# Forms and Mutations

Source: `/forms-and-mutations`. A mutation starts as a native HTML form posting to
a route action and is enhanced only after the browser runtime starts.

## Start native

`form("/albums/:albumId/edit")` pairs `index` (GET page) with `action` (POST) at
one URL, both handled by one controller. Render `<form method="post">` with named
inputs and a real `action` from `routes.*.href(...)`. Without JavaScript the
browser still posts and displays the response; `formData()` middleware parses the
body into `context.formData`.

## Return validation failures with the form

The page component takes optional `values` (what the user typed) and `issues` (the
schema's problems):

```tsx
interface AlbumEditPageProps {
  album: Album;
  values?: { title: string; artist: string; year: string };
  issues?: readonly Issue[];   // import type { Issue } from "remix/data-schema"
}
```

Per field: `defaultValue={values?.[name] ?? String(album[name])}`, plus
`aria-invalid={issue ? true : undefined}` and
`aria-describedby={issue ? errorId : undefined}`, and render `{issue && <p id={errorId}>{issue.message}</p>}`.

Use native constraints (`required`, `type="email"`, `min`, `pattern`) for instant
feedback, and `setCustomValidity()` inside a hydrated component for rules they
cannot express. Browser checks are an optimization: the action validates again.

## Parse and save

```ts
let parsed = s.parseSafe(albumForm, context.formData);
if (!parsed.success) {
  let album = await context.db.find(albums, context.params.albumId);
  if (album === null) return new Response("Album not found", { status: 404 });
  let values = { title: readText(context.formData, "title"), /* ... */ };
  return context.render(<AlbumEditPage album={album} values={values} issues={parsed.issues} />, { status: 400 });
}

await context.db.update(albums, context.params.albumId, parsed.value);
return redirect(routes.albums.show.href({ albumId: context.params.albumId }), 303);
```

- `readText()` is a display-only helper: `let v = formData.get(name); return typeof v === "string" ? v : ""` —
  it never feeds the database. `parsed.value` does, after trimming and coercion.
- Re-render on failure instead of redirecting: a redirect reloads the stored row
  and loses both the edits and the errors.
- Sensitive fields: return the field empty; ask the user to reselect files.
- Validation proves shape only. Also authorize the operation before writing.
- Log storage failures server-side and return a generic `500`; do not echo DB errors.

## Redirect after saving

`303 See Other` makes the browser GET the `Location` whatever the original method:

```
POST /albums/thriller/edit → update → 303 Location: /albums/thriller
GET  /albums/thriller      → render the saved album
```

Refresh then repeats the GET instead of resubmitting. To flash "Album saved", set
session flash data before redirecting (see `06-auth-sessions-security.md`).

## Pending feedback

Once `run()` boots, an eligible same-origin form submits as a frame navigation:
validation HTML renders into the page, redirects are followed, no full reload.

Hydrate **only the submit button** and listen to the containing frame:

```tsx
export const SaveButton = clientEntry(import.meta.url, function SaveButton(handle: Handle) {
  let pending = false;
  handle.frame.addEventListener("reloadStart", () => { pending = true; handle.update(); }, { signal: handle.signal });
  handle.frame.addEventListener("reloadComplete", () => { pending = false; handle.update(); }, { signal: handle.signal });
  return () => <button type="submit" disabled={pending}>{pending ? "Saving…" : "Save album"}</button>;
});
```

Why not a `submit` handler: a validation response re-renders the same form in
place, so `pending` set on submit never resets and the button sticks on "Saving…".
Use a `submit` handler only when you send the request yourself with `fetch()` and
can clear the flag when the response arrives.

## Other HTTP methods

HTML forms only send GET and POST. For PATCH/PUT/DELETE:

1. Declare the route shape: `form("/albums/:albumId/edit", { formMethod: "PATCH" })`.
2. Include `<input type="hidden" name="_method" value="PATCH" />` in the POST form.
3. Install `methodOverride()` from `remix/middleware/method-override` in the
   **router** middleware, immediately after `formData()`:

```ts
export const router = createRouter({
  middleware: [staticFiles("./public", { index: false }), loadDatabase(), formData(), methodOverride(), render({ assets })],
});
```

It rewrites `context.method` before route matching, so the PATCH route matches.
Putting it on the controller is too late to select the route. `context.request.method`
still reports the original POST.
