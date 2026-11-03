# Files and Assets

Source: `/files-and-assets`. Three distinct file paths:

1. **As-is files** (favicon, robots.txt) → root `public/`, served by `staticFiles()`.
2. **Browser source needing compilation** (TS, CSS, images) → `public/` directories
   under `app/`, served by `createAssetServer()` from `remix/assets`.
3. **User uploads** → parsed by `formData()`, kept in `remix/file-storage`, sent
   back with `createFileResponse()`.

## staticFiles()

```ts
createRouter({ middleware: [staticFiles("./public", { index: false }), render({ assets })] });
```

Answers `GET`/`HEAD` only, with `Content-Type`, ETag, conditional and range support;
falls through when nothing matches. `index: false` keeps `/` for the home route.
Options: `cacheControl`, `etag`, `lastModified` (same as `createFileResponse`), and
`filter(path)` where `path` is relative to the directory (a good place to hide
`segment.startsWith(".")` dotfiles). One `staticFiles()` call per directory.

## How the asset server works

`createAssetServer` compiles **one file at a time, when requested**. No entry points,
no module-graph analysis, no build output:

- TS/JSX → JS, imports stay exactly as written; bare specifiers resolve via import map.
- `getScriptEntry()`, `getHref()`, `getPreloads()` answer build-manifest questions at
  request time.
- Dev and production share one architecture; watching, minification, fingerprinting
  are settings.
- Caching is per module: changing one module invalidates only it.
- It is a fetch handler: `assets.fetch(request)` → `Response` or `null`.

Tradeoff: many small modules instead of a few bundles. Preloads + HTTP/2 make this
fine for most apps; treat bundling as a measured optimization, not a prerequisite.

```ts
// app/assets.ts
export const assets = createAssetServer({
  basePath: "/assets",
  rootDir: process.cwd(),
  allowFiles: ["app/routes.ts", "app/**/public/**"],
  allowPackages: ["remix"],
  denyFiles: ["app/**/*.test.*"],
});
```

Default mounts: `app/actions/public/entry.ts` → `/assets/app/actions/public/entry.ts`;
`node_modules/remix/...` → `/assets/npm/remix/...`. Give it a route:

```ts
// app/routes.ts
assets: get("/assets/*path")
// controller
actions: { async assets(context) { return (await assets.fetch(context.request)) ?? new Response("Not Found", { status: 404 }); } }
```

Pass the same instance to `render({ assets })`.

## Access control (security boundary, not build config)

- `allowFiles` — `app/**/public/**` exposes any file in a `public/` dir under `app/`;
  `app/routes.ts` is allowed separately so browser code can import `routes`.
- Every **local** import of a browser module must also be allowed; a browser module
  importing a server-only file is refused at compile time.
- `denyFiles` beats both allow lists (hence the test-file deny).
- `allowPackages` — each npm package browser code imports; its deps and optional deps
  come along, **peer deps do not**. ES modules only; CommonJS fails to compile.
- `scripts.external` leaves a specifier untouched (e.g. provided by your own import map).

Anything allowed is downloadable by anyone who knows the URL.

## Debugging asset resolution

`onError` gets compilation failures (default logs and responds `500`). Error codes:

| Code | Meaning |
|---|---|
| `IMPORT_NOT_ALLOWED` | Import resolved to a file no allow rule matches, or a deny rule matches |
| `IMPORT_OUTSIDE_MOUNTS` | File exists but no mount gives it a public URL |
| `IMPORT_NOT_SUPPORTED` | Non-script import such as `import "./styles.css"` |

`await assets.getAssetDetails("/assets/...")` reports `reachable` / `denied` /
`not-allowed` / `missing` / `unmapped` / `unsupported` plus `access.deniedBy`.
`getAssets()` lists every reachable file. CLI: `remix assets` and
`remix assets inspect <url-or-file>` (reads the `assets` section of `remix.json`).

## Scripts, import maps, preloads

```ts
const entry = "app/actions/public/entry.ts";
export async function getMainScriptEntry() { return await assets.getScriptEntry(entry); }
```

Call it **per request** (it changes under watch/HMR; it caches in between). The
`Document` renders `{ href, importMap, preloads }`:

