# Svelte 5 + SvelteKit Pitfalls — Session Notes

## Auth store hydration bug: `booted` never becomes `true`

**Symptom:** SvelteKit app stuck on "Loading..." spinner forever on fresh visits.

**Root cause:** Module-level `$state(false)` in a `.svelte.ts` store file drives the loading screen (`{#if !authStore.booted}`). The `restoreSession()` function calls IndexedDB (`getAllAccounts()`, `getAllInstances()`) without try/catch. On first visit (empty IDB), private browsing, or any IDB error, the promise rejects and `booted` never becomes `true`.

**Fix:**
```typescript
async restoreSession(): Promise<void> {
  if (!isBrowser || booted) return;
  try {
    const [accounts, instances] = await Promise.all([getAllAccounts(), getAllInstances()]);
    instanceStore.hydrate(accounts, instances, settingsStore.currentAccountKey);
  } catch (err) {
    console.warn('Session restore failed:', err);
  }
  booted = true;  // ALWAYS set, even on error
}
```

**Lesson:** Any async initialization that gates UI rendering MUST have error handling. A bare `await` that rejects blocks the entire app.

## SSR hydration: "Loading..." visible but JS not executing

**Symptom:** SSR renders the loading screen HTML. Client-side JS should hydrate and replace it, but the page stays frozen.

**Diagnosis:** The Camofox browser tool cannot execute JavaScript — it renders SSR HTML but never runs client-side scripts. This is a tool limitation, not an app bug. Verify by:
1. `curl -s http://localhost:5173/ | grep '<script'` — confirms scripts are present
2. Opening in a real browser — the page works fine

**Do NOT** disable SSR (`export const ssr = false`) as a workaround for browser tool limitations. SSR is needed for proper loading states and SEO.

## TypeScript 5.7+ Uint8Array generic change

**Symptom:** `Type 'Uint8Array<ArrayBufferLike>' is not assignable to type 'BufferSource'` when passing to `pushManager.subscribe()`.

**Root cause:** TypeScript 5.7 changed `Uint8Array` from `Uint8Array<ArrayBuffer>` to `Uint8Array<ArrayBufferLike>` (which includes `SharedArrayBuffer`). Web APIs expecting `BufferSource`/`ArrayBufferView<ArrayBuffer>` reject the broader type.

**Fix — option A (explicit buffer):**
```typescript
function urlBase64ToUint8Array(base64String: string): Uint8Array<ArrayBuffer> {
  const rawData = atob(base64);
  const buffer = new ArrayBuffer(rawData.length);  // explicit ArrayBuffer
  const output = new Uint8Array(buffer);
  // ...
  return output;
}
```

**Fix — option B (cast at call site):**
```typescript
applicationServerKey: urlBase64ToUint8Array(vapidKey) as BufferSource
```

Option A is preferred — it fixes the type at the source rather than casting.

## Service worker type gaps

`PeriodicSyncEvent` and `NotificationAction` are not in TypeScript's `lib.webworker.d.ts`. Define them inline:

```typescript
interface PeriodicSyncEvent extends ExtendableEvent {
  tag: string;
}
self.addEventListener('periodicsync', ((event: Event) => {
  const e = event as PeriodicSyncEvent;
  if (e.tag === 'my-tag') { e.waitUntil(doSync()); }
}) as EventListener);
```

For `NotificationOptions` missing `image` and `actions` (not in all TS versions):
```typescript
const options: NotificationOptions & Record<string, unknown> = {
  body, icon, image, tag, badge, actions: ...,
};
```

**Bitwise OR gotcha:** `(payload.icon as string) | undefined` is bitwise OR, not nullish coalescing. Use `??` or cast with `as string | undefined` (no parens around the `as`).

## SvelteKit adapter-static + SPA fallback

With `adapter-static` and `fallback: 'index.html'`, all routes serve the same HTML. The client-side router handles routing. This means:
- Only `index.html` and `offline.html` exist in `build/`
- SSR runs for the initial page but all subsequent navigations are client-side
- The `_app/` directory contains all JS chunks
- CSP `script-src 'self'` works fine for SvelteKit's inline module scripts (they're same-origin)

