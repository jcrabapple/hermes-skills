# egui backends, integrations, renderer debugging, performance

## The integration contract

From README "Integrations": egui itself does not know or care what OS it runs on or how it
draws — that is the integration's job. Each frame an integration must:

1. **Input**: gather mouse, touches, keyboard, screen size etc. and hand egui a `RawInput`
2. Call into the application GUI code (`ctx.run_ui`)
3. **Output**: handle `PlatformOutput` — cursor changes, paste, texture allocations, open URL
4. **Painting**: render the triangle mesh (`ctx.tessellate(...)` -> `ClippedPrimitive`s)

Official integrations (all in the `emilk/egui` repo):

- `eframe` — same app to web/wasm and desktop/native; uses `egui-winit` + `egui_glow` or `egui-wgpu`
- `egui_glow` — paint with `glow`, native and web; reference painter:
  `crates/egui_glow/src/painter.rs`
- `egui-wgpu` — `wgpu` (WebGPU API)
- `egui-winit` — windowing via `winit`

Third party: the repo wiki pages "3rd party integrations" and "3rd party egui crates".
Named in the docs: `bevy_egui`, `three-d`, `egui-miniquad`, plus community widget crates on
the wiki. Missing one? Writing an integration is documented at
`https://docs.rs/egui/latest/egui/#integrating-with-egui`.

## Rendering your own backend: debugging checklist

From crate docs "Debugging your renderer":

- **Things look jagged** — turn off backface culling.
- **Text is blurry** — set the correct `pixels_per_point` in the input to egui; make sure the
  texture sampler is not off by half a pixel (try a nearest-neighbor sampler to check).
- **Windows too transparent or too dark** — egui uses premultiplied alpha, so blend with
  `(ONE, ONE_MINUS_SRC_ALPHA)`; clamp the sampler (`GL_CLAMP_TO_EDGE`); egui prefers gamma
  color spaces for all blending, so:
  - do NOT use an sRGBA-aware texture (not `GL_SRGB8_ALPHA8`)
  - multiply texture and vertex colors in gamma space
  - turn OFF the sRGBA/gamma framebuffer (no `GL_FRAMEBUFFER_SRGB`)
- `clear_color` (eframe) must be sRGB gamma-space 0..1 for the same reason.

## Embedding 3D

Three options, from the FAQ:

1. **Overlay**: run the 3D library behind and put egui on top — `bevy_egui`, `three-d`.
2. **`Shape::Callback`**: egui calls your code at paint time with whatever GL/GPU context the
   integration provides (with eframe, `glow`). Example:
   `examples/custom_3d_glow/src/main.rs`.
3. **Render-to-texture**: render the scene to a texture, convert the native texture to an
   `egui::TextureId`, show it with `ui.image(...)`. Conversion depends on the integration.

Supporting types: `PaintCallback`, `PaintCallbackInfo`, `TextureId`, `Mesh`, `TexturesDelta`.

## Dependencies and size

- `egui` has a minimal default dependency set; heavier deps are kept out even as opt-ins, and
  all egui code is Wasm-friendly (even outside a browser). Image loading uses the official
  `egui_extras` crate.
- `eframe` pulls in `winit`, `image`, graphics crates, clipboard crates, etc.
- Switching eframe from `wgpu` to `glow` can significantly reduce binary size, including the
  `.wasm` of a web app.
- `egui` feature flags: `bytemuck`, `callstack` (debug-UI-on-hover with stack trace — very
  useful for finding which code draws a widget; not on web), `cint`, `color-hex`,
  `default_fonts`, `mint`, `persistence`, `rayon` (parallel tessellation for
  graphics-intense apps), `serde`, `unity`, `_override_unity`.
- Custom allocators (`mimalloc`, `talc`) make egui apps run significantly (~20%) faster.

## Performance

- Layout runs every frame, so the layout code must be fast. A very complex GUI, or a very long
  scrollback inside a `ScrollArea`, is the classic hotspot (everything gets laid out each frame).
- Expected cost: about **1-2 ms per frame** in typical apps. Design with that in mind; only lay
  out the part that is in view.
- egui only repaints on interaction or animation, so an idle app burns no CPU.
- Highly interactive UIs can beat retained mode: resizing a browser window re-runs layout; an
  egui window resize stays at smooth 60 FPS with no extra CPU cost.
- Instrumentation: the `profiling` crate (e.g. `profile-with-puffin`).

## Testing UI code

- `egui::__run_test_ui(|ui| { ... })` and `egui::__run_test_ctx` are provided for tests/doctests.
- `egui_kittest` is the accessibility/UI testing companion referenced in `docs/accessibility.md`.
- Examples live in `examples/` (e.g. `examples/custom_3d_glow`); the demo app is
  `cargo run --release -p egui_demo_app`; web demo: `https://www.egui.rs/#demo`.

## Goals and non-goals (useful when weighing egui against an alternative)

Stated goals: easiest-to-use Rust GUI; responsive (target 60 Hz in debug); friendly (hard to
make mistakes, shouldn't panic); portable (same code on web and native); easy to integrate
anywhere; a simple 2D graphics API for custom painting (`epaint`); pure immediate mode with no
callbacks; extensible (easy to write your own widgets); modular; safe (no `unsafe` in egui);
minimal dependencies. "egui is not a framework" — it is a library you call into.

Stated non-goals: become the most powerful GUI library; native-looking interface.

Caveat from the README: "egui does not claim to have reached all these goals yet", and the
interfaces are still in flux — new releases have breaking changes.
