# egui FAQ and toolkit decisions

Distilled from the README FAQ and the crate docs. Load this when the question is "should I / how
do I..." rather than "what is the API".

## Should I use egui?

From "Who is egui for?": egui is the best choice when you want a simple way to create a GUI, or
want to add a GUI to a game engine. Specifically:

- Not Rust? egui is not for you.
- Want a native-looking interface? egui is not for you (stated non-goal).
- Want APIs that don't break on upgrade? egui isn't for you (yet) — breaking changes every release.
- Writing something interactive in Rust that needs a simple GUI? egui may be for you.

Immediate mode vs retained mode, in one line: in retained mode you create a button, add it to
the UI and install an on-click handler; in immediate mode you show the button and interact with
it every frame — `if ui.button("Save file").clicked() { save(file); }` — so there is no handler
to install and no reference to keep alive.

Advantages of immediate mode (README):

- No callbacks disrupting code flow; no lingering callback calling into something that is gone.
- GUI code lives in a plain function; no object exists just for the UI.
- No app-state/GUI-state desync, because the GUI shows the latest state immediately each frame.

Disadvantages:

- **Layout**: you must decide a window's position before knowing its size. Workarounds are
  last-frame size caching (one frame of lag/flicker) or an extra pass via
  `Context::request_discard` (extra CPU, so rare). Atomic widgets (buttons, labels) are sized
  up front and center without workarounds.
- **CPU**: full layout each frame; long scrollbacks are slow. Typical cost 1-2 ms/frame; only
  repaints on interaction/animation. Mitigate with smaller UIs, viewport-limited layout,
  `rayon` tessellation, or a custom allocator.
- **IDs**: some state (window positions, scroll) must be retained, so you seed a unique ID —
  by default the window title. Duplicate/dynamic titles need a different ID source. Widget
  interaction IDs are automatic, so duplicate button labels are fine.

## async / background work

Never `.await` in GUI code — the UI freezes, which is bad UX. Keep the GUI thread non-blocking
and talk to concurrent tasks with one of:

- channels (`std::sync::mpsc::channel`) — use `try_recv` so the GUI thread never blocks
- `Arc<Mutex<Value>>` (background thread writes, GUI thread reads)
- `poll_promise::Promise`
- `eventuals::Eventual`
- `tokio::sync::watch::channel`

## File dialogs

The async version of `rfd` supports both native and Wasm. Example app:
`https://github.com/woelper/egui_pick_file` (with a GitHub Pages demo).

## Accessibility / screen readers

- egui has optional AccessKit support (native accessibility APIs on Windows and macOS), enabled
  by default in eframe. See `https://accesskit.dev/`.
- Platforms AccessKit does not cover yet (including web) have an experimental built-in screen
  reader; in the web demo enable it under the "Backend" tab, or programmatically with
  `ctx.options_mut(|o| o.screen_reader = true)` (eframe feature `web_screen_reader`).
- The repo's `docs/accessibility.md` explains how labels, custom widgets, AccessKit and
  `egui_kittest` fit together. Original discussion: issue #167 — open new, specific issues.

## Non-latin text

Out of the box: latin, cyrillic, some emoji. For e.g. Asian characters, install your own
`.ttf`/`.otf` with `Context::set_fonts(FontDefinitions)` — also the answer to "how do I
customize fonts".

## Customizing the look

- Colors, spacing, fonts and sizes are the `Style`. In 0.36.2: `ctx.style_mut_of(Theme::Dark, |s| ...)`
  / `ctx.set_style_of(theme, style)` / `ctx.set_visuals_of(theme, visuals)`; per-`Ui` via
  `ui.style_mut()`, `ui.visuals_mut()`, or `ui.scope(|ui| ...)`.
- The README still calls this `Context::set_style`, which does not exist in 0.36.2 — check
  docs.rs before quoting an FAQ answer.
- The README notes styling is not yet as powerful as CSS (tracking issue #3284).

## egui vs eframe (FAQ)

`egui` is the 2D UI library for laying out and interacting with buttons, sliders, etc. It does
not know if it is on web or native. `eframe` is the framework with web and native integrations
that collect input and show things on screen — commonly used with `bevy_egui` when egui rides
inside an engine. App-facing API lives in `references/eframe-app.md`.

## Design conventions worth knowing

- Coordinates: screen space, `(0, 0)` top-left, logical points (may be many physical pixels).
- Colors: premultiplied alpha unless stated otherwise.
- Builder pattern for construction: `ui.add(Label::new("Hello").text_color(RED))`, with short
  helpers like `ui.label("Hello")` for common cases.
- Instead of begin/end pairs (error prone), egui uses `FnOnce` closures passed to a wrapper:
  `ui.horizontal(|ui| ...)`, `ui.scope(|ui| ...)`.
- The name is `egui`, pronounced "e-gooey" — don't write it as `EGUI`. It was called "Emigui"
  until 2020.

## Getting unstuck

- Examples: `examples/` in the repo; the web demo links to its own source.
- Docs: `https://docs.rs/egui`, `https://docs.rs/eframe`.
- Questions: GitHub Discussions (Q&A category) and the egui Discord — the README points there
  before anything else. Contributing: `CONTRIBUTING.md`.
- Community catalog: the repo wiki ("3rd party egui crates", "3rd party integrations").
- egui development is sponsored by Rerun (`https://app.rerun.io/`), a real-world showcase.
