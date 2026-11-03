# egui widgets, containers, layout, styling

Verified against egui 0.36.2 source + docs.rs. Anything not listed here probably still exists —
check `docs.rs/egui/latest/egui/struct.X` before assuming it is gone.

## Built-in widgets (module `egui::widgets`)

- `Label` — static text; label text selection supported
- `Button` — clickable text button
- `Hyperlink`, `Link` — clickable URL / clickable styled text
- `Checkbox` — boolean with label
- `RadioButton` — one of several alternatives
- `Slider` — `Slider::new(&mut f, 0.0..=100.0).text("age")`; `SliderClamping`, `SliderOrientation`
- `DragValue` — compact numeric drag, `egui::DragValue::new(&mut my_f32)`
- `TextEdit` + `TextBuffer` — multiline, copy/paste, undo, emoji support
- `Image` / `ImageSource` / `ImageSize` / `ImageFit` — image display and sizing constraints
- `ProgressBar`, `Spinner`, `Separator`
- `FrameDurations` — timings of an animated image
- module `color_picker` — color picker widgets
- helpers: `global_theme_preference_buttons`, `global_theme_preference_switch`,
  `reset_button`, `reset_button_with`

Add with `ui.add(widget) -> Response`. Shorthands: `ui.label`, `ui.button`,
`ui.checkbox(&mut b, "Checkbox")`, `ui.radio_value(&mut enum, variant, "First")`,
`ui.hyperlink(url)`, `ui.text_edit_singleline(&mut s)`, `ui.image(...)`, `ui.separator()`,
`ui.heading(...)`.

Example (crate quick start):

```rust
ui.label("This is a label");
ui.hyperlink("https://github.com/emilk/egui");
ui.text_edit_singleline(&mut my_string);
if ui.button("Click me").clicked() { }
ui.add(egui::Slider::new(&mut my_f32, 0.0..=100.0));
ui.add(egui::DragValue::new(&mut my_f32));
ui.checkbox(&mut my_boolean, "Checkbox");
ui.separator();
ui.image((my_image, egui::Vec2::new(640.0, 480.0)));
ui.collapsing("Click to see what is hidden!", |ui| { ui.label("Not much"); });
```

Images: load with `egui_extras` (official) and include static ones with
`egui::include_image!("ferris.png")`.

## Containers (module `egui::containers`)

"Containers wrap other pieces of UI."

- `Window` — floating, draggable, closeable, collapsible, resizable, scroll off by default
- `ScrollArea` — vertical/horizontal scrolling
- `Resize` — region resizable by dragging its bottom-right corner
- `Frame` — frame + background around contained UI; `Frame::group(style)` for a bordered box
- `Area` — draggable on-screen area (`AreaState` persists position between frames)
- `Modal`, `Popup`, `Tooltip` — popup layer (`PopupKind`, `PopupAnchor`, `PopupCloseBehavior`)
- `ComboBox` — drop-down selection with a descriptive label
- `Scene` — zoom + pan container (`DragPanButtons`)
- `Sides` — widgets left and right of a `Ui`
- `CollapsingHeader` — expanding/collapsing sections
- `Grid` — grid layout (crate root)
- `menu` module — popup menus, context menus, `MenuBar`
- **Panels** (module `containers::panel`): `CentralPanel` plus the unified `Panel` type:

```rust
egui::Panel::left("my_left_panel").show(ui, |ui| { ui.label("Hello World!"); });
// also: Panel::right(id), Panel::top(id), Panel::bottom(id)
// show variants: show / show_collapsible / show_switched
```

Panel facts (from `panel.rs`):

- The argument is a globally unique `Id`, NOT a title. Default outer size 200.0 for
  left/right; size range 96.0..=inf for left/right, 20.0..=inf for top/bottom.
- `top` and `bottom` default to NOT resizable; left/right are resizable by default.
- Panel order matters: first added = outermost, last added = innermost.
  "Always add any `CentralPanel` last."
- `PanelState` persists size/expanded state across frames.
- `#[must_use = "You should call .show()"]` — an unshown builder silently draws nothing.
- `egui::SidePanel` and `egui::TopBottomPanel` NO LONGER EXIST in 0.36.2. Do not copy them
  from older tutorials.

## Layout and sizing

