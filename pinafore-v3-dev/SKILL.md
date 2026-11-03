---
name: pinafore-v3-dev
description: Pinafore v3 Mastodon web client development — SvelteKit 2 + Svelte 5 + Vite 8 + TypeScript 6. Dev server setup, gotchas, and known fixes.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [pinafore, mastodon, svelte, sveltekit, web-client]
    related_skills: []
---

# Pinafore v3 Development

## Project Location
`~/projects/pinafore` — fork of nolanlawson/pinafore, complete ground-up rewrite.

## Tech Stack
- SvelteKit 2 + Svelte 5 (runes: `$state`, `$derived`, `$effect`)
- Vite 8 + TypeScript 6 (strict mode)
- `@sveltejs/adapter-static` (static export, no SSR at runtime)
- `idb` for IndexedDB, `vite-plugin-pwa` (Workbox) for service worker
- pnpm, Node 22 LTS

## Dev Server

### Start (HTTPS — REQUIRED)
```bash
cd ~/projects/pinafore
npx vite dev --host 0.0.0.0 --port 5173
```

The `@vitejs/plugin-basic-ssl` plugin in `vite.config.ts` auto-generates a self-signed cert. This is **required** because:
- `crypto.subtle` (used for PKCE S256) only works in secure contexts (HTTPS or localhost)
- Mastodon 4.6 rejects `code_challenge_method: plain` — S256 is mandatory
- Accessing from other LAN devices via HTTP won't work

### Access
- Local: `https://localhost:5173/`
- LAN: `https://192.168.1.67:5173/` (self-signed cert warning — click through it)
- Login page: `https://localhost:5173/login/`

### pnpm flag passing
`pnpm run dev -- --host 0.0.0.0` is unreliable — flags get eaten. Use `npx vite dev` directly.

## UI Architecture (Post-Redesign)

### Layout: Single Sidebar (Phanpy/Elk style)
- Desktop: `[sidebar (260px)] [main content]` — no header bar, no right sidebar, no empty notifications panel
- Mobile (≤768px): sidebar hidden, bottom tab bar with 4 items (Home, Alerts, Trending, More)
- Compose FAB (floating action button) bottom-right, lifts above bottom nav on mobile
- Previous 3-column layout (header + primary + empty notifications + right sidebar) was removed — it had redundant nav (Home appeared in 3 places) and a permanently empty notifications panel

### Theme Palette: Indigo Accent
- Brand color: `#6366f1` (indigo-500), dark mode: `#818cf8` (indigo-400)
- Surface: `#f8fafc` (slate-50), text: `#1e293b` (slate-800), borders: `#e2e8f0` (slate-200)
- All theme files live in `src/lib/themes/`. `default.scss` sets light palette, `global.scss` sets dark-mode via `@media (prefers-color-scheme: dark)`.
- When adding new components, define ALL color values as CSS custom properties in BOTH `default.scss` AND `global.scss` dark block — components reference vars like `--text-muted`, `--success-color`, `--skeleton-bg`, `--menu-bg`, `--nav-hover-bg`, `--nav-active-color`, `--status-hover-bg`, `--button-hover-bg`, `--tag-bg`, `--quote-bg` that didn't exist in the original theme and were silently falling back to hardcoded values.

### Icons: SVG, not emoji
- All navigation and action icons use inline SVG paths (Material Design icon paths), NOT emoji characters
- Emoji icons (🏠🔔📈📚📋👥⚙️) render differently per platform and look unprofessional — replaced throughout SidebarNav, layout, mobile bottom nav, and compose FAB

### Key Components
- `src/routes/+layout.svelte` — root layout: sidebar + main + mobile bottom nav + compose FAB
- `src/lib/components/SidebarNav.svelte` — consolidated nav (Home, Local, Federated, Notifications with badge, Trending, Collections, Lists, Community, Settings). Profile card was REMOVED from here — `AccountSwitcher` at the sidebar bottom already shows avatar + name + handle.
- `src/routes/(timelines)/+layout.svelte` — simplified to just `{@render children()}` (timeline sub-nav removed, handled by SidebarNav)
- `src/lib/components/AccountSwitcher.svelte` — sits at sidebar bottom, dropdown opens upward. Handles account switching + logout. This is the ONLY place in the sidebar that should show the user's profile — do NOT add a separate profile block in `SidebarNav`, it creates a duplicate.
- `src/lib/components/timeline/TimelineView.svelte` — flex column layout, `.status-list` scrolls inside

