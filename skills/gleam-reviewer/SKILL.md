---
name: gleam-reviewer
description: Review Gleam code for idiomatic patterns and best practices. Triggers when user says "review this code", "review this", or asks for code review on Gleam files. Also use proactively after writing or modifying Gleam code to catch issues before the user asks.
---

# Gleam Code Review

Review Gleam code against these guidelines and suggest improvements. Based on official Gleam conventions, patterns, and anti-patterns.

## Imports

- Always use qualified access for functions, constants, and constructors: `string.uppercase(name)`, `option.Some(x)`, not `import gleam/string.{uppercase}` or `import gleam/option.{Some, None}`
- Do not destructure imports to pull in multiple types — use plain `import module` and qualify references as `module.Type`
- **Exception:** When the type name matches the module name (PascalCase), import just that type: `import gleam/http/request.{type Request}` — this avoids redundant `request.Request`
- Flag `import module.{some_function}` or `import module.{some_constant}` — use `module.some_function` instead
- Flag `import module.{SomeConstructor}` — use `module.SomeConstructor` instead

## Naming: Redundant Module Prefix in Types

- Flag type names that stutter when qualified — if the type name includes the module name as a prefix, suggest renaming to drop it
- `cli.CliOptions` → rename to `cli.Options`; `server.ServerConfig` → rename to `server.Config`
- Does not apply to types matching the module-name exception (e.g., `TestFailure` in `test_failure` module)
- Does not apply to types from third-party packages

## Type Annotations

- Every module function must have type annotations on all arguments and the return type
- Flag functions missing annotations — even if the compiler infers them, annotations serve as documentation

## Function Design

- Prefer small, composable functions over large blocks of code
- Functions should do one thing well
- Extract complex logic into named helper functions
- Functions with two or more arguments should generally use labels from the second argument onward — flag unlabeled multi-argument functions for review (not a hard rule, but worth double-checking)
- Exception: two-argument functions in a builder pattern don't need labels — the first arg is the builder being piped and the second is the value being set, which reads naturally without a label

```gleam
// Flagged: no labels on multi-arg function
pub fn insert(dict: Dict(k, v), key: k, value: v) -> Dict(k, v)

// Better: labels clarify call sites
pub fn insert(into dict: Dict(k, v), key key: k, value value: v) -> Dict(k, v)

// OK: two-arg builder pattern — no label needed
pub fn with_contacts(builder: RequestBuilder, contacts: List(String)) -> RequestBuilder
// request() |> with_contacts(["mailto:admin@example.com"])
```

## Naming

- Use full, descriptive names — flag abbreviations like `cnt`, `proc`, `ss`, `cap` as an anti-pattern
- Treat acronyms as single words with standard casing: `Json`, `Url`, `Html` — not `JSON`, `URL`, `HTML` in type names; `json`, `url`, `html` in variable/function names — not `j_s_o_n`, `u_r_l`
- Conversion functions should follow `x_to_y` naming: `json_to_string`, `date_to_rfc3339`
- If the module name matches the input type, omit the type prefix: in `identifier.gleam`, use `to_string` not `identifier_to_string`
- Include encoding/format names for ambiguous conversions: `date_to_rfc3339` not `date_to_string`
- Fallible functions should use domain-appropriate names: `parse_json`, `enqueue` — use `try_` prefix only for result-handling variants of existing functions (e.g. `try_map`)
- Tail-recursive helpers extracted from a public/parent function should use the `_loop` suffix: `stream_loop`, `parse_pairs_loop`. Fall back to the `do_` prefix only when `<parent>_loop` would conflict with another name in scope — most commonly FFI shims where the public Gleam function is a thin wrapper around an `@external` binding (the wrapper is `get`, the `@external` binding is `do_get`)

## Module Organization

- Use singular module names: `app/user` not `app/users`, `app/payment/invoice` not `app/payments/invoice`
- Organize modules by business domain, not by design pattern or abstract grouping
- Flag pattern-based grouping: `controllers/`, `services/`, `models/`, `types/`, `constants/`, `utilities/`
- Flag category theory grouping: `functors/`, `monads/`, `monoids/`
- Prefer a unified module API over fragmented modules — don't prematurely split into `client`, `config`, `decode`, `error`, `parser`, `types`
- Place all modules under a package-named directory to avoid global namespace pollution
- Never place modules in top-level directories belonging to other packages (namespace trespassing)
- Use `src` for production code (cannot import dev_dependencies), `test` for tests, `dev` for development tools

## Control Flow

