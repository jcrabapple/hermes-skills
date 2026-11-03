# Runtime layer - `packages/runtime-core`, `packages/runtime-dom`, `packages/runtime-test`

Platform-agnostic rendering, components and JS APIs, plus the DOM
instantiation of the renderer.

## runtime-core: key files

| File | Owns |
|---|---|
| `src/renderer.ts` | `createRenderer`, `createHydrationRenderer`, `baseCreateRenderer` and the whole diff: `patch`, `processElement`, `mountElement`, `patchElement`, `processFragment`, `processComponent`, `mountComponent`, `updateComponent`, `setupRenderEffect`, `updateComponentPreRender`, `patchChildren`, `patchKeyedChildren`, `patchUnkeyedChildren`, `patchBlockChildren`, `patchProps`, `unmount`, `unmountComponent` |
| `src/component.ts` | `createComponentInstance`, `setupComponent`, `setupStatefulComponent`, `handleSetupResult`, `finishComponentSetup`, `createSetupContext`, `registerRuntimeCompiler`, `getComponentPublicInstance` |
| `src/vnode.ts` | `createVNode`, `h`, `cloneVNode`, `mergeProps`, `Fragment`/`Text`/`Comment`/`Static`, `normalizeVNode`, `normalizeChildren`, `openBlock`/`createBlock`, `traverseStaticChildren` |
| `src/scheduler.ts` | `queueJob`, `queuePostFlushCb`, `flushJobs`, `flushPreFlushCbs`, `flushPostFlushCbs`, `flushOnAppMount`, `nextTick`, `SchedulerJobFlags`, `RECURSION_LIMIT = 100` |
| `src/apiCreateApp.ts` | `createAppAPI`, `App`/`AppContext` types, `app.use/mount/unmount/provide` |
| `src/apiWatch.ts`, `apiComputed.ts`, `apiInject.ts`, `apiLifecycle.ts` | `watch`, `computed`, `provide`/`inject`, lifecycle hooks registration |
| `src/componentProps.ts`, `componentEmits.ts`, `componentSlots.ts`, `componentPublicInstance.ts` | props normalization, emits validation, slots proxy, the `$`-prefixed public instance |
| `src/components/` | `Teleport`, `Suspense`, `KeepAlive`, `BaseTransition` |
| `src/hydration.ts`, `hydrationStrategies.ts` | `hydrate`, `hydrateOnIdle`/`Visible`/`MediaQuery`/`Interaction` |
| `src/errorHandling.ts` | `handleError`, `callWithErrorHandling`, `callWithAsyncErrorHandling`, `ErrorCodes` |
| `src/hmr.ts`, `devtools.ts`, `featureFlags.ts` | HMR runtime, devtools hook, `__VUE_*` flags |
| `src/compat/` | Vue 2 compatibility layer (behind `__COMPAT__`) |

## runtime-core model

- **Renderer is a factory.** `createRenderer(options: RendererOptions)` takes
  `patchProp, insert, remove, createElement, createText, createComment,
  setElementText, parentNode, nextSibling, setScopeId, cloneNode,
  insertStaticContent`. `baseCreateRenderer` returns `{ render, patch,
  umount, createApp }`. `createHydrationRenderer` reuses the same logic with
  hydration paths.
- **Diff strategy.** `patch()` dispatches by vnode shape (`processElement`,
  `processFragment`, `processText`, `processComponent`). Children diffing in
  `patchChildren` switches on `ShapeFlags` and `PatchFlags`: if the new vnode
  has `dynamicChildren` and a positive patch flag, `patchBlockChildren` only
  visits flagged nodes (optimized mode); otherwise full keyed/unkeyed diff.
- **Component updates.** A component's render effect is created in
  `setupRenderEffect`. When its deps change, `updateComponent` runs, comparing
  props with `hasPropsChanged`; otherwise `updateComponentPreRender` re-renders
  with the new vnodes. Changes are batched through `scheduler.ts` so a burst of
  mutations yields one flush (`pre` jobs first, then `post` callbacks like
  `onMounted`/`watch(..., { post })`), and `nextTick()` resolves after the
  current flush.
