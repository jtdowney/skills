---
name: type-safety-audit
description: Audit a codebase for refactoring opportunities where the type system could eliminate runtime panics, impossible states, or dead code paths. Use when asked to "audit types", "find panics", "eliminate impossible states", "refactor for type safety", "find code smells", "improve types", or any request to find refactoring opportunities related to sum types, enums, or algebraic data types. Applicable to any language with algebraic data types (Gleam, Rust, Haskell, OCaml, F#, Elm, Swift enums, Kotlin sealed classes, TypeScript discriminated unions, etc.).
---

# Type Safety Audit

Audit a codebase for places where restructuring types can eliminate runtime panics, unreachable branches, and defensive unwrapping — replacing them with compile-time guarantees.

## Audit Process

1. Search for panic/unreachable indicators (`panic`, `unreachable!`, `todo!`, `impossibleError`, `throw new Error("unreachable")`, etc.)
2. Search for defensive unwrapping (`let assert`, `unwrap()`, `.!`, `as!`, force-unwrap patterns)
3. Search for catch-all pattern matches (`_ ->`, `_ =>`) and evaluate whether narrowing the input type would make them unnecessary
4. For each finding, classify it using the patterns below, then produce a refactoring sketch

## Patterns to Detect

### Pattern 1: Flat enums with panic branches

A sum type has variants that are invalid in certain contexts, forcing helper functions to panic on those variants.

**Signal:** A function takes a broad enum but panics or errors on one or more variants that "should never happen."

**Fix direction:** Split the enum so the function's parameter type excludes the invalid variants. Often this means wrapping an existing type as a field rather than duplicating its variants.

```
// Before — panic required
type Mode { A  B  C }
fn b_or_c_size(mode: Mode) -> Int {
  case mode {
    B -> 16
    C -> 32
    A -> panic as "unexpected"  // <-- type-system gap
  }
}

// After — no panic possible
type Mode { A  BOrC(SubMode) }
type SubMode { B  C }
fn b_or_c_size(sub: SubMode) -> Int {
  case sub { B -> 16  C -> 32 }
}
```

### Pattern 2: Primitive round-trips

Type information is discarded into a primitive (`Int`, `String`) and later recovered via pattern matching with a panic/error fallback for "impossible" values.

**Signal:** An enum is converted to an int/string, passed through a function, then converted back with a catch-all panic.

**Fix direction:** Pass the original typed value through the call chain instead of the primitive.

### Pattern 3: Option fields guaranteed by construction

A struct has `Option` fields that are always `Some` for certain variants or code paths, leading to `let assert Some(x)` or equivalent forced unwraps.

**Signal:** A force-unwrap on an `Option` field that "can't be None here" based on how the value was constructed.

**Fix direction:** Use per-variant records or phantom types so required fields are non-optional in the contexts where they're guaranteed.

### Pattern 4: Catch-all matches hiding variant gaps

A pattern match uses `_` not for meaningful default behavior, but because the input type is broader than necessary for the context.

**Signal:** A `_ ->` branch that delegates, re-raises, or does nothing meaningful — it exists only to satisfy exhaustiveness.

**Fix direction:** Narrow the input type so the match is exhaustive without a wildcard.

## Report Format

For each finding, report:

```
### [file:line] Pattern N: <short title>

**Current code:**
<relevant snippet showing the panic/assert/catch-all>

**Problem:** <why the type system allows an impossible state here>

**Refactoring sketch:**
<before/after type definitions and the key function signature change>
```

After all findings, include a summary table:

```
| # | File:Line | Pattern | Severity | Description |
|---|-----------|---------|----------|-------------|
```

Severity levels:
- **High** — runtime panic reachable from public API
- **Medium** — `let assert` / force-unwrap that could fail under future changes
- **Low** — catch-all that works but obscures intent

## Guidelines

- Do not propose changes — produce only the audit report with refactoring sketches
- Focus on findings where the fix is a type restructuring, not just adding error handling
- Ignore `let assert` in tests — those are intentional
- Ignore panics that guard genuinely impossible states proven by the type system (e.g., phantom-type-guaranteed matches)
- When a panic guards an int-to-enum conversion at a system boundary, note it but rate it Low — boundary validation is reasonable
- Search broadly: check all `src/` files, not just the ones that seem related
