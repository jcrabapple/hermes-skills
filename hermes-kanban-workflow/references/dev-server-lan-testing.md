# Dev Server LAN Testing — Vite/SvelteKit

When all kanban tasks are done and the user wants to test the app from other devices on their local network.

## Starting the dev server

### Vite dev server (development mode)

```bash
cd /path/to/project
npx vite dev --host 0.0.0.0 --port 5173
```

**Critical:** `--host 0.0.0.0` binds to all network interfaces. Without it, Vite binds to `localhost` only and no other device can connect. The `--host` flag alone (without an IP) also works but may default to `127.0.0.1` on some setups — always specify `0.0.0.0` explicitly.

**Pitfall:** `pnpm run dev -- --host 0.0.0.0` may not pass the flag correctly through pnpm's script runner. If the Network line says "use --host to expose" instead of showing an IP, the flag didn't take. Use `npx vite dev --host 0.0.0.0 --port 5173` directly to bypass pnpm's argument parsing.

### Vite preview server (production build)

```bash
cd /path/to/project
pnpm run build
npx vite preview --host 0.0.0.0 --port 4173
```

Preview serves the built `build/` directory. Use this when you want to test the production bundle.

### Python fallback (static files only)

If Vite won't bind to 0.0.0.0 for any reason, serve the build directory with Python:

```bash
cd /path/to/project
python3 -m http.server 5173 --bind 0.0.0.0 --directory build
```

This works for static-export SvelteKit apps (adapter-static) but not for dev mode (no HMR, no SSR).

## Verifying the server is accessible

### Check it's listening on 0.0.0.0

```bash
ss -tlnp | grep 5173
```

You should see `0.0.0.0:5173` (all interfaces) or `[::]:5173` (IPv6 all). If you see `127.0.0.1:5173` or `[::1]:5173`, it's localhost-only and other devices can't connect.

### Find the machine's LAN IP

```bash
ip -4 addr show | grep 'inet ' | grep -v '127.0.0.1' | grep -v 'docker' | awk '{print $2}' | cut -d/ -f1
```

### Health check from the host

```bash
curl -s -o /dev/null -w "%http_code}" http://localhost:5173/
```

Should return `200`.

## Giving the user the URL

Tell the user: **http://<LAN-IP>:<port>/login/**

For example: `http://192.168.1.67:5173/login/`

## OAuth redirect URI (dynamic)

SvelteKit apps that use OAuth (e.g., Mastodon clients) typically set the redirect URI from `location.origin`:

```javascript
const REDIRECT_URI = `${location.origin}/auth/callback`;
```

This means the redirect URI automatically adapts to whatever URL the user accesses the app from. No manual configuration needed when testing from a phone or laptop via the LAN IP. The OAuth provider (e.g., Mastodon's `/api/v1/apps`) registers the app with whatever redirect URI is sent at registration time.

## Browser tool limitations

The Camofox browser tool (used by `browser_navigate`, `browser_snapshot`, etc.) cannot execute JavaScript. It renders SSR HTML but never runs client-side hydration. This means:

- SvelteKit apps will appear stuck on the SSR-rendered loading screen
- You cannot verify client-side routing, stores, or interactive components through the browser tool
- **Verify with `curl` instead** — check that HTML is served, scripts are present, and status codes are correct
- **Have the user test in a real browser** — this is the only way to verify JS hydration and app functionality

Do NOT disable SSR (`export const ssr = false`) as a workaround for browser tool limitations. SSR is needed for proper loading states and SEO. The browser tool's inability to run JS is a tool limitation, not an app bug.

## HTTPS requirement for crypto.subtle (PKCE, Web Push, etc.)

**Problem:** When accessing the dev server from another device via `http://<LAN-IP>:<port>`, APIs that require a "secure context" will fail:
- `crypto.subtle` is `undefined` → `crypto.subtle.digest()` throws "Cannot read properties of undefined (reading 'digest')"
- `pushManager.subscribe()` may fail
- Some Web APIs are gated behind `window.isSecureContext`

**Root cause:** Browsers only enable `crypto.subtle` in secure contexts: `https://` URLs or `http://localhost` (treated as secure). `http://192.168.x.x` is NOT a secure context.

**Impact on OAuth:** If the app uses PKCE with `S256` method (required by Mastodon 4.6), the `crypto.subtle.digest('SHA-256', ...)` call will fail on HTTP. Mastodon 4.6 rejects `plain` method — it requires `S256`.

**Fix: Serve dev server over HTTPS**

Install `@vitejs/plugin-basic-ssl`:
```bash
pnpm add -D @vitejs/plugin-basic-ssl
```

Add to `vite.config.ts`:
```typescript
import basicSsl from '@vitejs/plugin-basic-ssl';

export default defineConfig({
  plugins: [basicSsl(), sveltekit(), /* ... */],
});
```

Start the dev server (no `--https` flag needed — the plugin handles it):
```bash
npx vite dev --host 0.0.0.0 --port 5173
```

The output will show `https://` URLs. Give the user: `https://<LAN-IP>:<port>/login/`

**Browser warning:** The self-signed cert will trigger "Your connection is not private" / `NET::ERR_CERT_AUTHORITY_INVALID`. Tell the user to click **Advanced → Proceed** to continue. This is normal for local dev.

**Also update CSP:** If the app has a CSP meta tag, add `ws:` to `connect-src` for dev-mode WebSocket streaming:
```html
connect-src 'self' https: wss: ws:;
```

## SvelteKit adapter-static specifics

With `@sveltejs/adapter-static` and `fallback: 'index.html'`:
- All routes serve the same `index.html` — the client-side router handles navigation
- Only `index.html` and `offline.html` exist in `build/`
- SSR runs for the initial page load; subsequent navigations are client-side
- `pnpm run build` produces a fully static site in `build/`
- Both `vite dev` and `vite preview` work, but preview is closer to production behavior
