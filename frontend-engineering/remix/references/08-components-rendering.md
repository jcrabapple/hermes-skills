# Components and Rendering

Source: `/rendering-ui`. Pages are component trees rendered by `context.render(...)`
through the `render()` middleware. The model is identical on server and browser.

## The component model

```tsx
export function AlbumHeading(handle: Handle<{ artist: string; title: string }>) {
  // Setup: once per component instance.
  return () => (
    <header>
      <p>{handle.props.artist}</p>
      <h1>{handle.props.title}</h1>
    </header>
  ); // Render: initial render and every update.
}
```

- Setup returns the render function. Each JSX use creates its own instance and
  setup scope.
- Render returns a `RemixNode`: host elements, other components, strings, numbers,
  booleans, `null`, `undefined`, nested arrays, and fragments (`<>…</>`).
- No hooks, no `useState`, no effect array. State is closure variables.

## Handle

| Member | Behavior |
|---|---|
| `handle.props` | Stable object; values replaced before each render |
| `handle.id` | Stable instance id for `htmlFor`/ARIA wiring without an `id` prop |
| `handle.context` | `set(Catalog, value)` / `get(Catalog)` component context |
| `handle.update()` | Schedule a render; returns a promise (see below) |
| `handle.queueTask(task)` | Run after the next render reaches the DOM |
| `handle.signal` | `AbortSignal`, aborted on removal |
| `handle.frame`, `handle.frames` | Frame reload APIs |

Props detail: `let { props } = handle;` is safe, and `handle.props.title` is always
current. Destructuring a *property* in setup captures only the first value:
`let initialTitle = props.title` freezes it.

Local state lives in setup scope; derive the rest inside render. `key` must be
stable (IDs, not array indexes) so DOM, focus, typed values, and instance state
survive reordering.

## Component context

```tsx
type CatalogContext = { currency: "USD" | "EUR" };

export function Catalog(handle: Handle<{ children?: RemixNode }, CatalogContext>) {
  handle.context.set({ currency: "USD" });
  return () => handle.props.children;
}

export function AlbumPrice(handle: Handle<{ amount: number }>) {
  let catalog = handle.context.get(Catalog);   // typed by the provider
  return () => <span>{catalog.currency} {handle.props.amount.toFixed(2)}</span>;
}
```

`context.set(...)` does **not** schedule a render. For changing browser state, update
the provider or share a `TypedEventTarget` and let listeners update. Consumers must
read context inside render (not setup) to see new values.

## Server vs browser

| API | Server | Browser |
|---|---|---|
| Setup and render | Run | Run |
| `on(...)` handlers | Not attached | Run on event |
| `handle.update()` | **Throws** | Schedules a render |
| `handle.queueTask(task)` | No-op | Runs after next commit |
| `handle.signal` | Never aborted | Aborted on removal |

Keep `window`, `document`, `localStorage`, timers, and DOM reads out of setup and
render; put them in event handlers or queued tasks. A queued task's signal aborts
when the component renders again or disconnects:

```tsx
handle.queueTask(() => {
  if (handle.signal.aborted) return;
  let interval = setInterval(() => handle.update(), 1000);
  handle.signal.addEventListener("abort", () => clearInterval(interval));
});
```

## Rendering pages

```tsx
return context.render(<AlbumPage album={album} />, { status: 404, headers: { "Cache-Control": "no-store" } });
```

`context.render` comes from `render()` middleware installed once; it streams the tree
and resolves client entries via the asset server. Without that middleware the
property does not exist.

## Document shell

Every page renders inside one shared document component:

```tsx
export function Document(handle: Handle<DocumentProps>) {
  return () => {
    let { children, head, title = "Albums" } = handle.props;
    let { href, importMap, preloads } = scriptEntry;
    return (
      <html lang="en">
        <head>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width, initial-scale=1" />
          <title>{title}</title>
          {head}
          <ImportMap value={importMap} />
          {preloads.map((h) => <link key={h} rel="modulepreload" href={h} />)}
          <script type="module" src={href}></script>
        </head>
        <body>{children}</body>
      </html>
    );
  };
}
```

Put `title`, `meta`, `link`, and `style` in the explicit `<head>`; resolve the entry
href once in `app/assets.ts`. The renderer passes the tree to `createHtmlResponse()`,
which preserves or prepends `<!DOCTYPE html>` and sets
`Content-Type: text/html; charset=UTF-8` unless you supplied one.

## Styling

`css(...)` returns a generated class; attach it via `mix`. Supports pseudo-classes,
pseudo-elements, descendant/attribute selectors, and media queries with normal nesting.

```tsx
const cardStyle = css({
  border: "1px solid #d6d6d6",
  "&:hover": { borderColor: "#6d28d9" },
  "& .title": { marginBlock: "0 0.25rem" },
  "@media (max-width: 40rem)": { borderRadius: 0 },
});
```

- Use `style` for values that change every update (progress, coordinates, opacity,
  transforms). Putting them in `css()` generates a new rule per value.
- Prefer state selectors (`&:hover .title`, `&[aria-expanded="true"]`) over tracking
  hover/focus in JS: no render, works pre-hydration.
- Two `css()` styles setting the same property on one element: array order in `mix`
  does not decide the winner, so put variants behind a selector in one style.
- Server rendering collects, dedupes, and injects `<style data-rmx-style>` into the
  head, so styles arrive without waiting for JS.

Cascade layers: generated rules live in the `rmx` layer. Declare the full order once,
e.g. `@layer base, rmx, app;`. Layers before `rmx` are defaults generated styles can
override; layers after can override generated styles deliberately. **Unlayered CSS
outranks every layer.** Keep brand tokens in app-owned custom properties.

## Headless UI primitives

`@remix-run/ui` (separate package, unstable, not part of `remix`) supplies structure,
keyboard interaction, focus management, and state coordination for accordions,
comboboxes, listboxes, menus, popovers, selects, tabs, toggles. Import from subpaths
(`@remix-run/ui/accordion`) and provide all markup and styling. Interactive controls
must sit inside a `clientEntry(...)` boundary. Prefer a native element when it
already covers the behavior.

## Raw HTML

```tsx
<section innerHTML={unsafeHTML(handle.props.notesHtml)} />
```

Raw strings are rejected on `innerHTML` and iframe `srcDoc` so prop spreads cannot
inject markup. `unsafeHTML(...)` marks a string as authorized but does **not**
sanitize it. When `innerHTML` is present, `children` is ignored.

## HTML without the component runtime

For feeds, emails, or fragments: `html` from `remix/html-template` escapes
interpolations, composes nested `SafeHtml` without double-escaping, and pairs with
`createHtmlResponse`. `html.raw` is only for markup the app already trusts, never
user input.
