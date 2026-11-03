# SFC compilation - `packages/compiler-sfc`

Lower-level utilities that turn a `.vue` file into script, template and style
blocks. Used by `@vitejs/plugin-vue` and `vue-loader`; as of 3.2.13+ it ships as
a dependency of `vue`, so consumers deep-import `vue/compiler-sfc` instead of
installing it separately.

## Public API (`src/index.ts`)

- `parse(source, options)` -> `SFCParseResult` with `SFCDescriptor`
  (`script`, `template`, `style` blocks, custom blocks, `parseCache`).
- `compileScript(descriptor, options)` -> runs `<script setup>`, CSS var
  injection, `defineProps`/`defineEmits`/`defineModel`/`defineSlots`/
  `defineExpose`/`defineOptions` macros (see `src/script/*`).
- `compileTemplate(descriptor, options)` -> compiles the template to a render
  function, optionally against a previously compiled script AST.
- `compileStyle` / `compileStyleAsync` -> `<style scoped>` (`src/style/pluginScoped.ts`),
  `<style module>`, CSS variables (`src/style/cssVars.ts`), preprocessors
  (`src/style/preprocessors.ts`), `pluginTrim.ts`.
- `rewriteDefault` / `rewriteDefaultAST` - rewrites `export default {...}` to a
  temp variable so metadata can be attached.
- Type helpers: `resolveTypeElements`, `inferRuntimeType`,
  `extractRuntimeProps`, `extractRuntimeEmits`, `invalidateTypeCache`,
  `registerTS`.
- Re-exported tools: `MagicString`, `babelParse` (from `@babel/parser`),
  `walk` (estree-walker), `generateCodeFrame`, `walkIdentifiers`,
  `extractIdentifiers`.

## Why the API is low-level (README)

1. **Separate HMR per block** - template updates must not reset component
   state; style updates must not re-render.
2. **Preprocessor delegation** - `<style lang="scss">` goes to the tool's own
   loader/plugin.
3. **Blocks may compile in different contexts** (e.g. `thread-loader`), so no
   block can assume it has the whole file.

## Facade-module workflow

The build tool emits a facade module that imports itself with query strings, so
each block becomes a virtual module:

```js
import script from '/project/foo.vue?vue&type=script'
import { render } from '/project/foo.vue?vue&type=template&id=xxxxxx'
import '/project/foo.vue?vue&type=style&index=0&id=xxxxxx'
script.render = render
script.__file = 'example.vue'
script.__scopeId = 'xxxxxx'
export default script
```

High-level steps (README):
1. Facade transform: `parse` -> descriptor -> emit the facade module.
2. Script transform: `compileScript` (or inline + `rewriteDefault`).
3. Template transform: `compileTemplate` -> render function code.
4. Style transform: `compileStyle` for scoped/module/CSS vars.

Options travel via the query string. Real usage: `@vitejs/plugin-vue` and
`vue-loader`.

## Practical notes

- `parseCache` is exported as a plain `Map<string, SFCParseResult>` on purpose
  so LRU internals stay private (issue #9521).
- `shouldTransformRef` is a deprecated stub that always returns `false`, kept so
  older `vite-plugin-vue` versions keep working.
- `src/script/resolveType.ts` drives runtime type inference for
  `defineProps`/`defineEmits` from TS types; `importUsageCheck.ts` warns about
  identifiers that would be removed by the compile step.