- `ui.horizontal(|ui| ...)`, `ui.horizontal_wrapped(|ui| ...)`, `ui.vertical(...)`,
  `ui.columns(n, |ui| ...)`; `egui::Layout` describes direction + alignment.
- `ui.with_layout(egui::Layout::top_down_justified(egui::Align::Center), |ui| { ... })`
  — verified: `Layout::top_down_justified(halign: Align) -> Layout`.
- Fixed size for one widget: `ui.add_sized([40.0, 20.0], egui::DragValue::new(&mut v))`
  — verified: `Ui::add_sized(&mut self, max_size: impl Into<Vec2>, widget: impl Widget) -> Response`.
- Fill remaining space: `ui.allocate_space(ui.available_size());` — must be the LAST line in
  the panel/window body.
- Also available: `ui.group(|ui| ...)`, `ui.scope(|ui| ...)`, `ui.collapsing(title, |ui| ...)`.

Snippet pack (crate docs, "Code snippets"):

```rust
ui.horizontal_wrapped(|ui| {
    ui.spacing_mut().item_spacing.x = 0.0; // remove spacing between widgets
    ui.radio_value(&mut some_bool, false, "Off");
    ui.radio_value(&mut some_bool, true, "On");
});
ui.group(|ui| {
    ui.label("Within a frame");
    ui.set_min_height(200.0);
});
ui.scope(|ui| {
    ui.visuals_mut().override_text_color = Some(egui::Color32::RED);
    ui.style_mut().override_text_style = Some(egui::TextStyle::Monospace);
    ui.style_mut().wrap_mode = Some(TextWrapMode::Truncate);
    ui.label("Red, monospace, no wrapping");
}); // settings reverted here
```

## Auto-sizing panels and windows

All panels and windows auto-shrink to fit content, so a resizable one snaps back after you
drag it out. Four documented fixes:

1. Turn off resizing: `Window::resizable(false)` / `Panel::resizable(false)`.
2. Wrap contents in `ScrollArea`, or use `Window::vscroll` / `Window::hscroll`.
3. Justified layout: `ui.with_layout(egui::Layout::top_down_justified(egui::Align::Center), ...)`.
4. Fill extra space: `ui.allocate_space(ui.available_size());` LAST in the body.

## Fonts and text

- Default fonts cover latin, cyrillic, and some emoji (~1216 supported emoji). Anything else
  needs your own `.ttf`/`.otf` via `Context::set_fonts(FontDefinitions)` — verified signature
  takes `FontDefinitions`. Supporting types: `FontId`, `FontTweak`, `FontSelection`,
  `TextWrapMode`, `RichText`, `WidgetText`, `Galley` (laid-out text), `TextFormat`.
- Local wrap control: `ui.style_mut().wrap_mode = Some(TextWrapMode::Truncate)`.

## Theming

egui keeps a separate `Style` per theme (`Theme::Dark` / `Theme::Light`). Verified `Context` setters:

```rust
ctx.style_mut_of(egui::Theme::Dark, |style| {
    style.spacing.item_spacing = egui::vec2(10.0, 20.0);
});
ctx.set_style_of(theme, style);
ctx.set_visuals_of(egui::Theme::Dark,
    egui::Visuals { panel_fill: egui::Color32::RED, ..Default::default() });
ctx.set_theme(...); // pick dark vs light mode
```

- Local overrides: `ui.style_mut()`, `ui.visuals_mut()`, `ui.set_style(...)`, `ui.scope(...)`.
- `Visuals` = colors, `Spacing` = gaps/sizes, `TextStyle` = font size/style.
- Theme toggle helpers: `global_theme_preference_buttons`, `global_theme_preference_switch`,
  plus `ThemePreference` / `Theme` on Context options.
- The README FAQ still says "use `Context::set_style`" — that method does not exist in 0.36.2;
  use the `_of(theme, ...)` variants above.

## Writing your own widget

Read the toggle-switch example — the canonical minimal custom widget:
`crates/egui_demo_lib/src/demo/toggle_switch.rs`. Implement
`Widget::ui(self, ui: &mut Ui) -> Response`, or allocate an interaction rect with
`ui.allocate_rect` / `ui.allocate_space` and paint with a `Painter`.

"Easy to write your own widgets" and "use small parts of egui and combine them in new ways"
are stated goals of the project.