## Known Gotchas

### 1. instance.uri lacks protocol
Mastodon's `GET /api/v1/instance` returns `uri` as just the domain (e.g., `your-instance.example`) without `https://`. Always use `normalizeInstanceUrl()` from `src/lib/api/instances.ts` — it prepends `https://` if missing.

### 2. CSP blocks SvelteKit hydration
`src/app.html` has a CSP meta tag. It must include:
- `script-src 'self' 'unsafe-inline'` — SvelteKit injects inline scripts for hydration
- `connect-src 'self' https: wss: ws:` — `ws:` needed for streaming on localhost

### 3. authStore.restoreSession() needs try/catch
Without error handling, if IndexedDB throws (first visit, private browsing), `booted` never becomes `true` and the app hangs on "Loading…" forever. Fixed with try/catch that sets `booted = true` regardless.
- **Screenshots pitfall**: Headless Chrome (`--headless=new --virtual-time-budget=30000`) cannot screenshot the full app because `restoreSession()` uses async IndexedDB which doesn't resolve before the screenshot is captured. Camofox browser fails with SSL_ERROR_UNKNOWN on the self-signed cert. To screenshot the logged-in UI, use a real browser session or inject a mock auth token via CDP.

### 4. Uint8Array<ArrayBuffer> typing (TypeScript 5.7+)
`new Uint8Array(length)` produces `Uint8Array<ArrayBufferLike>` which doesn't satisfy `BufferSource`. Fix: allocate `ArrayBuffer` explicitly:
```typescript
const buffer = new ArrayBuffer(rawData.length);
const output = new Uint8Array(buffer);
```

### 5. Service worker types
`PeriodicSyncEvent` and `NotificationAction` aren't in standard lib.dom.d.ts. Declare inline interfaces. `NotificationOptions` doesn't include `image` or `actions` in all TS versions — use intersection type `NotificationOptions & Record<string, unknown>`.

### 6. tsconfig exclude tests
Playwright test files use types that `svelte-check` can't resolve. Add `"exclude": ["tests/**", "coverage/**", "build/**"]` to `tsconfig.json`.

### 7. SvelteKit route group path resolution
Routes under `(timelines)/` group require the group name in `resolve()` calls: `resolve('/(timelines)/public/local')` NOT `resolve('/public/local')`. The type-safe `resolve()` from `$app/paths` will show a TypeScript error if you omit the group.

### 8. TimelineView height inside flex container
`min-height: 100vh` on `.timeline` breaks when it's inside a flex container (`height: 100dvh; overflow: hidden`). Use `height: 100%; display: flex; flex-direction: column;` instead, and make `.status-list` the scroll container with `flex: 1; overflow-y: auto;`.

### 9. Missing CSS variables in theme files
Components reference variables like `--text-muted`, `--success-color`, `--skeleton-bg`, `--bot-badge-bg`, `--menu-bg`, `--nav-hover-bg`, `--nav-active-bg`, `--nav-active-color`, `--status-hover-bg`, `--button-hover-bg`, `--tag-bg`, `--quote-bg`, `--quote-hover-bg`, `--translation-bg` that were NOT defined in `default.scss` or `global.scss`. They silently fell back to hardcoded values in each component's CSS. Fixed by adding all variables to both theme files. When adding new components, check that every CSS variable used is defined in the theme. See `references/theme-variables.md` for the complete inventory.

### 10. Logo/UI element color: use `--nav-text-color`, not `--main-theme-color`
The logo (hamburger icon + "Pinafore" text) originally used `color: var(--main-theme-color)`. In 11 of 19 themes, `--main-theme-color` is set to the same color as `--nav-bg` (the sidebar background), making the logo invisible. Examples: Cobalt (`#08439b` on `#08439b`), Pitchblack (`#000` on `#111`), Mastodon (`#313543` on `#282c37`).

**Fix**: Use `var(--nav-text-color)` for any UI element rendered inside the sidebar. Every theme defines `--nav-text-color` as a color explicitly chosen to contrast with `--nav-bg` by design.

### 11. app.html theme-color meta tag
`src/app.html` has `<meta name="theme-color" content="#313543">` — update this to match the current brand color (`#6366f1`) when changing the palette, otherwise mobile browser chrome uses the old color.

