# eframe: the egui app framework

Verified against eframe 0.36.2 (`crates/eframe/src/epi.rs` on disk + docs.rs/eframe).

## egui vs eframe

- `egui` = 2D UI library. It has no idea whether it is on web or native, and does not collect
  input or show anything on screen — that is the integration/backend's job.
- `eframe` = framework with web and native integrations (input + rendering + persistence).
  "The frame stands both for the frame in which your egui app resides and also for framework."
- Implement `eframe::App` and call `eframe::run_native` from `main.rs`, and/or use
  `eframe::WebRunner` from `lib.rs`.
- Simpler native-only entry: `eframe::run_ui_native` (when you don't need state persistence).
- `eframe::create_native` runs the app on YOUR own event loop; `eframe::run_native_ext` is like
  `run_native` but accepts an existing `egui::Context`.

## The App trait (0.36.2, verbatim)

```rust
pub trait App {
    // Required
    fn ui(&mut self, ui: &mut Ui, frame: &mut Frame);
    // Provided
    fn logic(&mut self, ctx: &Context, frame: &mut Frame) { ... }
    fn save(&mut self, _storage: &mut dyn Storage) { ... }
    fn on_exit(&mut self, _gl: Option<&glow::Context>) { ... }
    fn auto_save_interval(&self) -> Duration { ... }
    fn clear_color(&self, _visuals: &Visuals) -> [f32; 4] { ... }
    fn persist_egui_memory(&self) -> bool { ... }
    fn raw_input_hook(&mut self, _ctx: &Context, _raw_input: &mut RawInput) { ... }
}
```

What each provided method is for:

- `logic` — work on ticks where no UI is shown (emits `LogicOutput`).
- `save` — called on shutdown and periodically; only with the `persistence` feature. Web stores
  to Local Storage; native path comes from `crate::storage_dir`, overridable with
  `NativeOptions::persistence_path`.
- `on_exit(gl)` — after `save`; `gl` exists only with the `glow` feature + glow renderer.
- `auto_save_interval` — how often `save` runs.
- `clear_color` — background of windows when no central panel covers them. Values reach the
  renderer as-is, so return sRGB gamma-space 0..1 (use `Color32::to_normalized_gamma_f32`).
- `persist_egui_memory` — whether egui's own memory (window positions) is written to storage.
- `raw_input_hook` — filter or inject input before `ui` runs (block shortcuts, virtual
  keyboard). Mutate `_raw_input` directly; returns nothing.
- The trait is dyn compatible.

## Canonical native skeleton (compiles against 0.36.2)

```rust
use eframe::egui;

fn main() -> Result<(), eframe::Error> {
    let native_options = eframe::NativeOptions::default();
    eframe::run_native(
        "My egui App",
        native_options,
        Box::new(|cc| Ok(Box::new(MyEguiApp::new(cc))),
    )
}

#[derive(Default)]
struct MyEguiApp { name: String, age: u32 }

impl MyEguiApp {
    fn new(cc: &eframe::CreationContext<'_>) -> Self {
        // cc.egui_ctx.set_fonts(...); cc.egui_ctx.style_mut_of(...)
        // restore state with cc.storage (needs "persistence")
        Self::default()
    }
}

impl eframe::App for MyEguiApp {
    fn ui(&mut self, ui: &mut egui::Ui, _frame: &mut eframe::Frame) {
        egui::CentralPanel::default().show(ui, |ui| {
            ui.heading("Hello World!");
        });
    }
}
```

A byte-for-byte copy of this is in this skill's `templates/eframe-app/` and passes
`cargo +1.95.0 check`.

## CreationContext fields

- `egui_ctx: egui::Context` — fonts, style, visuals at startup.
- `integration_info: IntegrationInfo` — environment info passed along each frame.
- `storage: Option<&dyn Storage>` — restore app state (feature `persistence`).
- `gl: Option<Arc<glow::Context>>` + `get_proc_address` — only with feature `glow` + `Renderer::Glow`.
- `wgpu_render_state: Option<egui_wgpu::RenderState>` — only with `wgpu_no_default_features`.
- native-only: root `winit::window::Window`, raw window/display handles (`CreationContext`
  implements `HasWindowHandle` / `HasDisplayHandle`).

`AppCreator<'app> = Box<dyn 'app + FnOnce(&CreationContext<'_>) -> Result<Box<dyn 'app + App>, DynError>>`

## Storage / persistence

- `trait Storage`: `get_string(key)`, `set_string(key, value)`, `remove_string(key)`, `flush()`.
- `eframe::get_value<T>(storage, key) -> Option<T>` / `eframe::set_value(storage, key, &value)`
  serialize to RON; a decode failure logs and returns `None` (e.g. after an egui upgrade breaks
  the format) instead of panicking.
- `APP_KEY: &str = "app"` is the `Storage` key for the app itself; `storage_dir()` is where
  native state lands; `NativeOptions::persistence_path` overrides it. Web uses Local Storage.

## Feature flags (eframe)

Enabled by default:

- `accesskit` — platform accessibility APIs
- `default_fonts` — bundle fonts with `include_bytes!`
- `wgpu` — wgpu painter (via `egui-wgpu`)
- `wayland` — enable on Linux (also fixes a clipboard issue)
- `x11` — x11 support
- `links` — lets links open in a browser (via `egui-winit`)
- `web_screen_reader` — screen reader on web; also requires
  `ctx.options_mut(|o| o.screen_reader = true)`
- `wgpu_no_default_features` — the `wgpu` feature but WITHOUT wgpu's own defaults; you must then
  enable backends yourself, e.g. `wgpu = { version = "*", features = ["dx12", "metal", "webgl"] }`

Opt-in:

- `glow` — glow painter (via `egui_glow`). Don't enable `glow` and `wgpu` both unless you need
  runtime selection with `NativeOptions::renderer` / `WebOptions::renderer`. Dropping `wgpu`
  significantly reduces binary/wasm size.
- `persistence` — save app state to disk
- `android-game-activity` / `android-native-activity` — Android backends
- `__screenshot` — honor `EFRAME_SCREENSHOT_TO` (write a screenshot there, then quit); used to
  generate example images
- `inspection` — `egui_inspection` plugin: when `EGUI_INSPECTION` (or `EGUI_INSPECTION_ADDR`) is
  set, eframe opens a TCP inspection port so an external tool (e.g. `egui_mcp`) can read the
  AccessKit tree, inject input and capture screenshots. Off unless set; no-op on wasm.

On web eframe prefers WebGPU over WebGL; configure at runtime with `WebOptions::wgpu_options`.

## Compiling for web

1. `rustup target add wasm32-unknown-unknown`
2. `cargo build --target wasm32-unknown-unknown`
3. Use `wasm-bindgen` for the JS glue (the `eframe_template` repo shows the wiring).

Web entry shape:

```rust
let runner = eframe::WebRunner::new();
runner.start(canvas, eframe::WebOptions::default(),
             Box::new(|cc| Ok(Box::new(MyEguiApp::new(cc))))).await?;
```

Runner helpers: `destroy()`, `app_mut::<T>()` (call into the app from JS), `has_panicked()`,
`panic_summary()` (message + callstack). `eframe::WebLogger::init(log::LevelFilter::Debug)`
routes `log` to the browser console.

## Errors and shutdown

- `eframe::Error` enum covers startup/run failures; `eframe::Result<T>` is the alias.
- To abort a window close: check `ctx.input(|i| i.viewport().close_requested())` and respond
  with `egui::ViewportCommand::CancelClose`.

## Instrumentation

Both crates support the `profiling` crate:

```toml
[dependencies]
profiling = "1.0"
[features]
profile-with-puffin = ["profiling/profile-with-puffin"]
```
