---
name: egui
description: Build native and web GUIs in Rust using immediate-mode UI.
version: 0.1.0
license: MIT
author: Hermes
metadata:
  hermes:
    tags: [Rust, GUI, eframe, Widgets]
---

# egui in Rust

`egui` is an immediate-mode GUI library for Rust: your UI code runs every frame and hands back
`Response` values, so there are no callbacks, no widget objects to keep alive, and no app-state
vs UI-state syncing. It does NOT do windowing, input, or rendering — an integration (`eframe` for
native + web, or an engine binding like `bevy_egui`) feeds it `RawInput` and paints the triangle
mesh it emits. `egui` itself is `unsafe`-free with minimal dependencies; `eframe` carries the
heavy ones (`winit`, `image`, graphics, clipboard).

Everything below was checked against the **egui/eframe 0.36.2** sources on disk and docs.rs, and
a sample `eframe::App` was compiled with `cargo +1.95.0 check`. This library changes API nearly
every release: when README, docs, and source disagree, the source in
`~/.cargo/registry/src/*/egui-0.36.2/src/` wins.

## When to Use

- "egui example", "eframe app", "Rust GUI", "immediate mode UI", "Rust desktop app that also
  runs in a browser"
- Interactive tools and overlays where 60 Hz layout responsiveness matters
- Adding a UI to a game engine (`bevy_egui`, `three-d`, `egui-miniquad`, ...)
- **Skip it when**: the app isn't Rust, the UI must look OS-native, or you need APIs to stay
  stable across upgrades — egui breaks things on purpose (its non-goals include "native looking
  interface" and "most powerful GUI library").

## Prerequisites

- Rust **1.95.0 or later** (egui's stated requirement). This machine's default `stable` is
  1.93.1, so either prefix commands with `+1.95.0` (that toolchain IS installed) or run
  `rustup update stable`.
- Web builds: `rustup target add wasm32-unknown-unknown` (not installed here) plus
  `wasm-bindgen` for the JS glue; the `eframe_template` repo wires that up.
- Native Linux build deps for the demo/wgpu backend:
  - Debian/Ubuntu: `sudo apt-get install -y libclang-dev libgtk-3-dev libxcb-render0-dev libxcb-shape0-dev libxcb-xfixes0-dev libxkbcommon-dev libssl-dev`
  - Fedora: `dnf install clang clang-devel clang-tools-extra libxkbcommon-devel pkg-config openssl-devel libxcb-devel gtk3-devel atk fontconfig-devel`
  These are integration-only; egui itself is platform-agnostic.

## How to Run

- Build the compile-verified sample: copy this skill's `templates/eframe-app/` into a scratch
  directory, then run `cargo +1.95.0 run` through the `terminal` tool.
- Run the official demo app: `cargo run --release -p egui_demo_app`
- Live demo: https://www.egui.rs/#demo · crate docs: https://docs.rs/egui · framework: https://docs.rs/eframe
- Look up API detail with `web_extract` on `https://docs.rs/egui/latest/egui/<path>`, or with
  `read_file` directly against the vendored source under `~/.cargo/registry/src/*/egui-0.36.2/src/`.
- Starting point for a real app: https://github.com/emilk/eframe_template

## Quick Reference

```
- Cargo: eframe = { version = "0.36", default-features = false, features = ["glow","persistence","x11","wayland"] }
- Start native: eframe::run_native(title, eframe::NativeOptions::default(), Box::new(|cc| Ok(Box::new(MyEguiApp::new(cc)))))
- Start simple: eframe::run_ui_native(...)   |   own event loop: eframe::create_native(...)
- Required on eframe::App: fn ui(&mut self, ui: &mut egui::Ui, frame: &mut eframe::Frame)
- Optional App hooks: logic(ctx, frame)  save(storage)  on_exit(gl)  auto_save_interval()
                      clear_color()  persist_egui_memory()  raw_input_hook(ctx, raw_input)
- Start web: eframe::WebRunner::new().start(canvas, eframe::WebOptions::default(), creator).await
- Bare frame loop: ctx.run_ui(raw_input, |ui| ...) -> FullOutput -> ctx.tessellate(shapes, pixels_per_point)
- Add a widget: ui.add(w) -> Response;   trait Widget { fn ui(self, ui: &mut Ui) -> Response }
- Panels: egui::Panel::left(id) / ::right / ::top / ::bottom, then .show(ui, |ui| ...)
          egui::CentralPanel::default().show(ui, |ui| ...)   // ALWAYS added last
- Containers: Window  ScrollArea  Resize  Frame  Area  Modal  Popup  ComboBox  Scene  Sides
              CollapsingHeader  Grid  menu (popup / context menu / menu bar)
- Widgets: Button  Checkbox  DragValue  Hyperlink  Image  Label  Link  ProgressBar  RadioButton
           Separator  Slider  Spinner  TextEdit  (+ color_picker module)
- Theme (dark and light are separate styles): ctx.style_mut_of(Theme::Dark, |s| ...)
           ctx.set_style_of(Theme, Style)   ctx.set_visuals_of(Theme, Visuals)   ctx.set_theme(...)
           scoped: ui.scope(|ui| ...)   ui.style_mut()   ui.visuals_mut()
- Fonts: ctx.set_fonts(FontDefinitions)    // default fonts = latin + cyrillic + emoji only
- Passes / repaint: ctx.request_discard(reason)   ctx.request_repaint()   Options::max_passes
- Persistence (feature "persistence"): eframe::get_value / eframe::set_value (RON), APP_KEY,
           NativeOptions::persistence_path; web stores to Local Storage
- Renderer pick: NativeOptions::renderer, WebOptions::renderer, WebOptions::wgpu_options
- Debug env vars: EFRAME_SCREENSHOT_TO (feature __screenshot),
           EGUI_INSPECTION / EGUI_INSPECTION_ADDR (feature inspection)
- Demo: cargo run --release -p egui_demo_app   |   web: cargo build --target wasm32-unknown-unknown
```

## Procedure

1. Copy `templates/eframe-app/` (relative to this skill's directory) into a new folder.
2. Implement `eframe::App`: put state in the struct, draw in `fn ui(&mut self, ui, frame)`.
   Customize fonts/theme in `MyEguiApp::new(cc)` via `cc.egui_ctx`.
3. Build/run through the `terminal` tool: `cargo +1.95.0 run`. On Linux, install the deps
   listed under Prerequisites if the link step fails.
4. Structure the frame: `Panel::left("sidebar").show(ui, ...)` for the chrome, then
   `CentralPanel::default().show(ui, ...)` LAST. The first panel added is the outermost.
5. For web: `rustup target add wasm32-unknown-unknown`, then
   `cargo build --target wasm32-unknown-unknown` plus `wasm-bindgen` for JS glue.
6. For persistence, enable the `persistence` feature and use `eframe::get_value`/`set_value`.

## Mental models

1. **Every frame re-runs your UI code.** `if ui.button("Save").clicked() { ... }` lays out the
   label, hit-tests it, pushes shapes, and returns a `Response` — roughly 60 times a second.
   No button object is created or stored anywhere.
2. **You own all persistent state.** `Slider::new(&mut value, 0.0..=100.0)` displays and mutates
   YOUR `value`; egui forgets it instantly. State lives in the `App` struct.
3. **`egui` != `eframe`.** `egui` does not know whether it is on the web. `eframe` is the
   framework that owns input, rendering, persistence, and the event loop.
4. **Interaction is decided one frame late.** Hit-testing runs at the start of the frame using
   the previous frame's output, so a widget that just appeared cannot be clicked the same frame.
   `ctx.read_response(id)` can read interaction for a known `Id` before you add the widget.
5. **Size is needed before layout, which needs size.** The classic immediate-mode paradox:
   egui caches last-frame sizes for windows and grids (one-frame jitter) and can take a second
   pass via `ctx.request_discard(reason)`; `Grid` does this itself. Most frames stay
   single-pass.
6. **IDs: yours for containers, egui's for widgets.** Window positions key off the window
   title, so two windows with the same or a dynamic title need explicit `Id`s. Two `Button`s
   with the same label are fine — interaction IDs are auto-generated (unlike Dear ImGui).
7. **Coordinates are logical points.** Origin top-left, +X right, +Y down, radians clockwise
   from +X; `pixels_per_point` maps points to physical pixels on HiDPI. Colors are premultiplied
   alpha unless stated otherwise.
8. **`Context` sits behind one `RwLock`.** Read through closures (`ctx.input(|i| ...)`); never
   hold locks manually — double-locking deadlocks.

Decision rules:

- Web + native from one codebase -> `eframe`. UI inside an engine -> engine integration.
  Custom renderer -> the `RawInput` -> `run_ui` -> `tessellate` loop (see
  `references/backends-integrations.md`).
- Huge scrollback and very long lists are the main CPU cost (typical budget: 1-2 ms/frame).
  Lay out only what is visible. egui repaints only on interaction or animation.
- Background work must never `.await` inside UI code: use a channel with `try_recv`,
  `Arc<Mutex<T>>`, `poll_promise::Promise`, or `tokio::sync::watch`.
- A resizable panel/window that shrinks back after you drag it -> wrap contents in
  `ScrollArea` / `Window::vscroll`, use `Layout::top_down_justified(Align::Center)`, or call
  `ui.allocate_space(ui.available_size())` as the LAST line in the body.

## Reference files

Load on demand with `skill_view(name="egui", file_path="references/<file>")`. Each costs nothing
until a question actually needs it:

- `references/core-concepts.md` — frame loop, `Response`/`Sense`/`Widget`, IDs, multi-pass,
  coordinate system. Load when reasoning about interaction, repaints, or a layout paradox.
- `references/widgets-layout.md` — widget + container inventory with signatures, layout and
  sizing snippets, fonts and theming. Load when writing UI code or picking a container.
- `references/eframe-app.md` — full `App` trait surface, entry points, `CreationContext`,
  feature flags, persistence, web build. Load when scaffolding or wiring up a real app.
- `references/backends-integrations.md` — integration contract, official/3rd-party backends,
  custom renderer loop and its debugging, 3D embedding, performance. Load when writing or
  debugging a renderer.
- `references/faq-decisions.md` — when egui fits, async, accessibility, file dialogs, fonts,
  theming, egui-vs-eframe. Load for toolkit and UX questions.

## Pitfalls

- **Version drift is the #1 failure mode.** README/docs lag the code: the README FAQ still
  points at `Context::set_style`, but 0.36.2 exposes `Context::set_style_of(Theme, Style)` and
  `ctx.style_mut_of(theme, |s| ...)` (dark and light styles are stored separately). Older
  tutorials show `App::update(&mut self, ctx, frame)` and `ctx.run(...)`; current is `App::ui`
  and `ctx.run_ui(...)`. Older tutorials show `SidePanel::left(title)` / `TopBottomPanel`; 0.36.2
  replaced both with `Panel::left(id)` / `Panel::top(id)` — an `Id`, not a title. Always confirm
  against docs.rs or the vendored source before quoting a signature.
- **MSRV trap:** current egui needs 1.95.0, so `cargo check` with this machine's default
  toolchain (1.93.1) fails. Use `cargo +1.95.0 ...`.
- Default bundled fonts are latin + cyrillic + emoji. Non-latin text needs a `.ttf`/`.otf`
  installed with `Context::set_fonts`.
- Do not enable both `glow` and `wgpu` unless you need runtime selection; dropping `wgpu`
  shrinks native binaries and the wasm a lot.
- `#[must_use]` builders do nothing until you call `.show(...)` — the most common cause of an
  empty UI.
- egui only repaints on interaction or animation, so continuous animation needs an explicit
  `ctx.request_repaint()`.
- If you write a renderer: blend with premultiplied alpha `(ONE, ONE_MINUS_SRC_ALPHA)`, clamp
  the sampler, and do NOT use an sRGB texture or an sRGB framebuffer.
- Persistence stores RON; a failed decode (e.g. after an egui upgrade) logs and starts clean
  rather than crashing.
- The project is pronounced "e-gooey" and written `egui`, never `EGUI`.

## Verification

```
cd <your app dir> && cargo +1.95.0 check
```

Exit 0 with `Finished dev profile` proves the toolchain, the eframe version, and the
`App::ui` signature are all correct; `cargo +1.95.0 run` then opens the window. Verified against
the `templates/eframe-app/` sample (egui/eframe 0.36.2): `cargo +1.95.0 check` finished clean in
~20 s with warm caches.