- **Scheduler job flags.** `QUEUED`, `PRE`, `ALLOW_RECURSE` (component update
  functions and watch callbacks may re-trigger themselves), `DISPOSED`.
  Recursion is capped at `RECURSION_LIMIT = 100`.
- **Instance lifecycle.** `createComponentInstance` -> `setupComponent` ->
  `setupStatefulComponent` (runs `setup()`, `handleSetupResult`) ->
  `finishComponentSetup` (template compile fallback via
  `registerRuntimeCompiler`, options API merge).
- **Public API surface** is enumerated in `src/index.ts`; it is grouped into
  core API, `<script setup>` macros, advanced API, custom renderer API, internal
  (compiler-generated helpers like `withCtx`, `renderSlot`, `renderList`), SSR
  utils, and the 2.x compat block. Internal and SSR sections are marked
  `@internal` and may change between versions.

## runtime-dom

- `src/nodeOps.ts` + `src/patchProp.ts` implement `RendererOptions` over DOM;
  `patchProp` delegates to `modules/` (`attrs`, `class`, `events`, `props`,
  `style`) in order.
- `src/directives/` (`vModel`, `vOn`, `vShow`), `src/components/` (`Transition`,
  `TransitionGroup`), `src/apiCustomElement.ts` (defineCustomElement),
  `src/helpers/useCssVars.ts` / `useCssModule.ts`.
- Entry `src/index.ts` calls `initDirectivesForSSR()` hooks consumed by
  `@vue/server-renderer`.

## runtime-test

Renders to plain JS objects (`TestElement` in `src/nodeOps.ts`); faster than
JSDOM and guaranteed DOM-agnostic. Also the reference implementation for custom
renderers. Utilities: `nodeOps`, `dumpOps`, `render`, `triggerEvent`, tree
serializers.

```js
import { h, render, nodeOps, dumpOps } from '@vue/runtime-test'
const root = nodeOps.createElement('div')
render(h(App), root)
const ops = dumpOps()
```

## Flag tables (from `packages/shared/src/`)

**PatchFlags** (compiler hints, combine with `|`, test with `&`; special flags
are negative and are compared with `===`):

| Flag | Value | Meaning |
|---|---|---|
| TEXT | 1 | dynamic textContent |
| CLASS | 1<<1 | dynamic class |
| STYLE | 1<<2 | dynamic style (static styles pre-compiled/hooked) |
| PROPS | 1<<3 | dynamic non-class/style props + `dynamicProps` array |
| FULL_PROPS | 1<<4 | dynamic prop keys; full prop diff required |
| NEED_HYDRATION | 1<<5 | needs hydration (listeners, `.prop` bindings) |
| STABLE_FRAGMENT | 1<<6 | fragment children order never changes |
| KEYED_FRAGMENT | 1<<7 / UNKEYED_FRAGMENT 1<<8 | fragment keying |
| NEED_PATCH | 1<<9 | ref/directive hooks only |
| DYNAMIC_SLOTS | 1<<10 | component with dynamic slots; always force-updated |
| DEV_ROOT_FRAGMENT | 1<<11 | dev-only root comment fragment |
| CACHED | -1 | cached static vnode; hydration may skip subtree |
| BAIL | -2 | exit optimized mode (manual render functions) |

**ShapeFlags**: ELEMENT 1, FUNCTIONAL_COMPONENT 2, STATEFUL_COMPONENT 4,
TEXT_CHILDREN 8, ARRAY_CHILDREN 16, SLOTS_CHILDREN 32, TELEPORT 64,
SUSPENSE 128, COMPONENT_SHOULD_KEEP_ALIVE 256, COMPONENT_KEPT_ALIVE 512.

**SlotFlags**: STABLE 1 (slot captures own deps), DYNAMIC 2 (references scope
or has v-if/v-for; parent must force child update), FORWARDED 3 (`<slot/>`
forwarded; resolved at runtime in `normalizeChildren`).

## Custom renderer recipe

```ts
import { createRenderer } from '@vue/runtime-core'
const { render, createApp } = createRenderer({ patchProp, insert, remove, createElement /* ... */ })
```

`@vue/runtime-core` is published only for typing and custom renderers, not for
applications directly.