### 12. CSS cascade: `:root` in default.scss overrides dark mode (CRITICAL)
`default.scss` originally used `:root, [data-theme='default']` — the bare `:root` selector ALWAYS matches every page. Since `default.scss` is imported AFTER `global.scss` in `+layout.svelte`, its light-mode values override the `@media (prefers-color-scheme: dark)` rules in `global.scss` that target `[data-theme='auto']`. This means "Auto (System)" theme stays light even when the OS is in dark mode.

**Fix**: `default.scss` must use `[data-theme='default']` ONLY (not `:root`). The `:root` fallback for light mode is handled by `global.scss`'s `@media (prefers-color-scheme: light)` block which targets `:root, [data-theme='auto']`.

Also: the default theme for new users should be `'auto'`, not `'default'`. Update both:
- `app.html` inline script: `var theme = localStorage.getItem('pinafore-theme') || 'auto';`
- `settings.svelte.ts` DEFAULTS: `theme: 'auto'`

**General rule**: No theme `.scss` file should use a bare `:root` selector. Only `global.scss` uses `:root` and only inside `@media (prefers-color-scheme)` queries. All other themes must use `[data-theme='name']` exclusively.

### 13. Status detail page: constrain width + scrollable container
`src/routes/statuses/[id]/+page.svelte` renders a thread (ancestors + main status + descendants). Two issues:
1. **Not width-constrained**: The page filled the entire `.app-main` area. Fix: add `max-width: 640px; margin: 0 auto;` to match the timeline width.
2. **Not scrollable**: The page used `height: 100%; display: flex; flex-direction: column;` but the content (ancestors + descendants) wasn't in a scroll container. Fix: wrap the thread content in a `.thread-scroll` div with `flex: 1; overflow-y: auto;` and make the page header `flex-shrink: 0`.

**Pattern**: Any page rendered inside `.app-main` that has a header + scrollable content should use:
```css
.page { height: 100%; display: flex; flex-direction: column; max-width: 640px; margin: 0 auto; }
.page-header { flex-shrink: 0; }
.scroll-area { flex: 1; overflow-y: auto; -webkit-overflow-scrolling: touch; }
```

### 14. Live timeline buffering (pause + "N new posts" pattern)
The timeline can be paused so new streamed posts are buffered instead of prepended. User clicks a banner to flush them.

**Architecture**:
- `settingsStore.liveTimeline` (boolean, default `true`) — controls whether new posts appear automatically
- `timelineStore.buffered: Status[]` — holds pending posts when paused
- `timelineStore.bufferStatuses(statuses)` — de-duplicates against existing + buffered, then prepends to buffer
- `timelineStore.flushBuffer()` — moves buffered statuses to top of timeline, clears buffer
- `streamingStore.onUpdate` checks `settingsStore.liveTimeline` — if `true`, calls `prepend()`; if `false`, calls `bufferStatuses()`
- `TimelineView` shows a `.new-posts-banner` button when `timelineStore.bufferCount > 0`
- Header shows "⏸ Paused" instead of "● Live" when paused
- Settings toggle: Settings → Accessibility → Timeline → "Live timeline" checkbox. Re-enabling auto-flushes the buffer.

**Key files**: `settings.svelte.ts`, `timeline.svelte.ts`, `streaming.svelte.ts`, `TimelineView.svelte`, `settings/accessibility/+page.svelte`

### 15. Streaming URL discovery — NOT `/api/v1/streaming/server`
Do NOT use `GET /api/v1/streaming/server` as a discovery endpoint. It returns 400 `{"error":"Unknown channel requested"}` — it's the HTTP streaming endpoint, not a URL discovery endpoint. Use `instance.urls.streaming_api` from `GET /api/v1/instance` instead (returns `wss://domain.tld`).

### 16. HMR state loss: stores reset when timeline.svelte.ts is modified
When modifying `src/lib/stores/timeline.svelte.ts` (or any store file with `let state = $state<T>({...})`), Vite's HMR re-evaluates the module, which re-runs the `let state = $state<T>(...)` initialization — resetting the state to empty. The `TimelineView` component's `$effect` will re-run and call `loadSWR()`, but there's a window where `statuses` is empty and `loading` is `false` — rendering a blank timeline with just the header.

**Symptoms**: After editing a store file, the timeline shows the header ("Home ● Live") but no posts and no loading skeleton. The sidebar and streaming connection remain active.

**Fix**: Hard refresh (Ctrl+Shift+R) to get a clean page load. This is a dev-only issue — production builds don't use HMR.

