# Pinafore v3 Theme CSS Variables

Complete inventory of CSS custom properties used across components.
All must be defined in BOTH `src/lib/themes/default.scss` (light) AND 
the `@media (prefers-color-scheme: dark)` block in `src/lib/themes/global.scss` (dark).

## CRITICAL: CSS Cascade Rule

No theme `.scss` file (default.scss, cobalt.scss, etc.) may use a bare `:root` selector.
Only `global.scss` uses `:root`, and only inside `@media (prefers-color-scheme)` queries.

**Why**: `default.scss` is imported AFTER `global.scss` in `+layout.svelte`. If `default.scss` 
uses `:root, [data-theme='default']`, the `:root` selector always wins the cascade and 
overrides the `@media (prefers-color-scheme: dark)` rules that target `[data-theme='auto']`. 
The result: "Auto (System)" theme stays permanently light.

**Correct pattern**:
- `global.scss`: `@media (prefers-color-scheme: dark) { :root, [data-theme='auto'] { ... } }`
- `global.scss`: `@media (prefers-color-scheme: light) { :root, [data-theme='auto'] { ... } }`
- `default.scss`: `[data-theme='default'] { ... }` (no `:root`)
- All other theme files: `[data-theme='name'] { ... }` (already correct)

## Core Surfaces
- `--main-theme-color` — brand accent (indigo-500: `#6366f1` / dark: `#818cf8`)
- `--main-bg` — primary surface
- `--body-bg` — page background
- `--body-text-color` — primary text
- `--secondary-text-color` — secondary/muted text
- `--anchor-text` — link color
- `--anchor-color` — link color (use either, both defined)
- `--border-color` — borders/dividers
- `--main-border` — thicker borders

## Buttons
- `--button-primary-bg` / `--button-primary-text` / `--button-primary-bg-hover`
- `--button-bg` / `--button-text` / `--button-bg-hover`
- `--button-bg-active` — active/selected state
- `--button-hover-bg` — generic hover (used by interaction bar)

## Navigation
- `--nav-bg` — sidebar background
- `--nav-text-color` — nav link text
- `--nav-svg-fill` — nav icon fill
- `--nav-border` — nav border
- `--nav-hover-bg` — nav item hover
- `--nav-active-bg` — active nav item background
- `--nav-active-color` — active nav item text color

## Inputs
- `--input-border` / `--input-bg`

## Status / Post Colors
- `--status-hover-bg` — post card hover background
- `--text-muted` — muted text (used widely, equals `--secondary-text-color`)
- `--status-direct-background` — direct message background

## Interaction Active Colors
- `--active-color` — generic active (reply, quote)
- `--boost-color` — reblog active (green)
- `--favourite-color` — favourite active (amber)
- `--bookmark-color` — bookmark active

## Status Indicators
- `--success-color` — "Live" indicator, success states
- `--warning-color` — warnings, unread badge, error borders
- `--warning-bg` — warning background
- `--error-color` / `--error-bg` — errors

## Loading
- `--loading-bg` — skeleton/loading background
- `--skeleton-bg` — skeleton card background

## Overlays / Dropdowns
- `--menu-bg` — dropdown menu background
- `--toast-bg` / `--toast-border` / `--toast-text`

## Miscellaneous
- `--svg-fill` — general SVG icon fill
- `--action-button-fill-color` / `--action-button-fill-color-hover`
- `--bot-badge-bg`
- `--settings-list-item-bg` / `--settings-list-item-text`
- `--tab-bg` / `--tab-bg-non-selected`
- `--compose-background`
- `--focus-outline` / `--focus-ring-width`
- `--scrollbar-thumb` / `--scrollbar-track`
- `--header-bg`
- `--tag-bg` — collection tags
- `--quote-bg` / `--quote-hover-bg` — misskey quote links
- `--translation-bg` — translation block background

## Notes
- Components also use `rgba()` fallbacks directly — these should be replaced with themed variables when possible.
- The `global.scss` `@media (prefers-contrast: more)` block overrides some of these with `CanvasText` for accessibility.
- **Sidebar elements**: Use `--nav-text-color` (not `--main-theme-color` or `--body-text-color`) for any text/icon rendered inside the sidebar. `--main-theme-color` equals `--nav-bg` in 11 of 19 themes, making elements invisible. `--nav-text-color` is guaranteed to contrast with `--nav-bg` in every theme.
- **No bare `:root` in theme files**: Only `global.scss` uses `:root`, and only inside `@media (prefers-color-scheme)` queries. All theme `.scss` files must use `[data-theme='name']` exclusively.
