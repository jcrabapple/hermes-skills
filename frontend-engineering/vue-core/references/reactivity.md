# @vue/reactivity - `packages/reactivity`

Framework-agnostic reactivity core. Published standalone and inlined into
renderer builds; other Vue packages re-export it. The API surface of truth is
`src/index.ts`.

## Key files

| File | Owns |
|---|---|
| `src/reactive.ts` | `reactive`, `shallowReactive`, `readonly`, `shallowReadonly`, `markRaw`, `toRaw`, `isProxy/isReactive/isReadonly/isShallow`, `createReactiveObject`, `targetTypeMap` |
| `src/baseHandlers.ts` | Proxy handlers for plain objects/arrays (get/set/deleteProperty/has/ownKeys) |
| `src/collectionHandlers.ts` | Proxy handlers for `Map`/`Set`/`WeakMap`/`WeakSet` |
| `src/ref.ts` | `ref`, `shallowRef`, `customRef`, `triggerRef`, `toRef`/`toRefs`, `unref`, `proxyRefs`, `toValue`, `createRef`, `propertyToRef` |
| `src/computed.ts` | `computed`, `ComputedRefImpl` |
| `src/effect.ts` | `ReactiveEffect` class, `effect()`, `stop`, `pauseTracking`/`enableTracking`/`resetTracking`, `onEffectCleanup`, batching (`batch`, `startBatch`, `endBatch`), `prepareDeps`, `cleanupDeps`, `isDirty`, `refreshComputed` |
| `src/dep.ts` | `track`, `trigger`, link management (`removeSub`, `removeDep`), `ITERATE_KEY`, `ARRAY_ITERATE_KEY`, `MAP_KEY_ITERATE_KEY` |
| `src/watch.ts` | `watch`, `traverse`, `getCurrentWatcher`, `onWatcherCleanup`, `WatchErrorCodes` |
| `src/effectScope.ts` | `effectScope`, `EffectScope`, `getCurrentScope`, `onScopeDispose` |
| `src/arrayInstrumentations.ts` | `reactiveReadArray`, `shallowReadArray` (instrumented array methods) |
| `src/constants.ts` | `TrackOpTypes`, `TriggerOpTypes`, `ReactiveFlags` |

## Model

- **Proxies, not getters.** `reactive()` returns a Proxy created by
  `createReactiveObject`. Only `Array`, `Map`, `WeakMap`, `Set` and `WeakSet`
  are instrumented among built-ins (README caveat); other built-ins stay raw.
- **Link-based dep graph.** `dep.ts` maintains `Link` edges between a dep (the
  property read) and a subscriber (effect/watcher/computed reading it). Reads
  call `track`, writes call `trigger`, which notifies linked subscribers.
- **Effect lifecycle.** `ReactiveEffect.run()` records itself as the active
  subscriber; each run first `prepareDeps` then `cleanupDeps`, so deps not
  touched in the current run are dropped. Dependencies are re-collected every run.
- **Computed pulls.** `ComputedRefImpl` is lazy: `isDirty` decides whether
  `refreshComputed` re-runs the getter; writes go through batching so a cascade
  notifies once, not N times.
- **Batching.** `batch(sub)` / `startBatch` / `endBatch` defer notifications
  while an update cascade runs, so one mutation causes one re-render.
- **`watch` sits on `ReactiveEffect`** with a scheduler; `traverse` powers deep
  watching, `onWatcherCleanup` powers cleanup callbacks.
- **Scopes own disposal.** `effectScope()` groups effects; `onScopeDispose`
  cleans them up together. Component lifecycles tie into this.
- **Tracking control.** `pauseTracking`/`enableTracking`/`resetTracking` run
  around internal writes so `trigger` never registers as a read.

## Decision rules

- Identity or atomic value -> `ref` / `shallowRef`; object graph -> `reactive`.
- `shallowRef` + `triggerRef` when only reference identity matters (large,
  mostly-static objects).
- `markRaw(obj)` opts an object out of proxying; `toRaw` returns the original.
- `customRef(factory)` for explicit get/set control (external sync); the factory
  receives `(track, trigger)`.
- `proxyRefs` is why `setup()` return values auto-unwrap, and why
  `RefUnwrapBailTypes` excludes `VNode` and instance-shaped objects.

## Standalone warning (README)

The standalone `@vue/reactivity` build stores internal links differently from
the copy inlined into a renderer bundle. Do not mix the two in one app; use the
renderer package's re-exports instead.

## Prior art credited (README)

Meteor Tracker, nx-js/observer-util, salesforce/observable-membrane.

## Verify claims against

`packages/reactivity/src/index.ts` (API list), `baseHandlers.ts` /
`collectionHandlers.ts` (handler behavior), `packages/reactivity/__tests__/`.
