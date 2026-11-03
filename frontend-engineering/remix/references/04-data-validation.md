# Data and Validation

Source: `/data-and-validation`. Two modules: `remix/data-table` for persistence
and `remix/data-schema` for untrusted input. Examples use SQLite with an albums /
tracks schema.

## Describe rows

```ts
import { column as c, table, type TableRow } from "remix/data-table";

export const albums = table({
  name: "albums",
  columns: { id: c.text(), title: c.text(), artist: c.text(), year: c.integer() },
});

export type Album = TableRow<typeof albums>;
```

`id` is the default primary key; override with `primaryKey`. `table(...)` is
metadata only — it does not create SQL tables.

## Migrations

```
db/migrations/0001_create_albums/{up.sql,down.sql}
```

Numeric prefixes fix the order; keep the width constant (`0001`, `0002`). Put
real constraints in SQL (foreign keys, `unique`, `check`) — they apply to every
client, not just Remix.

```ts
export const db = createSqliteDatabase({
  filename: fileURLToPath(new URL("../albums.sqlite", import.meta.url)),
  foreignKeys: true,
});

export async function migrateDatabase() {
  let migrations = await loadMigrations(fileURLToPath(new URL("../db/migrations/", import.meta.url)));
  await db.migrate(migrations);
}
```

- `foreignKeys: true` is required: SQLite leaves enforcement off by default.
- Single process: `await migrateDatabase()` in `server.ts` before `listen`.
  Multiple processes: run migrations once as a deploy step.
- The runner journals applied migrations in `data_table_migrations` (name and
  checksum). Editing an applied migration throws on the next run — add a new one.
- `db.migrate(...)` also supports dry-run plans, bounded rollbacks, and targets;
  `remix db` covers CLI use.
- `await db.close()` on shutdown.

## Put the database on request context

Importing `db` directly in controllers is the simplest option. Middleware is the
alternative when controllers should not import the connection module:

```ts
export const databaseContext = createContextKey<Database>();

export function loadDatabase(): Middleware<{ key: typeof databaseContext; value: Database; property: "db" }> {
  return (context, next) => {
    context.set(databaseContext, db, { property: "db" });
    return next();
  };
}
```

`property: "db"` is what makes `context.db` exist as well as `context.get(databaseContext)`.
This stores the shared instance; it does not open a connection or start a
transaction per request. Add `loadDatabase()` after `staticFiles()` and before
`formData()` / `render()`.

## Reads and writes

- `db.create(table, values)` inserts; `db.find(table, key)` returns a row or `null`;
  `db.update(table, key, values)`; the `remix/data-table` overview covers the rest.
- In an action, a missing row is a `404` response, not an exception.

## Input schemas

Form fields always arrive as text, so coerce before validating:

```ts
const albumText = s.string().transform((v) => v.trim()).pipe(checks.minLength(1));
const albumYear = coerce.number().refine((v) => Number.isInteger(v) && v > 0, "Enter a positive whole year");

export const albumForm = f.object({
  title: f.field(albumText),
  artist: f.field(albumText),
  year: f.field(albumYear),
});
```

- `f.field(...)` reads the first value, rejects files, passes missing values as
  `undefined`.
- `f.object(...)` selects only declared fields, so a smuggled `id` never reaches
  the update.
- `s.parseSafe(schema, input)` → `{ success, value }` or `{ success: false, issues }`;
  `s.parse(...)` throws instead.
- Trim before length checks or whitespace-only input passes.

Query strings use the same helpers with `URLSearchParams`:

```ts
export const albumSearch = f.object({
  query: f.field(s.defaulted(s.string(), "")),
  page: f.field(s.defaulted(coerce.number().refine((v) => Number.isInteger(v) && v > 0, "Invalid page"), 1)),
  genres: f.fields(s.array(s.string()), { name: "genre" }),
});
// s.parseSafe(albumSearch, context.url.searchParams)
```