- Avoid deep nesting; use `result.try` and `bool.guard` for early returns
- If `result.try` is the second-to-last statement in a function (followed only by the return value), collapse into a single `case` expression instead. Second-to-last `bool.guard` is acceptable when it acts as a precondition/guard clause.
- Never pass a `case` expression or a block `{ }` as the argument to `result.try` — extract a named helper function instead
- Never pipe (`|>`) from a `case` expression or a block — extract a named helper function instead
- Prefer composable pipelines (`|>`) over excessive `use` syntax
- Use `use` for callbacks, but don't overuse it—pipelines are often clearer

```gleam
// Prefer pipeline
items
|> list.filter(is_valid)
|> list.map(transform)

// Over nested use
use item <- list.filter_map(items)
// ...
```

## Pattern Matching

- Always match all variants explicitly — flag catch-all `_` patterns in `case` expressions on custom types
- Catch-all patterns disable exhaustiveness checking, making code brittle when variants are added
- Flag check-then-assert patterns — use pattern matching or result combinators instead

```gleam
// Bad: catch-all disables exhaustiveness checking
case role {
  Student -> handle_student()
  _ -> handle_teacher()
}

// Good: explicit matching
case role {
  Student -> handle_student()
  Teacher -> handle_teacher()
}

// Bad: check-then-assert
case result.is_ok(data) {
  True -> {
    let assert Ok(value) = data
    process(value)
  }
  False -> data
}

// Good: direct pattern match
case data {
  Ok(value) -> process(value)
  Error(e) -> Error(e)
}
```

## String Processing

- Prefer `<>` string pattern matching over `string.pop_grapheme` when dispatching on the first character(s) — pattern matching is more efficient and readable
- For scanning strings to find one of several delimiters, use the `splitter` package (`splitter.new(delimiters)` + `splitter.split`) instead of recursive `pop_grapheme` character-by-character loops
- When checking for a prefix after optional whitespace, use `string.trim_start` + pattern match instead of `string.split_once` + `bool.guard` on the prefix being empty

```gleam
// Bad: pop_grapheme just to check first char
case string.pop_grapheme(header) {
  Ok(#(",", rest)) -> handle_comma(rest)
  Ok(#("=", rest)) -> handle_equals(rest)
  _ -> default(header)
}

// Good: direct string pattern matching
case header {
  "," <> rest -> handle_comma(rest)
  "=" <> rest -> handle_equals(rest)
  _ -> default(header)
}

// Bad: split_once + guard to check prefix
use #(before, after) <- result.try(string.split_once(value, "<"))
use <- bool.guard(when: string.trim(before) != "", return: Error(Nil))

// Good: trim + pattern match
case string.trim_start(value) {
  "<" <> after -> process(after)
  _ -> Error(Nil)
}

// Bad: recursive pop_grapheme loop scanning for delimiters
fn scan(remaining, acc) {
  case string.pop_grapheme(remaining) {
    Ok(#(",", rest)) -> handle_comma(rest, acc)
    Ok(#("\"", rest)) -> handle_quote(rest, acc)
    Ok(#(char, rest)) -> scan(rest, acc <> char)
    Error(_) -> acc
  }
}

// Good: use splitter package for delimiter scanning
let sep = splitter.new([",", "\"", "\\"])
case splitter.split(sep, remaining) {
  #(before, ",", rest) -> handle_comma(before, rest, acc)
  #(before, "\"", rest) -> handle_quote(before, rest, acc)
  #(rest, "", "") -> acc <> rest
}
```

## List Operations

- Gleam spread syntax `[item, ..rest]` prepends a single element before a list — `[..a, ..b]` does NOT exist in Gleam
- `list.append(a, b)` is correct and idiomatic for concatenating two arbitrary lists
- Flag `list.append([single_item], xs)` as an antipattern — use `[single_item, ..xs]` spread instead
- Flag `list.flatten([a, b])` as a workaround for concatenation — use `list.append(a, b)` instead

## Error Handling

- Never return `Option(t)` from a function; use `Result(t, Nil)` instead
- `let assert` is acceptable in tests and `main`; in library code it's acceptable if provably safe, but prefer explicit error handling when a reasonable alternative exists
- Libraries must never panic using `panic` or `let assert` — this removes error-handling control from callers
- Handle errors explicitly with `result.try`, `result.map`, or pattern matching
- Design descriptive error types with domain-specific variants that include context:

```gleam
// Good: descriptive, domain-specific errors with context
pub type NoteBookError {
  NoteAlreadyExists(path: String)
  NoteCouldNotBeCreated(path: String, reason: simplifile.FileError)
  NoteCouldNotBeRead(path: String, reason: simplifile.FileError)
}

// Bad: missing context
pub type NotesError {
  NoteAlreadyExists
  NoteCouldNotBeCreated
}

// Bad: organized around dependencies instead of domain
pub type NotesError {
  FileError(path: String, reason: simplifile.FileError)
  TomlError(path: String, reason: tom.ParseError)
}
```

## Type Design

