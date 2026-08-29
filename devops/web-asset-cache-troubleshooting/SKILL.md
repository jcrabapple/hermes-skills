---
name: web-asset-cache-troubleshooting
description: Fix stale PWA service worker cache or Docker build cache.
tags:
  - web
  - devops
  - service-worker
  - pwa
  - caching
  - docker
---

# Web Asset Cache & Stale Build Troubleshooting

When updating or rebuilding web applications (especially PWAs or containerized JS frontends), users frequently experience client-side errors like "Oops something went wrong" or 404 errors for JS chunks. This skill provides systematic diagnostic steps and fixes.

## Common Root Causes

1. **Service Worker / PWA Caching:** Web apps (e.g. Mastodon, OpenWebUI) register Service Workers that cache JS/CSS bundles. When assets are rebuilt on the server, the bundle hash filenames change (e.g. `application-BCYPxNzK.js` → `application-DLiBQg3N.js`). The browser's Service Worker serves old cached bundles that try to import non-existent chunk hashes or hit updated backend APIs with outdated request shapes.
2. **Docker / Podman Layer Caching:** When rebuilding custom Docker images with updated source/assets on host, `podman build` / `docker build` may reuse cached layers if it doesn't detect file modification time changes or if `COPY` directives match previous layer hashes.
3. **SELinux Rootless Volume Mount Denials:** Attempting to mount host source code directories over `/opt/app` in rootless Podman containers often causes silent runtime permission errors when the container process (e.g. non-root `mastodon` UID 991) tries to access files tagged with `user_home_t` instead of `container_file_t`.

## Diagnostic Workflow

### 1. Distinguish API Failure vs. Client-Side JS Crash

First, test the failing action directly via `curl` using valid API credentials or parameters:
- **API succeeds via `curl` (HTTP 200/201), but browser UI fails:** This is a **frontend JS / Service Worker caching issue**.
- **API fails via `curl`:** Check server/container logs for backend exceptions (`podman logs <container>`).

### 2. Verify Container File Consistency

If using a custom Docker image, verify that the updated files actually exist inside the running container:
```bash
podman exec <container_name> cat /path/to/updated/file.js
```
If the container holds stale content despite host files being updated, Docker cached the build layer.

### 3. Check Service Worker & Bundle Mismatches

Compare bundles referenced in rendered HTML vs. available static files:
```bash
curl -sL https://your-app.domain/home | grep -oE "packs/[a-zA-Z0-9_-]+\.js"
```
Verify that every bundle URL returns HTTP 200.

## Remediation

### Fixing Browser / Service Worker Cache (User Side)

Instruct the user to perform the following steps:
1. **Hard Refresh:** `Cmd + Shift + R` (macOS) or `Ctrl + Shift + R` (Windows/Linux).
2. **Unregister Service Worker:** Open DevTools (`F12`) → Application → Service Workers → Click **Unregister** → Reload page.
3. **Incognito Mode Test:** Open the app in an Incognito / Private window to verify the server is serving working assets.

### Frontend/Backend Integration Contract Verification

When building features across API and UI layers (especially with subagents or independent modules):
- Ensure key names in API JSON responses exactly match the frontend client's expected fields (e.g. backend returning `{ text: "..." }` vs frontend expecting `{ alt_text: "..." }`).
- Implement defensive fallback key resolution on the client side: `const generatedText = data.text ?? data.alt_text ?? data.description ?? '';`.
- Rebuild JS assets and force-update image layers whenever response shapes or client parsers are patched.

### Fixing Container Build Cache (Server Side)

1. Rebuild the image with `--no-cache`:
   ```bash
   podman build --no-cache -t custom-app:latest -f Dockerfile .
   ```
2. Recreate the container:
   ```bash
   podman stop <container> && podman rm <container>
   podman run -d --name <container> ... custom-app:latest
   ```

### Rootless Podman Code Injection Pattern

Rather than bind-mounting host source directories into rootless containers (which triggers SELinux `user_home_t` permission issues), always use a thin custom Dockerfile layer:
```dockerfile
FROM base-image:latest
COPY path/on/host /opt/app/path
```
This bakes the assets into the image layer, avoiding SELinux host-mount permission pitfalls.
