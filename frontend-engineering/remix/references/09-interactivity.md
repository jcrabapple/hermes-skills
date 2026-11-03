# Interactivity and Hydration

Source: `/interactivity`. Server-render everything; hydrate only what needs a live
browser. `run()` is not a second router — requests still hit route actions.

## Progressive enhancement first

Start with a real `<form action={routes.x.action.href(...)} method="post">` and real
`<a href>` values. Without JS the browser posts/navigates normally. Only then add
client behavior that intercepts the same submission or navigation. A component that
only needs JS for one control should not drag the page into browser code.

## clientEntry: the hydration boundary

```tsx
export const AlbumEditForm = clientEntry(
  import.meta.url,
  function AlbumEditForm(handle: Handle<{ album: Album }>) { /* ... */ },
);
```

- First argument identifies the module; with `import.meta.url` the export name is the
  function's name, so **name the function the same as the export**.
- On the server the output is wrapped in `<!-- rmx:h:... -->` / `<!-- /rmx:h -->`
  comment ranges (no wrapper element) and props are serialized into the page.
- In the browser, `run()` finds each range, `import()`s the module, and hydrates the
  existing DOM in place.
- Each entry hydrates independently. A nested entry can read its ancestor's component
  context; **siblings do not share context**. Pass props or connect through a plain
  TS module.
- Props must be serializable: strings, numbers, booleans, `null`, `undefined`, plain
  objects/arrays, JSX elements. No functions, class instances, or DB records.
- Keep the database, authenticated user, and request context on the server; pass
  initial data and route URLs only.

Files must live under an allowed `public/` directory to be served to the browser.

## Browser entry with run()

```ts
import { detectMultipleImportMapSupport, importModule, preloadShim } from "remix/multiple-import-maps-polyfill";
import { run } from "remix/component";

let app = run({
  async loadModule(moduleUrl, exportName) {
    let module = await importModule(moduleUrl);
    let Component = module[exportName];
    if (typeof Component !== "function") throw new Error(`Unknown component: ${moduleUrl}#${exportName}`);
    return Component;
  },
  async processClientEntryPreloads(preloads) {
    if (await detectMultipleImportMapSupport()) return preloads;
    preloadShim(preloads);
    return [];
  },
});

