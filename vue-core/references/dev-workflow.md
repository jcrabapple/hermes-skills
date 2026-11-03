# Development workflow - `.github/contributing.md`, root `package.json`

## Toolchain

- Node at or above `.node-version`; `engines.node` is `>=20.0.0`.
- pnpm at the `packageManager` version (currently `pnpm@12.11.2`); `preinstall`
  runs `npx only-allow pnpm`.
- Recommended: `@antfu/ni` for `nr` (plain `npm run` works but needs `--` before
  extra args: `nr build runtime --all` == `npm run build -- runtime --all`).
- Stack: TypeScript, Vite + esbuild (dev bundling), Rollup (production), Vitest
  (tests), Prettier, ESLint.

## Scripts

| Script | What it does |
|---|---|
| `pnpm i` | install (first step after clone) |
| `nr build [pkg] [-f fmt] [-s]` | build public packages; fuzzy name match (`nr build runtime --all`); no type check |
| `nr build-dts` | `tsc -p tsconfig.build.json --noCheck` + rollup dts per package |
| `nr check` | `tsc --incremental --noEmit` (full type check) |
| `nr lint` / `nr format` | `eslint --cache .` / `prettier --write --cache .` |
| `nr dev <full-pkg> [-f fmt] [-s] [-i]` | watch-build for debugging (default `vue`, format `global`); `-i` inlines deps |
| `nr dev-sfc` | SFC Playground locally (fastest loop for playground-reproducible bugs) |
| `nr dev-esm` | watch-build `vue/dist/vue-runtime.esm-bundler.js` with deps inlined, for real-build repros |
| `nr dev-compiler` | builds + serves Template Explorer at `http://localhost:3000` |
| `nr test` | `vitest` (watch). `nr test <pkg>`, `nr test <filePattern>`, `nr test <pattern> -t 'name'` |
| `nr test run` | single run |
| `nr test-unit` / `nr test-e2e` | source tests / built-file browser tests |
| `nr test-coverage` | `vitest run --project unit* --coverage` (live at coverage.vuejs.org) |
| `nr test-dts` | build dts then run type tests in `packages-private/dts-test` |
| `nr test-dts-only` | re-run dts tests against already-built declarations |
| `nr bench` / `nr bench-compare` | vitest benchmarks into `temp/bench.json` |
| `nr size` / `nr size-global` / `nr size-esm` | bundle size reports |
| `nr release` | release script |

`run-s` = sequential, `run-p` = parallel (from npm-run-all2).

## Project structure (contributing guide)

- `reactivity` - reactivity system, standalone-usable.
- `runtime-core` - platform-agnostic runtime: vdom renderer, components, JS APIs;
  base for custom renderers.
- `runtime-dom` - browser runtime: DOM API, attrs, props, event handlers.
- `runtime-test` - lightweight test runtime rendering plain JS objects.
- `server-renderer` - SSR.
- `compiler-core` - platform-agnostic compiler + plugins.
- `compiler-dom` - browser-targeted compiler plugins.
- `compiler-sfc` - low-level SFC compilation utilities.
- `compiler-ssr` - compiler for SSR-optimized render functions.
- `shared` - cross-package environment-agnostic utils.
- `vue` - full build: runtime + compiler.
- `packages-private`: `dts-test`, `dts-built-test`, `sfc-playground` (deployed at
  play.vuejs.org), `template-explorer` (template-explorer.vuejs.org), `vite-debug`.

Cross-package import rules (enforced by convention):
1. Never import another package via relative path - export it from that package
   and import by package name (usually `@vue/...`).
2. Compiler must not import runtime, and vice versa; shared bits go to
   `@vue/shared`.
3. If package A does a non-type import (or re-exports a type) from B, B must be
   listed in A's `package.json` dependencies, because builds externalize them.

## Git hooks (simple-git-hooks, set up on `postinstall`)

- `pre-commit`: `pnpm lint-staged && pnpm check` (eslint --fix + prettier on
  staged `.ts/.tsx/.js/.json`, plus full type check).
- `commit-msg`: `node scripts/verify-commit.js` (commit message convention).
- Prettier formats on commit, so style is handled automatically.

## Branches and PR rules

- Two primary branches: `main` and `minor`. **Features that add API surface go
  to `minor`; everything else to `main`.**
- Issues: always via `https://new-issue.vuejs.org/`.
- Accepted PR kinds: bug fixes with a clear repro, widely applicable features,
  chores (batch typo/comment fixes). Stylistic refactors are discouraged unless
  they improve performance or objectively improve code quality - huge diffs pollute history.
- New features: add tests, justify the need; non-trivial API additions need a
  discussion first in `github.com/vuejs/rfcs` discussions.
- Tick "Allow edits from maintainers"; use `(fix #xxxx)` in bugfix PR titles;
  provide a detailed description with a live demo preferred; make sure tests pass.
- Check bundle/perf cost: dev-only code under `__DEV__`, runtime size matters
  more than compiler size.

## Testing conventions (contributing guide)

- Tests are collocated in each package's `__tests__/` directory (Vitest).
- Use the minimal API needed: if a case can be tested without the reactivity
  system or a component, do that.
- Platform-agnostic behavior and low-level vdom assertions -> `@vue/runtime-test`;
  platform-specific runtimes only when asserting platform-specific behavior.
- Coverage (coverage.vuejs.org) is guidance for finding untested API surface,
  not a target: don't add tests that only raise coverage.
- Type tests live in `packages-private/dts-test`; `nr test-dts` builds
  declarations first, `nr test-dts-only` reuses them.
