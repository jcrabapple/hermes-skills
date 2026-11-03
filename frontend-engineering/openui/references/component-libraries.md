# Component Libraries & Prompt Generation

Sources: openui.com/docs/openui-lang/{defining-components,syntax} and the
repo's bundled agent skill (skills/openui). Version-sensitive: verify
exports against installed `node_modules/@openuidev/*` / `.d.ts` files.

## Built-in libraries (React, `@openuidev/react-ui`)

- `openuiLibrary` — general-purpose default: charts, tables, forms, cards, images, layout, modals, tabs. Root component: `Stack`.
- `openuiChatLibrary` — chat-optimized: `Card` root plus follow-ups, steps, callouts, list blocks, section blocks. Root: `Card`.
- Generate the system prompt: `openuiLibrary.prompt(openuiPromptOptions)`.
- Do NOT tell users they need a third-party library to get started. Wrap third-party React libs (Material UI, shadcn) in `defineComponent`; the schema still comes from `zod/v4`, the renderer can return any valid React element.
- Define a custom library only for domain-specific components or runtimes that cannot use the React UI package directly.

```ts
import { Renderer } from "@openuidev/react-lang";
import { openuiLibrary, openuiPromptOptions } from "@openuidev/react-ui";
import "@openuidev/react-ui/components.css";
import "@openuidev/react-ui/styles/index.css";

const prompt = openuiLibrary.prompt(openuiPromptOptions);
```

## Defining components (React)

Required fields in `defineComponent`:
1. `name` — the component call name in OpenUI Lang.
2. `props` — `z.object(...)`; Zod key order defines positional argument order.
3. `description` — appears in generated prompt signature lines.
4. `component` — renderer receiving `{ props, renderNode }`.

```tsx
import { createLibrary, defineComponent } from "@openuidev/react-lang";
import { z } from "zod/v4";

const StatCard = defineComponent({
  name: "StatCard",
  description: "Displays a metric label and value.",
  props: z.object({ label: z.string(), value: z.string() }),
  component: ({ props }) => <div><strong>{props.label}</strong><div>{props.value}</div></div>,
});

export const myLibrary = createLibrary({ root: "StatCard", components: [StatCard] });
```

- Use `import { z } from "zod/v4"` — works on both zod 3.25.x and 4. Install `zod` if missing. Use `.tsx` for files with JSX.
- Runtime variants: pass a Vue component from `@openuidev/vue-lang`, a Svelte component from `@openuidev/svelte-lang`; framework-agnostic work uses `@openuidev/lang-core` with an opaque renderer value (e.g. `null`).

Composition patterns:
- `.ref` composition: `props: z.object({ items: z.array(Item.ref) })`, render via `renderNode(props.items)`. Idiomatic — each child becomes a separate streamed line.
- Multi-child containers: `z.array(z.union([TextBlock.ref, CalloutBlock.ref]))`.
- `tagSchemaId(schema, "ActionExpression")` gives a readable name in generated prompt signatures for standalone helper schemas; without it the prompt shows `action?: any`. Components get names automatically; only non-component helpers need this.

## The `root` field

- `createLibrary({ root: "Stack", ... })` — must match one component `name`. If omitted, the prompt uses "Root" as a placeholder.
- Purposes: constrains the model to a known top-level wrapper; enables streaming (root statement first → shell renders immediately).

## componentGroups + notes

```ts
createLibrary({
  root: "Stack",
  components: [/* ... */],
  componentGroups: [
    { name: "Forms", components: ["Form", "FormControl", "Input", "Select"],
      notes: ["- NEVER nest Form inside Form."] },
  ],
});
```

- Groups become named sections in the generated prompt (otherwise a flat "Ungrouped" list); `notes` strings append right after the group's signatures as usage hints.

## PromptOptions

```ts
import type { PromptOptions } from "@openuidev/react-lang";
const options: PromptOptions = {
  preamble: "You are an assistant that outputs only OpenUI Lang.",
  additionalRules: ["Always use Card as the root for chat responses."],
  examples: [`root = Stack([title])\ntitle = TextContent("Hello", "large-heavy")`],
};
```

## LLM-generation best practices (from first-party docs)

- Keep schemas flat; prefer several simple components over one deeply nested one.
- Order Zod keys deliberately: required/distinctive props first, optional last (the LLM sees position 0 first).
- Descriptive component names (`PricingTable` over `Table3`); the `description` reinforces.
- Limit library size — every component costs system-prompt tokens and confuses the model.
- Use `.ref` for composition, not deep nesting.
- Provide 1-2 concrete examples in `PromptOptions`; big quality win for unusual shapes.
- Use `componentGroups` with notes to guide model choices (e.g. "Use BarChart for comparisons, LineChart for trends").

## CLI generation (`@openuidev/cli`)

```bash
npx @openuidev/cli@latest generate ./src/library.tsx --out ./src/generated/system-prompt.txt
npx @openuidev/cli@latest generate ./src/library.tsx --json-schema --out ./src/generated/component-spec.json
```

- Target module must export a library object with `prompt()` and `toJSONSchema()`.
- Export resolution order: `library`, then `default`, then any matching export.
- Auto-detects prompt options from `promptOptions`, `options`, or an export ending in `PromptOptions`.