- Make invalid states impossible — use the type system to encode business rules
- Replace booleans with custom types when the bool represents a domain concept
- For public API types whose constructors should be hidden from external callers but pattern-matchable inside the package, prefer the alias-plus-internal pattern over `pub opaque type`. `pub opaque` blocks pattern-matching from every other module — including same-package tests and adapters — which forces a separate `view`-style projection helper. The alias pattern keeps both construction and pattern-matching available within the package while still hiding the variants externally:

```gleam
// Public alias — exposes the type name only.
pub type ResponseData =
  InternalResponseData

// @internal hides the constructors from cross-package callers.
@internal
pub type InternalResponseData {
  Bytes(content: BytesTree)
  File(path: String, offset: Int, length: Int)
  Stream(producer: fn(StreamSender) -> Nil)
}

// Document these as the construction path for external users.
pub fn bytes(content: BytesTree) -> ResponseData {
  Bytes(content:)
}
```

External users construct via `module.bytes(...)`; same-package code can still write `let assert module.Bytes(tree) = resp.body`. Use this when (a) external callers should be funneled through validating helper functions, but (b) tests or internal adapters in the same package legitimately need to introspect the variants. If neither condition holds, prefer plain `pub type` (no alias) or true `pub opaque type`.

```gleam
// Bad: invalid states possible
pub type Visitor {
  Visitor(id: Option(Int), email: Option(String))
}

// Good: invalid states impossible
pub type Visitor {
  LoggedInUser(id: Int, email: String)
  Guest
}

// Bad: bool is opaque
pub type SchoolPerson {
  SchoolPerson(name: String, is_student: Bool)
}

// Good: custom type is self-documenting
pub type SchoolPerson {
  SchoolPerson(name: String, role: Role)
}
pub type Role {
  Student
  Teacher
}
```

## FFI

- Never use `gleam/dynamic`'s `Dynamic` type for FFI values — create specific external types instead
- `Dynamic` accepts any value and causes runtime errors; specific types enforce correct usage at compile time
- FFI files go at `src/<module>_ffi.mjs` (JS) or `src/<module>_ffi.erl` (Erlang)
- In JS FFI, use factory functions (`Result$Ok`, `BitArray$BitArray`, `Option$Some`) not class constructors (`new Ok`, `new BitArray`)
- Keep FFI minimal — only do what requires the target language; move JSON, base64, and data transformation to Gleam
- Avoid circular imports — FFI files should not import from their own module's compiled output
- Non-public modules go under `<package>/internal/` to signal they're not public API

```gleam
// Good: specific type
pub type Buffer

@external(erlang, "erlang", "byte_size")
pub fn byte_size(data: Buffer) -> Int

// Bad: Dynamic accepts anything
import gleam/dynamic.{type Dynamic}

@external(erlang, "erlang", "byte_size")
pub fn byte_size(data: Dynamic) -> Int
```

```javascript
// Good: factory functions in JS FFI
import { Result$Ok, Result$Error, BitArray$BitArray } from "./gleam.mjs";
return Result$Ok(BitArray$BitArray(buffer));

// Bad: class constructors
import { Ok, Error, BitArray } from "./gleam.mjs";
return new Ok(new BitArray(new Uint8Array(buffer)));
```

## Ecosystem Conventions

- Use the core libraries (`gleam_stdlib`, `gleam_time`, `gleam_http`, `gleam_erlang`, `gleam_otp`, `gleam_javascript`) — do not replicate their functionality
- Keep development tool configuration in `gleam.toml` under `[tools.$TOOL_NAME]`, not in separate config files
- Avoid complex category theory abstractions (monoids, functors, catamorphisms) — solve specific problems with concrete solutions

## Test Style

- Use newer assert style: `assert given == expected` over `foo |> should.equal("bar")`
- Reserve `let assert` for destructuring only (`let assert Ok(x) = ...`); use `assert x == y` for value comparisons
- Build test JSON with `json.object` + `json.to_string`, not literal strings
- Use `json.preprocessed_array` when array elements are already `Json` values; use `json.array` only when mapping from non-Json values
- Prefer `use input <- qcheck.given(generator)` (default config) over `qcheck.run` for property-based tests — use `qcheck.run` only when custom config is needed

## Comments

- Avoid extraneous comments that duplicate what the code does—they get outdated quickly
- If code needs a comment to explain what it does, rewrite the code to be clearer instead
- Comments are helpful only when something is especially tricky or noteworthy for a special reason
- Good: `// PKCS#7 padding requires block alignment` (explains *why*, not *what*)
- Bad: `// Loop through the list and filter valid items` (just describes the code)

## Stdlib Awareness

Flag code that reimplements functionality already in `gleam_stdlib`. Common patterns to catch:

### Key-value list lookups
- Flag `list.find(xs, fn(h) { h.0 == key })` — use `list.key_find(xs, key)` which returns `Result(v, Nil)` directly
- Flag `list.any(xs, fn(h) { h.0 == key })` — use `result.is_ok(list.key_find(xs, key))` or compare `list.key_find(xs, key) == Error(Nil)`

### Indexed operations
- Flag `list.fold` with a manual counter/index accumulator — use `list.index_map` or `list.index_fold`
- Flag `list.fold` that builds a list with sequential IDs — `list.filter_map` + `list.index_map` is clearer

### Option/Result conversions
- Flag `list.filter_map(xs, fn(x) { option.to_result(x, Nil) })` — use `option.values(xs)`
- Flag `case opt { Some(v) -> f(v); None -> None }` — use `option.map(opt, f)`
- Flag `case opt { Some(v) -> Some(v); None -> default }` — use `option.or(opt, default)`

### List operations
- Flag `list.map(xs, f) |> list.flatten` — use `list.flat_map(xs, f)`
- Flag `list.filter(xs, pred) |> list.map(xs, f)` — use `list.filter_map`
- Flag `list.fold` that just finds one element — use `list.find` or `list.find_map`
- Flag `list.fold` that just checks a predicate — use `list.any` or `list.all`
- Flag `list.fold` that just counts — use `list.count`
- Flag `list.fold` that partitions — use `list.partition`
- Flag `list.fold` that accumulates with try — use `list.try_fold`
- Flag `list.map` with try — use `list.try_map`

### Pointless type conversions
- Flag converting a value's type only to pass it to a function that already accepts the original type (e.g., `request.map(req, bit_array.from_string)` when `dispatch_stream_request` accepts `Request(String)`)

## Deduplication

- When reviewing code, check whether existing internal helpers already encapsulate repeated logic — call sites should use the helper rather than manually repeating its steps
- Flag near-identical branches in `case` expressions that differ only in one call — extract the common tail into a shared helper

## Cleanup Audit

Beyond individual style issues, periodically scan modules for dead weight — abstractions that don't earn their keep. These are slam-dunk wins: removing them strictly improves the code with no tradeoffs.

### What to flag

- **Phantom types plumbing opaque values** — a type declared with no constructors (`type Foo`) that exists only to pipe an external reference between two FFI calls. If one FFI returns the phantom and the only other use is a second FFI that takes it and extracts fields, collapse both into a single function that returns the typed record directly.
- **Unused public exports** — `pub fn`, `pub type`, or `pub const` with no callers outside the module (check package code and examples). Demote to private or delete.
- **Unused FFI exports** — JS or Erlang FFI functions with no matching `@external` binding on the Gleam side.
- **Redundant pass-through shims** — a private function that just forwards to another with trivial renaming and no added value. Inline the caller.
- **Dead code paths** — match arms, branches, or fields that can't be reached.
- **Type aliases with zero abstraction value** — `pub type Foo = Bar` where the alias provides no encapsulation and callers could use `Bar` directly.

### What NOT to flag

- **Intentional isolation boundaries** — if CLAUDE.md or package docs declare that two packages or modules are independent by design (e.g., no compile-time coupling, separate publishing targets), apparent duplication across them is intentional. Don't suggest sharing.
- **Named helpers with real logic** — a single-caller private helper earns its keep if its name documents non-obvious intent, even at ~10 lines. Inlining should strictly improve readability, not trade clarity for compactness.
- **Anything requiring public-API migration** — renames, reorganized exports.
- **Style preferences or debatable architectural changes** — covered elsewhere in this document.

### Example: phantom type collapse

```gleam
// Before: RawCredential phantom type piping between two FFI calls
type RawCredential

@external(javascript, "./mod_ffi.mjs", "getCredential")
fn do_get(opts: Options) -> Promise(Result(RawCredential, Error))

@external(javascript, "./mod_ffi.mjs", "extractFields")
fn extract_fields(c: RawCredential) -> Credential

pub fn start(opts: Options) -> Promise(Result(String, Error)) {
  do_get(opts)
  |> promise.map(result.map(_, fn(c) { encode(extract_fields(c)) }))
}

// After: FFI extracts fields internally and returns the typed record
@external(javascript, "./mod_ffi.mjs", "getCredential")
fn do_get(opts: Options) -> Promise(Result(Credential, Error))

pub fn start(opts: Options) -> Promise(Result(String, Error)) {
  do_get(opts) |> promise.map(result.map(_, encode))
}
```

### Heuristic

The test: "If I remove this, does anything about the code get worse?" If the answer is truly *no* (not "maybe someone wants it someday"), it's a slam dunk. If there's any tradeoff, leave it alone — it belongs in a different review conversation, not this skill's output.

## Review Output

For each issue found:
1. Quote the problematic code
2. Explain the issue briefly
3. Show the suggested fix