Encoding realities:

- Unchecked checkbox is **absent**; `s.optional(s.literal("yes")).transform((v) => v === "yes")`
  yields a boolean. `coerce.boolean()` accepts `"true"`/`"false"`, not `"on"`.
- Empty text input is `""`, not `undefined`; `optional()`/`defaulted()` do not make
  blanks valid.
- Files: `f.file(...)`, `f.files(...)`; parse multipart with limits first.

## Queries and relations

```ts
export const recentAlbums = query(albums)
  .select({ id: albums.id, title: albums.title, year: albums.year })
  .orderBy("year", "desc")
  .limit(20);
// await context.db.exec(recentAlbums)
```

`query()` builds without a connection and runs nothing until `db.exec(...)`.
`db.query(albums)` chains directly with `.all()` / `.first()`.

```ts
export const albumTracks = hasMany(albums, tracks, { foreignKey: "album_id" });
export const trackAlbum = belongsTo(tracks, albums, { foreignKey: "album_id" });

let album = await db.find(albums, "thriller", {
  with: { tracks: albumTracks.orderBy("position", "asc") },
});
```

`with` names the returned property and is typed (`album.tracks` is a track-row
array). `hasOne(...)` for a single row, `hasManyThrough(...)` through a join table.
Descriptors shape queries only; the SQL foreign key is what enforces integrity.

Raw SQL stays parameterized:

```ts
let result = await context.db.exec(sql`select id, title from albums where artist = ${artist}`);
```

`${artist}` becomes a bound value. Raw SQL skips table hooks and cannot infer the
result shape from a table definition.

## Write rules and hooks

A `validate({ operation, value })` hook on `table(...)` rejects bad writes from any
caller (seed scripts, imports), returning `fail("Title is required", ["title"])`;
failure raises `DataTableValidationError`. Write payloads are partial, so check a
field only on create or when the update supplies it.

| Hook | Runs |
|---|---|
| `beforeWrite` | Before `validate`; normalize the payload |
| `afterWrite` | After a successful write, with affected-row metadata |
| `beforeDelete` | Before a delete; can reject |
| `afterDelete` | After a successful delete, with row count |
| `afterRead` | Loaded rows, including relations and rows returned from writes |

Hooks are synchronous and do not open transactions. `afterRead` may receive a
projection (`{ id, title, year }`), so check field presence. Predicates in `where`,
`having`, and joins are not validated by hooks.

Split responsibilities: request schemas for one operation's shape, table hooks for
rules shared by all app writes, SQL constraints for rules other clients must obey.

## Transactions

```ts
try {
  await db.transaction(async (tx) => {
    await tx.create(albums, { id: "blue", title: "Blue", artist: "Joni Mitchell", year: 1971 });
    await tx.create(tracks, { id: "all-i-want", album_id: "blue", title: "All I Want", position: 1 });
  });
} catch (error) { /* rolled back */ }
```

Use `tx` for everything inside. Resolving commits; throwing or a rejected promise
rolls back. Returning an error `Response` is still a successful callback return and
does **not** roll back. Transactions cannot undo email or third-party calls — keep
that outside, or record it for later.

## PostgreSQL and MySQL

```ts
createPostgresDatabase({ connectionString: process.env.DATABASE_URL }); // npm i pg
createMysqlDatabase({ uri: process.env.DATABASE_URL, multipleStatements: true }); // npm i mysql2
```

- Postgres supports transaction options such as `{ isolationLevel: "serializable" }`
  as the second argument to `db.transaction(...)`.
- `multipleStatements: true` lets the migration runner send each file as one script.
- MySQL has no `RETURNING`, so `{ returnRows: true }` bulk inserts are unavailable.
- MySQL has no transactional DDL: a failed `create table` takes effect and cannot
  be rolled back, so a failed migration may need repair.
- Adapters own the pool when created from config; `await db.close()` on shutdown.
