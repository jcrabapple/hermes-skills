# Compiler - `packages/compiler-core`, `packages/compiler-dom`, `packages/compiler-ssr`

Template -> AST -> transformed AST -> JavaScript render function.

## Pipeline

`baseCompile(source, options)` in `src/compile.ts`:

1. `baseParse(source, options)` (`src/parser.ts` + `src/tokenizer.ts`) builds a
   `RootNode` AST (`src/ast.ts`).
2. `transform(ast, options)` (`src/transform.ts`) walks nodes with the
   transform preset plus user `nodeTransforms` / `directiveTransforms`.
3. `generate(ast, options)` (`src/codegen.ts`) emits the render function
   `CodegenResult` (code + optional source map).

The preset from `getBaseTransformPreset(prefixIdentifiers)` - order matters:

- Node transforms: `transformVBindShorthand`, `transformOnce`, `transformIf`,
  `transformMemo`, `transformFor`, (`transformFilter` under `__COMPAT__`),
  `trackVForSlotScopes` + `transformExpression` (non-browser with
  `prefixIdentifiers`, and `transformExpression` in browser dev mode),
  `transformSlotOutlet`, `transformElement`, `trackSlotScopes`, `transformText`.
- Directive transforms: `{ on: transformOn, bind: transformBind,
  model: transformModel }`.
- All live in `src/transforms/` (`vIf`, `vFor`, `vOn`, `vBind`, `vModel`,
  `vSlot`, `vMemo`, `vOnce`, `transformElement`, `transformText`,
  `transformExpression`, `cacheStatic`, `transformSlotOutlet`, ...).

Errors flow through `src/errors.ts`: `ErrorCodes`, `errorMessages`,
`createCompilerError`, `defaultOnError`. Option types are in `src/options.ts`
(`CompilerOptions`, `ParserOptions`, `TransformOptions`, `CodegenOptions`,
`BindingMetadata`, `BindingTypes`).

## Extension points (public in `src/index.ts`)

- `baseParse`, `transform`, `generate`, `createTransformContext`,
  `createStructuralDirectiveTransform` (a directive that restructures the tree,
  e.g. `v-if`/`v-for` - returns `[NodeTransform, NodeTransform]`),
  `NodeTransform`, `DirectiveTransform`, `HoistTransform`.
- `getBaseTransformPreset(prefixIdentifiers)` returns `[NodeTransform[],
  Record<string, DirectiveTransform>]` - build a custom preset on top of it.
- Runtime helpers emitted by codegen are declared in `src/runtimeHelpers.ts`
  and must stay in sync with the runtime exports in
  `runtime-core/src/index.ts` (comment in that file says exactly this).
- Because compiler must not import runtime: any shared helper goes to
  `@vue/shared`.

## compiler-dom adds

- `parserOptions.ts` (HTML namespace/nesting), `htmlNesting.ts`,
  `validateHtmlNesting.ts`, `decodeHtmlBrowser.ts`.
- DOM transforms: `transformText`/`vHtml`/`vText`/`vShow`/`vStyle`-related
  `transformStyle`, `vOn` (event modifier parsing), `vModel`, `vBind` (`.prop`,
  `.camel`), `stringifyStatic.ts` (hoists repeated static subtrees into
  `createStaticVNode`), `ignoreSideEffectTags.ts`.
- Exports `compile()` (the one users call) plus `DOMErrorMessages`.

## compiler-ssr

Produces render functions that return SSR strings instead of vnodes; consumed
by `@vue/server-renderer` via `ssrCompile` helpers.

## Practical notes

- Optimized output only happens when the template is compiled ahead of time
  with a build step; runtime-compiled templates (`vue.esm-bundler.js`) still
  run the same pipeline in the browser, where `prefixIdentifiers` and module
  mode are not supported (`X_PREFIX_ID_NOT_SUPPORTED`,
  `X_MODULE_MODE_NOT_SUPPORTED`), and `cacheHandlers`/`scopeId` require module
  mode.
- `mode: 'module'` changes identifier prefixing and enables top-level scoping;
  it is what `@vitejs/plugin-vue`/`vue-loader` use at build time.
- Debugging compiler output: `nr dev-compiler` serves the Template Explorer at
  `http://localhost:3000` (also live at template-explorer.vuejs.org).