```tsx
<ImportMap value={importMap} />
{preloads.map((h) => <link key={h} rel="modulepreload" href={h} />)}
<script type="module" src={href}></script>
```

`<ImportMap>` from `remix/component/server` merges the entry map with blocking client
entries so the document holds one complete map; frames can add mappings later.

How `clientEntry(import.meta.url, ...)` finds its script: `import.meta.url` is a
`file://` URL on the server; `render({ assets })` passes it to `assets.getScriptEntry()`
and injects the public href/preloads/import map. If you call `renderToStream()`
yourself, supply `resolveClientEntry(entryId, component)` returning
`{ href, importMap, preloads, exportName }`.

Barrel files: a named import through an `index.js` barrier is rewritten to the
defining module, but only for packages that declare `"sideEffects": false` (or a
list of side-effectful files) in `package.json`.

## Styles, images, fonts

Browser modules can import only scripts; everything else is a URL from `getHref()`:

```ts
files: { extensions: [".svg", ".png", ".jpg", ".woff2"] },
export const stylesheetHref = await assets.getHref("app/actions/public/app.css");
```

Stylesheets are served by default; other leaf files only when their extension is
listed. Relative `@import` and `url()` inside CSS are rewritten to asset URLs.
Preload fonts with `<link rel="preload" as="font" type="font/woff2" crossOrigin="anonymous">`.

`getHref()` is async server work and components render synchronously: resolve
before rendering and pass as props (shared assets in `app/assets.ts`, route-only
assets in the action).

## Transforms

```ts
files: {
  transforms: {
    resize: defineFileTransform({ extensions: [".png", ".jpg"], param: true, async transform(bytes, { param }) {
      let width = Number(param);
      if (!Number.isInteger(width) || width < 16 || width > 2000) throw new TypeError("Expected a width between 16 and 2000");
      return sharp(bytes).resize({ width }).toBuffer();
    }}),
    webp: defineFileTransform({ extensions: [".png", ".jpg"], async transform(bytes) {
      return { content: await sharp(bytes).webp({ quality: 80 }).toBuffer(), extension: ".webp" };
    }}),
  },
  cache: createFsFileCache(),
  cacheKey: process.env.GIT_COMMIT_SHA,
}
```

```ts
await assets.getHref("app/ui/public/thriller.jpg", { transform: [["resize", "400"], "webp"] });
// /assets/app/ui/public/thriller.jpg?transform=resize%3A400&transform=webp
```

Anyone can request any chain by editing the URL: validate params, keep bounds,
`files.maxRequestTransforms` defaults to `5`, `files.globalTransforms` runs after
request transforms (return `null` to skip). Without `files.cache` transforms
recompute on every request; `createFsFileCache()` writes under
`node_modules/.cache/remix/assets`.

## Watch and HMR

- **Restart on change:** `node --watch` for server code, `watch: true` for browser
  source, manual refresh. Simple, loses client state.
- **HMR:** run through `run()` from `remix/node-hmr` (child process with
  `REMIX_NODE_HMR` set) plus `hmr: { channel, moduleImporter }` and
  `scripts.loaders: [componentHmr()]` on the asset server.

```ts
// hmr.ts
run("server.ts", { nodeArgs: ["--import", "remix/node-tsx", "--import", "remix/component-hmr/node"] });
```

Server-rendered components refresh by listening for `server:update` in the browser
entry and calling `await app.frames.top.reload()`. Your modules can use
`import.meta.hot.accept()/dispose()/invalidate()`; find them by reading source, so
write them literally (no alias) and add `remix/assets/types/hmr` to `tsconfig` `types`.

## Production settings

```ts
sourceMaps: isDevelopment ? "external" : undefined,
minify: !isDevelopment,
fingerprint: isProduction,
watch: isDevelopment,
target: { chrome: "109", firefox: "115", safari: "16" },
scripts: { define: { "process.env.NODE_ENV": JSON.stringify(nodeEnv) } },
onError(error) { console.error("Asset compilation failed", error); return new Response("Internal Server Error", { status: 500 }); },
```

- No fingerprints: stable URLs, ETags, `Cache-Control: no-cache` (one revalidation
  per module per visit).
