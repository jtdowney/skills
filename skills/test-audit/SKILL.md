---
name: test-audit
description: Comprehensive test suite audit and rewrite workflow. Use when reviewing project tests, rewriting tests from scratch, improving test coverage, or consolidating redundant tests. Supports full project audits, module-by-module reviews, and post-implementation validation.
---

# Test Audit & Rewrite

Interactive workflow for auditing and rewriting project test suites.

## Principles

1. Test all code, but only *our* code—not the library or language
2. Use property-based tests where they test *our* logic (encode/decode roundtrips, structural invariants of our types)—never to verify stdlib output formats
3. Use snapshot tests for multi-line string outputs
4. Write only necessary tests—no redundancy
5. Each test should be small and focused

## Workflow

### Phase 1: Discovery

1. Identify test framework and existing patterns (snapshot lib, PBT lib, assert style)
2. Map source modules to their test files
3. Note coverage gaps and redundant tests

Present findings and discuss the audit scope before proceeding.

### Phase 2: Planning

For each module, propose:
- Tests to keep (with reason)
- Tests to consolidate or remove
- New tests needed
- PBT opportunities (encode/decode pairs, validators, parsers)
- Snapshot opportunities (structured output, error messages)

Discuss the plan interactively—adjust based on feedback.

### Phase 3: Execution

Work module-by-module:
1. Confirm the plan for current module
2. Rewrite tests
3. Run tests to verify
4. Move to next module

## Test Selection Heuristics

**Keep** tests that:
- Cover distinct behavior or edge case
- Document important invariants
- Catch real bugs that occurred

**Consolidate** tests that:
- Test the same code path with trivial variations
- Can be replaced by a single parameterized/table-driven test
- Can be replaced by a property-based test

**Remove** tests that:
- Test library/framework behavior
- Duplicate other tests
- Test implementation details that may change
- Verify a simple variant-to-string (or string-to-variant) translation lookup — a `case`/`match` statement enumerating enum variants is its own spec; one test per arm adds noise without catching realistic bugs. Removing the variant from the enum is what would break callers, and the type checker catches that.

**PBT anti-patterns** — do NOT recommend property-based tests that:
- Verify the output format of stdlib functions (e.g., "base64url output is valid base64url", "json output is valid JSON")
- Re-test library guarantees (e.g., "list.length after list.append equals sum of lengths")
- Only assert that our code doesn't crash on random input without checking a meaningful property of *our* logic
- A good PBT tests a property of *our* code: roundtrips through our encode/decode, structural invariants of our types, algebraic relationships between our functions

## Language-Specific Patterns

See references for language-specific testing conventions:
- [references/gleam.md](references/gleam.md) - qcheck, birdie, assert style
- [references/rust.md](references/rust.md) - proptest, insta, mod test