app.addEventListener("error", (event) => console.error("Component error:", event.error));
await app.ready();
```

Lifecycle: `app.ready()` after initial hydration, `app.flush()` to apply pending
updates synchronously (tests/integrations), `app.dispose()` to remove components and
listeners. `run()` also installs the default frame resolver.

## Client-only roots

`createRoot(container)` for a tree with no server-rendered markup (imperative widget
in someone else's DOM): `root.render(<SupportWidget />)`, `root.flush()`,
`root.dispose()`. Keep it out of normal page UI, where users would wait for JS.

## State and updates

```tsx
function Counter(handle: Handle<{ initialCount: number }>) {
  let count = handle.props.initialCount;
  return () => (
    <button mix={on("click", () => { count++; handle.update(); })} type="button">Count: {count}</button>
  );
}
```

- Remix does not own state. Change the variable, then call `handle.update()`; that is
  the only render signal. Forgetting it means nothing visibly changes.
- Calling `handle.update()` during setup warns and skips; during render, or before the
  first commit from outside setup, it throws. Use `queueTask` for work render discovers.
- `handle.update()` returns a promise resolving to an `AbortSignal`; await it when the
  next step needs the new DOM (`await handle.update(); input.focus();`).
- `handle.queueTask(task)` runs during the commit after the next update — use it for
  DOM measurement, scrolling, and post-render work.
- After removing the focused element, restore focus to the opener for keyboard and
  screen-reader users.

## Events with on()

```tsx
<form mix={on("submit", (event) => { event.preventDefault(); let data = new FormData(event.currentTarget); })}>
```

`on(type, handler, capture?)` types `event.currentTarget` from the host element. Prefer
native elements and native events (a button's `click` already covers pointer, touch,
Enter, Space; a form's `submit` covers its button and Enter). Only call
`preventDefault()` when the enhanced path really finishes the browser's job. Give
window/document listeners started by an interaction their own cleanup signal.

## Controlled vs uncontrolled inputs

Prefer uncontrolled (`defaultValue`). Control an input only when something besides
typing changes its value (reset button, generated value, live formatting); then
`value={state}` and update state in `on("input")`. Otherwise read the value from the
event or `FormData` on submit.

## The mix prop

`mix` attaches behavior/styles to one host element, in array order:

| Mixin | Job |
|---|---|
| `on(...)` | Typed event handler |
| `ref(...)` | Runs on insertion, supplies a cleanup signal |
| `attrs(...)` | Default attributes without overriding explicit props |
| `link(...)` | Client navigation + link semantics on a non-anchor |
| `css(...)` | Static generated CSS |

Components compose the tree; mixins compose behavior on one element. Adding a tooltip,
menu trigger, and click handler to a button means three mixins, not three wrappers.
`on(...)` handlers for the same event run in array order, so
`event.stopImmediatePropagation()` stops later ones.

## Refs, global events, cleanup

`ref((node, signal) => ...)` runs on insert, not every update. Tie observers and
element-owned listeners to `signal` (aborts when that node is removed). For targets
outside the tree (`window`, `document`, media queries) use native `addEventListener`
inside a `queueTask` with `{ signal: handle.signal }`, so setup never touches browser
globals during server rendering. Shorter-lived listeners get their own
`AbortController`, also aborted from `handle.signal`.

## Async and cancellation

| Signal | Aborts when | Good for |
|---|---|---|
| 2nd arg to an `on(...)` handler | Same handler runs again, or element removed | Search/type-ahead where latest wins |
| Queued-task argument | Component renders again or disconnects | Prop-keyed loading, post-render DOM work |
| `handle.signal` | Component disconnects | Component-lifetime timers, global listeners |

Pass the narrowest signal to `fetch({ signal })` and check `signal.aborted` after any
await that cannot take it. This is how a slow response for an old query never
overwrites newer results.

## Application logic outside components

Component state is for UI (open/closed, focus, pending). Application data and rules
belong in plain TypeScript the component calls, e.g. a model extending
`TypedEventTarget<{ change: Event }>` from `remix/component`:

```ts
cart.addEventListener("change", () => handle.update(), { signal: handle.signal });
```

Create a shared model at the nearest shared client boundary and provide it through
component context; never pass a class instance through `clientEntry` props.

## Client navigation

Keep real anchors; after `run()` the runtime enhances same-origin navigations via the
browser Navigation API. Cross-origin links, downloads, and uninterceptable
navigations stay normal document requests.

- `navigate(href, options)` for programmatic navigation.
- `link(href, options)` for a non-anchor host (`role="link"`, focusable, Enter and
  modifier-key activation, `aria-disabled`); it accepts `src`, `target`, `history`,
  `resetScroll`, `resetFocus`.

HTML attributes on anchors/forms:

| Attribute | Effect |
|---|---|
| `data-rmx-target` | Named frame to reload |
| `data-rmx-src` | URL to fetch for that frame (same-origin only) |
| `data-rmx-history="push\|replace"` | History behavior |
| `data-rmx-reset-scroll="manual"` | Keep scroll position |
| `data-rmx-reset-focus="manual"` | Skip automatic focus reset |
| `data-rmx-document` | Opt out of interception (full document navigation) |

`resetScroll`/`resetFocus` also accept `"after-transition"` (default); booleans still
map (`true` → after-transition, `false` → manual). If a named target is not mounted,
the browser does a document navigation. Back/forward traversal reloads the destination
document rather than reconciling stale frames. Top-frame reconciliation means a client
entry rendered in the same place keeps local state while receiving new server props.

## Prefetch

`data-rmx-prefetch="intent"` (hover/focus/pointer press) or `"viewport"` (aggressive).
Remix fetches destination HTML to discover JS/CSS/image/font preloads without running
its code; navigation reuses fresh HTTP-cache entries. Imperative: `prefetch(href, { target })`
from `remix/component`. Only prefetch GETs that are safe to make speculatively.

## Enhancing forms with fetch

Once `run()` is active, same-origin forms already submit as frame navigations. Write a
`submit` handler only for behavior that path lacks (e.g. showing an error response
inline):

```tsx
mix={on("submit", async (event, signal) => {
  let form = event.currentTarget;
  event.preventDefault();
  pending = true; handle.update();
  let response = await fetch(form.action, { body: new FormData(form), method: form.method, signal });
  if (signal.aborted) return;
  if (!response.ok) { error = await response.text(); if (signal.aborted) return; pending = false; handle.update(); return; }
  await navigate(response.url, { history: "replace" });
})}
```

Pick the synchronization boundary deliberately: normal submit for a document
navigation; `fetch` when you need pending/inline error UI; JSON when a browser model
owns the data and no server-rendered region changes; polling for independently
changing data; frame reload for one region.

## Pending and optimistic UI

A `pending` flag in setup scope covers disabled controls, labels, progress, and
double-submit prevention. Optimistic UI belongs in the model that owns the data, with
an explicit recovery policy. Use it for reversible, predictable changes (toggles,
reordering, adding a known item); wait for the server when it picks the final value,
performs something destructive, or can reject in ways the user must resolve.

## Custom event mixins

Use `on(...)` with native events normally. Create a mixin (`createMixin<HTMLElement>((handle) => ...)`
returning `<handle.element mix={[...]} />`) only when several components need the same
multi-event interaction (long press, gesture). Keep state in setup scope, dispatch one
semantic typed event, namespace the name (`app:longpress`), and extend
`HTMLElementEventMap` so `on("app:longpress", ...)` is typed.
