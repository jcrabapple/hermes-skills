---
name: vue-core
description: Map vuejs/core packages, APIs, and dev workflow.
version: 0.1.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [Vue, JavaScript, Frontend, Monorepo]
---

# Vue Core (vuejs/core)

Structured notes on Vue 3's source monorepo: what each package owns, how the
compiler and runtime split, the public API surface, and the repo's build, test
and contribution rules. It covers the framework's internals, not application
usage (that lives at vuejs.org). Reference files cost nothing until needed,
load them with `skill_view(name="vue-core", file_path="references/<file>")`.

## When to Use

- "Where does X live in Vue?" (reactivity, diffing, compiler, SFC handling)
- Explaining how a template becomes a render function and then a DOM update
- Choosing a dist file, feature flag, or build format for `vue`
- Working inside the vuejs/core repo: scripts, tests, branch and PR rules
- Writing a custom renderer, compiler plugin, or SFC build-tool integration

## Prerequisites

- Read-only questions need no setup: inspect via `terminal` with the GitHub API
  or `gh` (authenticated on this machine), or `web_extract` on raw URLs.
- To run repo scripts: Node >= `20.0.0` (root `package.json` `engines`) with the
  version pinned in `.node-version`, plus pnpm at the version in the
  `packageManager` field (currently `pnpm@12.11.2`). `nr` from `@antfu/ni` is
  what the contributing guide uses to run scripts.

## Core Mental Model

- **Layered monorepo.** Every package lives under `packages/`; private tooling
  lives under `packages-private/` (`dts-test`, `dts-built-test`,
  `sfc-playground`, `template-explorer`, `vite-debug`). Dependency direction is
  one-way: `runtime-dom -> runtime-core -> reactivity`,
  `compiler-sfc -> compiler-dom -> compiler-core`, and the `vue` package pulls in
  `runtime-dom` plus `compiler-dom`.
- **Compiler and runtime never import each other.** Anything shared between
  them goes in `@vue/shared`. Cross-package imports use the package name
  (`import { h } from '@vue/runtime-core'`), never relative paths, and a
  non-type import or re-export must be declared as a real dependency in the
  importing package's `package.json`.
- **The compiler emits optimization hints, the runtime exploits them.**
  Compiled blocks carry `dynamicChildren` and `PatchFlags`; the diff enters
  "optimized mode" and only touches flagged parts. Hand-written render functions
  get `PatchFlags.BAIL` and are fully diffed.
- **Reactivity is a push/pull graph.** `dep.ts` links subscribers to deps;
  `ReactiveEffect` (effect.ts) tracks, `computed` pulls lazily until marked
  dirty, and `scheduler.ts` batches component re-renders into microtask flushes
  (`pre` jobs, then `post` callbacks).
- **The renderer is factory-parameterized.** `createRenderer(RendererOptions)` in
  `runtime-core/src/renderer.ts` takes `patchProp`, `insert`, `remove`,
  `createElement` etc.; `runtime-dom` is one such instantiation over DOM APIs,
  `runtime-test` over plain JS objects.
- **`__DEV__` / `__COMPAT__` / `__BROWSER__` / `__SSR__` compile-time flags**
  gate dev-only code. Keep dev code inside `__DEV__` so it tree-shakes; runtime
  bundle size is treated as more sensitive than compiler size.

## Quick Reference

| Task | Command (via `terminal`) |
|---|---|
| Install | `pnpm i` |
| Build all public packages | `nr build` |
| Build one package (fuzzy) | `nr build runtime-core` |
| Build with format flag | `nr build runtime-core -f global` |
| Type check the codebase | `nr check` |
| Watch-build for debugging | `nr dev runtime-core` (full name, no fuzzy match) |
| Unit tests (watch) | `nr test` |
| Single package / pattern | `nr test runtime-core`, `nr test <filePattern>` |
| Coverage | `nr test-coverage` |
| SFC Playground locally | `nr dev-sfc` |
| Template Explorer locally | `nr dev-compiler` |
| Build + check `.d.ts` | `nr build-dts`, `nr test-dts` |

Build formats: `global`, `esm-bundler`, `esm-browser`, `cjs`; `vue` also has
`global-runtime`, `esm-bundler-runtime`, `esm-browser-runtime`.

## How to Inspect Without Cloning

```bash
# package file tree
gh api repos/vuejs/core/git/trees/main?recursive=1 --jq '.tree[].path'
# read one source file
gh api repos/vuejs/core/contents/packages/reactivity/src/effect.ts \
  --jq '.content' | base64 -d
# or raw fetch + search_files locally after one curl to scratch space
```

## Reference Files

- `references/reactivity.md` - proxy/effect/dep graph, ref, computed, watch, scope.
- `references/runtime.md` - renderer, vnode/diff, components, scheduler, DOM layer.
- `references/compiler.md` - parse -> transform -> codegen pipeline and plugin points.
- `references/compiler-sfc.md` - SFC descriptor parsing and the facade-module workflow.
- `references/ssr.md` - server-renderer, streaming, hydration and strategies.
- `references/builds-and-flags.md` - dist file choice, feature flags, size rules.
- `references/dev-workflow.md` - scripts, tests, branches, PR and commit rules.

## Pitfalls

- **Don't import cross-package by relative path.** Export it from the source
  package and import by package name; aliases come from `scripts/aliases.js`,
  `tsconfig.json` paths and pnpm workspaces.
- **Don't use `@vue/shared` compiler-only helpers in runtime code** (e.g.
  `isHTMLTag`, `isSVGTag`) - they pull compiler-only code into runtime builds.
- **`nr build` does not type check** - it transpiles with rollup-plugin-esbuild.
  Run `nr check` (also run automatically on commit).
- **`nr dev` output is dev-only** and must never be published; it also needs the
  full package name, unlike `nr build` fuzzy matching.
- **Standalone `@vue/reactivity` must not be mixed** with a pre-bundled renderer
  build - internal storage differs, so reactivity links break. Use the
  renderer's re-exports instead.
- **Only `Array`, `Map`, `WeakMap`, `Set`, `WeakSet`** are instrumented among
  built-ins; other built-in objects are not reactive.
- **Don't open a PR for purely stylistic refactors** - the guide explicitly
  discourages them unless they improve performance or objective code quality.

## Verification

A question is answered when it names the exact package and file path (e.g.
`packages/runtime-core/src/renderer.ts`), and any command quoted was run via
`terminal` or read straight from `package.json` / the source rather than
reconstructed from memory.