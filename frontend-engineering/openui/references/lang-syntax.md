# OpenUI Lang Syntax & Runtime (v0.5)

Language grammar, streaming rules, reactive state, data wiring, built-ins.
Sources: openui.com/docs/openui-lang/{syntax,reactive-state,queries-mutations,builtins,specification-v05}.
Version-sensitive: re-verify against the installed package or the v0.5 spec
page before relying on exact signatures.

## Grammar

- Line-oriented, assignment-based: `identifier = Expression`. One statement per line.

Expression types:

| Type | Syntax | Example |
| --- | --- | --- |
| Component call | `TypeName(arg1, arg2)` | `CardHeader("Title", "Subtitle")` |
| String | `"text"` | `"hello"` |
| Number | `42`, `3.14`, `-1` | `3.14` |
| Boolean | `true` / `false` | `true` |
| Null | `null` | `null` |
| Array | `[a, b, c]` | `[col1, col2]` |
| Object | `{key: value}` | `{variant: "info"}` |
| Reference | `identifier` | `nameField` |

Core rules:

- First statement is the entry point. For library prompts, start with `root = Stack(...)`.
- Always define `root = (...)`; no `root` means nothing renders. Put `root` first so the shell streams immediately.
- Arguments are positional, mapped by Zod schema key order. Optional args may be omitted from the end.
- Forward references allowed: `root = Stack([chart])` may appear before `chart = ...`.
- Use double-quoted strings.
- Named arguments are not supported.

Example program (docs):

```text
root = Stack([title, form])
title = TextContent("Sign up", "large-heavy")
form = Form("signup", [nameField, emailField], actions)
nameField = FormControl("Name", Input("name", "Your name", "text", ["required"]))
emailField = FormControl("Email", Input("email", "you@example.com", "email", ["required", "email"]))
actions = Buttons([submitBtn, cancelBtn], "row")
submitBtn = Button("Submit", "submit:signup", "primary")
cancelBtn = Button("Cancel", "action:cancel", "secondary")
```

## Common default-library signatures

| Component | Signature |
| --- | --- |
| `Stack` | `Stack(children, direction?, gap?, align?, justify?, wrap?)` |
| `Card` | `Card(children, variant?, direction?, gap?, align?, justify?, wrap?)` |
| `TextContent` | `TextContent(text, size?)` |
| `Form` | `Form(name, fields, buttons)` |
| `FormControl` | `FormControl(label, input, hint?)` |
| `Input` | `Input(name, placeholder?, type?, rules?)` |
| `Select` | `Select(name, items, placeholder?, rules?)` |
| `Button` | `Button(label, action, variant?, type?, size?)` |
| `Buttons` | `Buttons(buttons, direction?)` |
| `Tabs` | `Tabs(items)` |
| `TabItem` | `TabItem(value, trigger, content)` |
| `Table` | `Table(columns)` |
| `Col` | `Col(label, data, type?)` |
| `BarChart` | `BarChart(labels, series, variant?, xLabel?, yLabel?)` |

Full generated signatures: `openuiLibrary.prompt(openuiPromptOptions)`.

## Reactive state ($variables)

- Declare: `$name = defaultValue` (e.g. `$days = "7"`, `$showEdit = false`).
- Passing a `$variable` into a binding prop creates a two-way binding (input writes it, UI reads it).
- Read it in any expression; changes re-evaluate everything that references it.
- Conditional rendering via ternary: `$showEdit ? editForm : null`, `status == "error" ? Callout("error", "Failed", errorMsg) : null`.
- Reactivity cascade: `$variable` changes → bound inputs update, referencing `Query` args re-fetch, expressions re-evaluate, UI re-renders. No wiring needed.

```text
$days = "7"
root = Stack([filter, total])
filter = Select("days", [SelectItem("7", "7 days"), SelectItem("30", "30 days")], null, null, $days)
total = TextContent("Showing " + $days + " days")
```

Generated signatures are the truth source for binding props (e.g. `Input`/`Select` expose `value?: $binding<...>` near the end of their argument lists in the React UI library).

## Query & Mutation

The LLM generates the wiring; the runtime executes server-exposed tools via the Renderer `toolProvider` (function map or MCP client).

- `data = Query("list_tickets", {}, {rows: []})` — tool name, args object, default value (renders before the tool responds). Reads on load; re-fetches when referenced `$variables` change. Optional 4th arg = auto-refresh in seconds: `Query("get_server_health", {}, {cpu: 0, memory: 0}, 30)`.
- `createResult = Mutation("create_ticket", {title: $title})` — inert until triggered by `@Run`.
- Both must be top-level statements, never inline component arguments.
- Results are plain data; dot notation plucks columns: `data.rows.title`, `data.rows.day` (column pluck for `Col`/`Series`).
- Mutation feedback via status ternaries: `createResult.status == "error" ? Callout("error", "Failed", createResult.error) : null`.

```text
todos = Query("list_todos", {}, {rows: []})
createTodo = Mutation("create_todo", {title: $title})
btn = Button("Create", Action([@Run(createTodo), @Run(todos), @Reset($title)]), "primary")
```

## Built-ins (@-prefixed)

Built-ins require `@` — bare names like `Count(...)` are invalid. They enter the system prompt when `toolCalls` or `bindings` is enabled; used mostly with Query results.

Aggregation: `@Count(array)`, `@Sum(array)`, `@Avg(array)`, `@Min(array)`, `@Max(array)`, `@First(array)`, `@Last(array)`.

Filter/sort:
- `@Filter(array, field, op, value)` — ops `==`, `!=`, `>`, `<`, `>=`, `<=`, `contains`.
- `@Sort(array, field, direction?)` — direction `"asc"` (default) or `"desc"`.

Math: `@Round(number, decimals?)`, `@Abs(number)`, `@Floor(number)`, `@Ceil(number)`.

Iteration: `@Each(array, "loopVar", template)` — e.g. `@Each(tickets.rows, "t", Tag(t.priority, null, "sm"))`.

Composition (KPI pattern): `@Count(@Filter(tickets.rows, "status", "==", "open"))`.

Action steps (inside `Action([...])` on buttons):
- `@Run(ref)` — execute a Mutation or re-fetch a Query.
- `@Set($var, value)` — set one variable (`@Set($days, "30")`).
- `@Reset($var1, $var2)` — restore variables to declared defaults.
- `@ToAssistant("msg")` — send a message to the LLM.
- `@OpenUrl("url")` — open a URL in a new tab.

## Streaming semantics

- Mid-stream, unresolved forward references are expected and normal.
- After the stream ends, inspect parser/renderer errors: unknown components, missing required props, excess positional args, inline `Query`/`Mutation`, runtime errors, unresolved refs.
- Treat these errors as LLM-correctable feedback for the next model turn.