- Fingerprints: `/assets/app/ui/public/cart.@k3x9f2.ts` + `max-age=31536000, immutable`.
  Computed from disk, so they require `watch: false`.
- Import maps keep fingerprints fine-grained: changing one module changes one import
  map entry, not every importer's URL. Stylesheets have no import map, so an `@import`ed
  stylesheet's change cascades.
- Only current fingerprints are served: after a deploy, an open page may request a
  missing one and get a 404, so expect a reload.
- `sourceMaps` in production exposes your source. `scripts.define` inserts values as
  code (quote strings yourself).
- `assets.close()` during shutdown, after the HTTP server closes.

## Uploads

Form: `encType="multipart/form-data"` plus `<input type="file">`. `accept` filters
only the picker.

```ts
formData({
  uploadHandler: uploadCover,   // returns the value to put in the form, or nothing to omit it
  maxFiles: 1,
  maxFileSize: 5 * 1024 * 1024,
})
```

| Option | Default | Limits |
|---|---|---|
| `maxFileSize` | 2 MiB | Each file (also bounds one file's memory) |
| `maxFiles` | 20 | Number of files |
| `maxParts` | 1000 | Fields + files |
| `maxTotalSize` | `maxFiles * maxFileSize` + 1 MiB | Whole body |
| `maxHeaderSize` | 8 KiB | Headers per part |

The handler runs **while parsing**, before the action and before later fields are
read. Therefore:

- Authenticate/authorize in middleware **before** `formData()`, or anyone can fill storage.
- Check magic bytes, not the submitted `type` or filename.
- Store under a server-generated key in the action; a client-sent key is indistinguishable
  from a text field.
- Never use a submitted filename as a path; never derive extension/media type from it.
- Clean up stored files when a later step fails.

Limit errors come from `remix/form-data-parser` (`MaxFileSizeExceededError`,
`MaxTotalSizeExceededError`, `MaxFilesExceededError`, `MaxPartsExceededError`);
catch them in middleware placed before `formData()` and map to `413`/`400`.

Streaming large uploads: `remix/middleware/form-data/future` + `FileUpload` from
`remix/form-data-parser/future` streams into storage (filesystem/S3) without buffering.
The future upload is read-once, has no `slice()`, and these entrypoints may change.
Direct parsing: `remix/multipart-parser`, `remix/tar-parser`.

## Storage

```ts
export const coverStorage = createFsFileStorage("./storage/covers");
```

`FileStorage` is a `Map`-like interface: `set`, `get` (or `null`), `has`, `remove`,
`list({ prefix, limit, cursor, includeMetadata })`, `put` (returns a storage-backed
file). Backends: `remix/file-storage/memory` (tests), `/fs` (one server; `get()`
files stream lazily), `/s3` (`createS3FileStorage({ accessKeyId, secretAccessKey,
bucket, region })`; `endpoint` + `forcePathStyle: true` for MinIO/LocalStack).
`set()` streams multipart to S3; `put()` buffers to return the file, so prefer `set()`
for large files. Add a bucket lifecycle rule for incomplete multipart uploads.

## Sending files

```ts
return createFileResponse(file, request, { cacheControl: "no-cache" });
```

Provides `Content-Type`, `Content-Length`, ETag, `Last-Modified`, conditional
requests, `HEAD`, and byte ranges (ranges only for non-compressible media).
`staticFiles()` cannot serve a storage directory (hashed names, not keys), so uploads
need their own route — which is also where you check who may see the file. Same URL
+ changing content → `no-cache`; key-in-URL → immutable; per-user files → `private`.

Uploads get the stored type plus `X-Content-Type-Options: nosniff`, which does not
stop a browser rendering stored HTML/SVG on your origin. Validate to safe types or
send `Content-Disposition: attachment`.

On-disk files: `openLazyFile("./downloads/notes.pdf")` from `remix/fs`, then
`createFileResponse(file, request)`; unknown extensions via `defineMimeType()`
(`remix/mime`); `ContentDisposition` from `remix/headers` (RFC 8187 `filenameSplat`
for non-ASCII). Never read a large file into a `File`/`ArrayBuffer` first.