### 17. Thread reply line overlapping avatars (REMOVE, don't z-index)
`Status.svelte` originally used `.status.reply::before` to draw a 2px vertical line at `left: 1.5rem` connecting replies in a thread. This line runs through the 48px avatar.

**Attempted fix that FAILED**: Adding `position: relative; z-index: 1` to `.status-avatar` and `.status-avatar-link` to paint the avatar above the line. User reported "It still looks wrong" — the line still appeared through the avatar area.

**Actual fix**: REMOVE the `.status.reply::before` rule entirely. The thread structure is already clear from the vertical stack of posts, the focused post's background highlight, and the "No replies yet" footer. Do NOT attempt to draw thread connector lines with `::before` pseudo-elements — they always overlap avatars in the Status.svelte layout because the avatar is inside the same `.status-content` flex container.

Also: `.status.focused` should use `background: var(--nav-active-bg)` for highlighting, NOT `border-left: 3px solid` — the border-left draws a thick line through the entire focused post including the avatar area.

### 18. ContentWarning component: use theme variables, not hardcoded fallbacks
Both `ContentWarning.svelte` (used by StatusCard in timeline) and `Status.svelte`'s `.status-cw` button had hardcoded light-mode fallback colors that broke in dark themes:
- `--cw-bg` with `#f5f5f5` fallback → light gray box in dark mode
- `--button-bg` with `#fff` fallback → white button in dark mode
- `--anchor-text` with `#2b5fd6` fallback → old blue, not new indigo

**Fix**: Use `--compose-background` (defined in every theme — `#eef2ff` light, `#1e1b4b` dark) for the CW header background. Use `--nav-active-bg` / `--nav-active-color` for the toggle button. Use 12px border-radius. Never use a `--cw-bg` variable — it doesn't exist in any theme file.

**General rule**: When theming a component, grep for the variable name across ALL `src/lib/themes/*.scss` files. If it's not defined in any theme, don't use it — it will silently fall back to a hardcoded value that may not work in dark mode. Use variables that ARE defined in every theme: `--compose-background`, `--nav-active-bg`, `--nav-active-color`, `--border-color`, `--body-text-color`, `--secondary-text-color`.

### 19. QuotePost.svelte crash on missing `quote.account` (CRITICAL)
Some federated instances return a `quote` object on a Status without a populated `account` field. `QuotePost.svelte` directly accessed `quote.account.display_name`, throwing `Cannot read properties of undefined (reading 'display_name')`. This **uncaught error crashes the entire StatusCard render** and cascades through the timeline, breaking all visible posts — the user sees the header but an empty timeline.

**Fix**: Always null-guard `quote.account`:
```typescript
const account = $derived(quote.account ?? { display_name: '', username: 'unknown', acct: 'unknown', avatar_static: '', avatar: '', emojis: [] });
```
Also guard `quote.content ?? ''` for missing content. Make the avatar `<img>` conditional on `account.avatar_static` being truthy.

**General rule**: Any component that renders a nested Mastodon object (quote, card, poll) must handle partial/missing fields. Federated data is dirty — never assume `account`, `content`, or `avatar` exist on a quote post. Uncaught crashes in a `#each` loop block the entire list from rendering.

## OAuth Flow
1. User enters instance URL on `/login/`
2. `normalizeInstanceUrl()` prepends `https://`
3. `discoverInstance()` fetches `GET /api/v1/instance` — shows instance info
4. User clicks "Log in" → `beginAuthorization()`:
   - Registers app via `POST /api/v1/apps`
   - Generates PKCE code_verifier + S256 code_challenge
   - Saves state to `sessionStorage`
   - Redirects to `{instanceUrl}/oauth/authorize?...`
5. User authorizes on instance → redirected back to `/auth/callback`
6. `exchangeAuthorizationCode()`:
   - Exchanges code for token via `POST /oauth/token`
   - Fetches account via `GET /api/v1/accounts/verify_credentials`
   - Stores account + token in IndexedDB
7. User lands on home timeline

## Build & Check
```bash
cd ~/projects/pinafore
pnpm run check    # svelte-check — 0 errors, 0 warnings
pnpm run build    # static export to build/
pnpm run preview  # preview production build
```

## Reference Files
- `references/theme-variables.md` — complete CSS variable inventory for themes

## Kanban Board
`hermes kanban boards switch pinafore-v3` — 13/13 tasks done.

## Modernization Plan
`~/.hermes/pinafore-modernization-plan.md` — full 30KB plan with API compat matrix, dependency audit, architecture.
