# egui core concepts

All facts checked against egui 0.36.2 source (`~/.cargo/registry/src/*/egui-0.36.2/src/`) and
current docs.rs. Section refs point at the crate docs headings on docs.rs/egui/latest/egui/.

## Immediate mode, frame by frame

From "Understanding immediate mode" — `if ui.button("click me").clicked() { take_action() }`
runs every frame (~60/s). Per call egui:

- lays out the letters `click me` to size the button
- decides where on screen to place it
- checks hover/click at that location
- picks button colors from hover/click state
- pushes `Shape::Rect` and `Shape::Text` into this frame's shape list
- returns a `Response` carrying `.clicked()` for you to check

No widget is created and stored; the outputs are shapes plus a `Response`. Same for
`ui.add(egui::Slider::new(&mut value, 0.0..=100.0).text("My value"))`: egui reads `value`,
applies drag delta, and forgets it. **You** own state across frames.

Syntactic sugar chain (crate docs, "Misc"):

```
if ui.button("click me").clicked() { take_action() }
// == ui.add(egui::Button::new("click me")).clicked()
// == egui::Button::new("click me").ui(ui).clicked()
```

`pub trait Widget { fn ui(self, ui: &mut Ui) -> Response; }` — allocate space, interact,
paint, return `Response`. Builder pattern for widget construction, then the widget is
immediately discarded.

## The frame loop (integration contract)

From "Integrating with egui":

```rust
let mut ctx = egui::Context::default();
loop {
    let raw_input: egui::RawInput = gather_input();
    let full_output = ctx.run_ui(raw_input, |ui| {
        egui::CentralPanel::default().show(ui, |ui| {
            ui.label("Hello world!");
            if ui.button("Click me").clicked() { /* take action */ }
        });
    });
    handle_platform_output(full_output.platform_output);
    let clipped = ctx.tessellate(full_output.shapes, full_output.pixels_per_point);
    paint(full_output.textures_delta, clipped);
}
```

Verified signatures: `Context::run_ui(&self, new_input: RawInput, impl FnMut(&mut Ui)) -> FullOutput`
and `Context::run_logic(&self, &RawInput, impl FnOnce<&Self>) -> LogicOutput` (a logic-only tick
with no UI). Reference GL renderer: `crates/egui_glow/src/painter.rs`.

An integration must, each frame: gather input -> call app GUI code -> handle egui's output
(cursor changes, paste, texture allocations) -> paint the triangle mesh.

## Sense, input priority, one-frame lag

- Each widget has a `Sense` (click and/or drag). A `Button` has `Sense::click` only, so a drag
  on it falls through to the widget behind it — that is what makes dragging a `ScrollArea`
  work (important on touch) as long as you don't drag a drag-sensitive widget like a `Slider`.
- When widgets overlap, the LAST added one is on top and gets input priority.
- Interaction logic runs at the START of a frame from the previous frame's output. A widget
  that just appeared cannot be clicked in the same frame.
- You can query interaction before adding a widget if you know its `Id`
  (`Ui::next_auto_id` + `Context::read_response(id) -> Option<Response>`), which is useful for
  styling or responding before the widget is drawn.

## IDs

- egui tracks widgets frame-to-frame with `Id`; `IdSalt` uniquely identifies a child widget
  within a parent.
- Some state IS retained: window positions/sizes, scroll offsets. By default windows use their
  title as the ID, so two windows with the same title — or one with a dynamic title — need an
  explicit other ID source.
- Interaction IDs (which slider is being dragged) are auto-generated, so two buttons with the
  same name are fine. This differs from Dear ImGui.
- `IdMap<V>` / `IdSet` are HashMap/HashSet optimizations assuming `Id` has good entropy.

## Multi-pass (first-frame jitter)

- Default: one pass per frame. `Context::request_discard(reason)` asks for another pass;
  `Options::max_passes` bounds it. Verified signature takes a reason:
  `pub fn request_discard(&self, reason: impl Into<Cow<'static, str>>)`.
- Why it exists: `Grid` needs all column widths before placing widgets but can only guess on
  the first frame; it calls `request_discard` so the wrong placement is never visible.
- Cost: an extra CPU pass, so egui only does this rarely. This addresses the fundamental
  immediate-mode paradox: you must decide where to show a window before you know its size.
- `Window`s and grid layouts otherwise store size and use it next frame (one frame of lag /
  possible flicker the first frame). For "atomic" widgets (buttons, labels) egui knows the size
  up front, so centering needs no workaround.
- Tracking: `RepaintCause` records who called `request_repaint`/`request_discard`.

## Coordinates and colors

- Origin `(0.0, 0.0)` top-left; +X right, +Y down.
- Units are logical points; physical pixels = points * `pixels_per_point` (e.g. 2.0 on a
  HiDPI screen). Positions/sizes: `Pos2`, `Vec2`, `Rect`, `Rangef` (`min..=max`).
- Angles are radians, clockwise, measured from the +X axis.
- Colors are premultiplied alpha unless stated otherwise: `Color32` (32-bit), `Rgba`
  (0..=1 linear, premultiplied), `hex_color!("#RRGGBB")` macro (feature `color-hex`).
- Helpers: `pos2`, `vec2`, `lerp`, `remap`, `remap_clamp`, `warn_if_debug_build`.

## Context locking model

- `Context` uses a single `RwLock` for short locks on each access, to keep things transactional
  and allow parallel UI logic. Instead of guards, egui hands you closures:
  `ctx.input(|i| i.key_down(Key::A))`. Doing it manually risks double-locking -> deadlock.
- `ui.scope(|ui| { ... })` creates a temporary `Ui` whose style/spacing changes are reverted at
  the end of the closure.

## Persistence of egui's own memory

- `Memory` holds what egui keeps between frames (window positions, scroll, open/closed state).
- `Options` holds global options you may read/write; `persist_egui_memory()` (eframe) toggles
  whether egui memory is written to storage.
- `InputState` is refreshed every frame; `PlatformOutput` is the non-rendering half of what
  egui emits; `FullOutput` is the whole thing (shapes + platform_output + textures_delta +
  pixels_per_point).

## Repainting

- egui only repaints when there is interaction (mouse movement) or an animation. An idle app
  costs nothing.
- `ctx.request_repaint()` forces a redraw.
- `ViewportEvent` / `ViewportCommand` drive native windows (multiple viewports = multiple OS
  windows). Cancel a close with `ViewportCommand::CancelClose` after checking
  `ctx.input(|i| i.viewport().close_requested())`.
