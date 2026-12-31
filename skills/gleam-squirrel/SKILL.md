---
name: gleam-squirrel
description: Use when a Gleam project uses squirrel for Postgres queries, when adding or editing `.sql` files under a `sql/` directory, when a generated `sql.gleam` is involved, or on squirrel errors such as "Unsupported type", "Outdated file", "Cannot overwrite file", or a pog `UnexpectedResultType` decode error from a generated query.
---

# Squirrel

Squirrel connects to a live Postgres (16+), asks it for the types of each `.sql` file, and generates typed Gleam functions that run on `pog`. Edit the `.sql` and regenerate; never edit the generated `sql.gleam`.

Behaviour below was checked against squirrel 4.7.0 and pog 4.1.0.

## Setup

```sh
gleam add squirrel --dev
gleam add pog                              # always imported by generated code
gleam add gleam_json gleam_time youid      # only those matching the types you use
```

Squirrel reads `DATABASE_URL` (`postgres://user:pass@host:port/db?connect_timeout=5`), else the `PG*` variables; the database defaults to the Gleam project name. It does not read `.env`. Apply migrations before generating.

## Workflow

1. Write one query per file: `src/my_app/sql/find_recipe.sql`. The file name must be a valid Gleam function name.
2. Run `gleam run -m squirrel`.
3. Read the generated row type in `src/my_app/sql.gleam` and check every `Option` against what the query can return.
4. Commit both the `.sql` and `sql.gleam`.

```sql
-- Find a recipe by title.
select id, title, author from recipe where title = $1
```

```gleam
import my_app/sql
import pog

pub fn find(db: pog.Connection, title: String) {
  case sql.find_recipe(db, title) {
    Ok(pog.Returned(rows: [row, ..], ..)) -> Ok(row)
    Ok(pog.Returned(rows: [], ..)) -> Error("not found")
    Error(_) -> Error("query failed")
  }
}
```

- `find_recipe.sql` gives `sql.find_recipe` and `sql.FindRecipeRow`. To rename the row type, rename the file.
- Leading `--` lines become the function's doc comment.
- Each `sql/` directory under `src`, `test` or `dev` becomes one sibling `sql.gleam`.
- Arguments follow `$1`, `$2`, ... order. A name is inferred only from `column = $n`; others (`any($1)`, `values ($1)`, `nullif($1, ...)`) are `arg_n`. They have no labels, so pass them positionally.
- A query returning no columns gives `pog.Returned(Nil)`. Add `returning` to get rows.
- Any query error stops generation for every file.

## Nullability

This is where generated code compiles but fails at runtime. Squirrel gets `Option` right for plain table columns and for columns taken straight from an outer join. It types **every computed column as non-null**, so a null there makes the whole query return `Error(pog.UnexpectedResultType(_))`.

Override by suffixing the alias, in double quotes. The suffix is dropped from the field name:

| Alias | Field |
|---|---|
| `as "total?"` | `total: Option(_)` |
| `as "body!"` | `body: _`, never `Option` |

| Column | Inferred | Do |
|---|---|---|
| `sum`, `max`, `min`, `avg`, also with `over ()` | non-null | `sum(qty) as "total?"`, or `coalesce(sum(qty), 0) as total` |
| `count(*)` | non-null | nothing, correct |
| Expression on a nullable value: `upper(c.body)`, `a \|\| b`, `null::int` | non-null | `"name?"` |
| Scalar subquery `(select ... limit 1)` | non-null | `"name?"`, unless it only selects `count(*)` |
| Outer join column read through a `materialized` CTE | non-null | `"name?"` |
| Same outer join column selected twice | only the last is `Option` | `"name?"` on the others |
| Any view column | `Option` | `"name!"` where it cannot be null |
| Nullable column filtered by `is not null` | `Option` | `"name!"` |

## Nullable parameters

Parameters are never `Option`. Either write two queries (`set_author.sql`, and `clear_author.sql` with `set author = null`) and pick with a `case` in Gleam, or use a sentinel:

```sql
update recipe
set author = nullif($1, '00000000-0000-0000-0000-000000000000'::uuid)
where id = $2
```

Pass `option.unwrap(author, uuid.nil)`. Keep the `::uuid` cast: without it Postgres types `$1` as text and rejects the query.

## Types

| Postgres | Gleam |
|---|---|
| `text`, `varchar`, `char`, `citext`, `name` | `String` |
| `int2`, `int4`, `int8` | `Int` |
| `float4`, `float8`, `numeric` | `Float` |
| `bool` / `bytea` | `Bool` / `BitArray` |
| `json`, `jsonb` | parameter `json.Json`, result `String` (parse it with `json.parse`) |
| `uuid` | `uuid.Uuid` from `youid/uuid` |
| `date` / `time` | `calendar.Date` / `calendar.TimeOfDay` |
| `timestamp` | `timestamp.Timestamp` |
| `t[]` | `List(t)` |
| enum | generated custom type with PascalCase variants |

Anything else is an "Unsupported type" error. Cast it in the SQL. A cast or `at time zone` is a computed column, so if the source column is nullable, alias it `as "name?"`:

- **`timestamptz` is unsupported.** Read with `created_at at time zone 'UTC' as created_at`; write with `$1::timestamp at time zone 'UTC'`.
- **Exact `numeric`** (money): `Float` loses precision. Read `price::text as price`; write `$1::text::numeric`.
- Others (`interval`, `inet`, ...): `col::text as col`, and `$1::text::inet` for parameters.

## Common patterns

- **List of values:** `where id = any($1)` takes a `List`. `in ($1)` takes a single value.
- **Transaction:** pass the callback's connection to each query, not the outer one:

```gleam
pog.transaction(db, fn(tx) {
  use _ <- result.try(sql.debit(tx, from, amount))
  sql.credit(tx, to, amount)
})
```

- **Dynamic SQL** (runtime column names, sort direction): squirrel cannot express it. Write separate queries or use `pog.query` directly.
- **CI:** `gleam run -m squirrel check` exits 1 if `sql.gleam` is stale. It needs a Postgres service with migrations applied and `DATABASE_URL` set.

## Errors

| Message | Fix |
|---|---|
| Outdated file | Run `gleam run -m squirrel` and commit |
| Cannot overwrite file | A handwritten `sql.gleam` is in the way; rename it |
| Duplicate names | Alias the clashing columns |
| cannot insert multiple commands into a prepared statement | Split into one query per file |
| `UnexpectedResultType` at runtime | The path, e.g. `["2"]`, is the 0-based column index. Found `"Nil"` means a null in a non-null field, see Nullability; otherwise the schema changed, so regenerate |
