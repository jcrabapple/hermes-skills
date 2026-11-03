# SSR and hydration - `packages/server-renderer`, `hydration*` files

## server-renderer (`packages/server-renderer/src/`)

Entry `src/index.ts` first calls `initDirectivesForSSR()` (registered by
`runtime-dom`), then exports:

- `renderToString(component | vnode, context)` - `renderToString.ts`, builds on
  `render.ts` (component -> string, `SSRContext`).
- Streaming: `renderToSimpleStream`, `renderToNodeStream`,
  `pipeToNodeWritable`, `renderToWebStream`, `pipeToWebWritable`
  (`renderToStream.ts`); `renderToStream` is deprecated.
- `SSRContext` type, plus the internal helpers re-exported via
  `./internal.ts`.

`src/helpers/`: `ssrRenderAttrs`, `ssrRenderList`, `ssrRenderSlot`,
`ssrRenderComponent`, `ssrRenderInterpolate`/`ssrInterpolate`,
`ssrRenderTeleport`, `ssrRenderSuspense`, `ssrRenderDirectiveProps`,
`ssrVModelHelpers`, and `ssrCompile` (wires `@vue/compiler-ssr` output).

## How SSR reuses the runtime (documented in `runtime-core/src/index.ts`)

`runtime-core` exposes a guarded `ssrUtils` object (`__SSR__` builds only) with
`createComponentInstance`, `setupComponent`, `renderComponentRoot`,
`setCurrentRenderingInstance`, `isVNode`, `normalizeVNode`,
`getComponentPublicInstance`, `ensureValidVNode`, `pushWarningContext`,
`popWarningContext`. These are internal: `@vue/server-renderer` is the
customer; user code should not rely on them.

## Client hydration

- `runtime-core/src/hydration.ts` - `hydrate()` walks the server-rendered DOM and
  adopts it instead of re-creating nodes; mismatches are reported through the
  compiler/runtime warning path.
- The renderer gets hydration behavior from `createHydrationRenderer` in
  `renderer.ts` (`packages/runtime-core/src/renderer.ts`).
- `hydrationStrategies.ts` exports `hydrateOnIdle`, `hydrateOnVisible`,
  `hydrateOnMediaQuery`, `hydrateOnInteraction` for selective hydration of
  Suspense boundaries.
- `NEED_HYDRATION` patch flag marks nodes whose server markup can differ from
  the client value (event listeners, `.prop` bindings) and forces patching even
  when values look equal. `CACHED` (-1) lets hydration skip static subtrees.

## Practical rules

- Server code runs with `process.env.NODE_ENV`-guarded CJS or `esm-bundler`
  builds (`vue.cjs.js` for `require()`); the client hydration build must be the
  matching dist format so both sides agree on compiled render functions.
- SSR render functions come from `@vue/compiler-ssr` via the SFC template
  compile path, not from the DOM compiler.
- Testing SSR helpers: `packages/server-renderer/__tests__/`.