## Test file type isolation

E2E test files (Playwright `.spec.ts`) use fixture types (`testCredentials`, `testInstanceDomain`, etc.) that app-level `svelte-check` can't resolve. Add to `tsconfig.json`:
```json
{ "exclude": ["tests/**", "coverage/**", "build/**"] }
```

Playwright has its own tsconfig resolution via `playwright.config.ts`. Vitest has `vitest.config.ts`. Don't let the app config scan test files.

## CSP `script-src 'self'` blocks SvelteKit hydration

**Symptom:** Page loads (HTML renders via SSR) but JavaScript never executes. Console shows:
```
Executing inline script violates the following Content Security Policy directive 'script-src 'self''
```

**Root cause:** SvelteKit injects inline `<script>` tags for hydration and the `__sveltekit_*` config block. A CSP meta tag with `script-src 'self'` (no `'unsafe-inline'`) blocks these. The theme-flash-prevention script in `app.html` is also inline.

**Fix:** Add `'unsafe-inline'` to `script-src` in the CSP meta tag:
```html
<meta http-equiv="Content-Security-Policy" content="
  default-src 'self';
  script-src 'self' 'unsafe-inline';
  ...
" />
```

**For production:** Use nonce-based CSP (SvelteKit supports `sveltekit:csp` in `svelte.config.js`) instead of `'unsafe-inline'`. But for dev mode and simple apps, `'unsafe-inline'` in the meta tag is the pragmatic choice.

**Also:** If the app uses WebSocket streaming (e.g., Mastodon WebSocket), add `ws:` to `connect-src` for dev mode:
```
connect-src 'self' https: wss: ws:;
```

**Note:** `frame-ancestors` in a `<meta>` tag is ignored by browsers — it must be set via HTTP header. Don't rely on it in the meta tag.

## Mastodon API: `instance.uri` lacks protocol

**Symptom:** `"Failed to construct 'URL': Invalid URL"` when building an OAuth redirect URL from the Instance entity.

**Root cause:** The Mastodon API's `GET /api/v1/instance` returns `uri` as just the domain (e.g., `"your-instance.example"`) without `https://`. Using it directly in `new URL()` or string concatenation for an OAuth URL produces an invalid URL.

**Fix:** Always normalize through a function that prepends `https://`:
```typescript
const url = normalizeInstanceUrl(instanceUrl);  // prepends https:// if missing
await authStore.login(url);
```

**Don't use `instance.uri` as the OAuth base URL** — use the user-provided input string (which the normalize function ensures has a protocol).

## PKCE S256 requires HTTPS (crypto.subtle unavailable on HTTP)

**Symptom:** `Cannot read properties of undefined (reading 'digest')` when calling `crypto.subtle.digest('SHA-256', ...)` for PKCE code challenge.

**Root cause:** `crypto.subtle` is only available in secure contexts — `https://` or `http://localhost`. When accessing the app via `http://192.168.x.x:5173` from another LAN device, `crypto.subtle` is `undefined`.

**Mastodon 4.6 constraint:** Mastodon 4.6 requires `code_challenge_method: S256` — the `plain` method is rejected with "The code_challenge_method must be S256." So falling back to `plain` doesn't work.

**Fix:** Serve the dev server over HTTPS using `@vitejs/plugin-basic-ssl` (see `references/dev-server-lan-testing.md` § "HTTPS requirement"). In production, the app will be on HTTPS anyway.

**Don't implement a plain fallback** for Mastodon 4.6+ — it will just produce a confusing error on the instance's OAuth page. Throw a clear error instead:
```typescript
if (!hasSubtleCrypto()) {
  throw new Error('crypto.subtle is not available. Serve the app over HTTPS.');
}
```

## Svelte 5 runes in `.svelte.ts` files

Module-level `$state()` in `.svelte.ts` files works for reactive store state. Getters on exported objects expose the reactive value:
```typescript
let booted = $state(false);
export const store = {
  get booted(): boolean { return booted; }
};
```

This is the Svelte 5 equivalent of Svelte 2's `Store` class. Components access it as `store.booted` and get reactive updates.
