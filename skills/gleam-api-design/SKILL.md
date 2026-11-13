---
name: gleam-api-design
description: Design and review idiomatic Gleam APIs when creating or changing public functions, types, library interfaces, or module boundaries. Use for API simplification and reducing fragmentation; not for formatting-only edits or HTTP endpoint design unrelated to a Gleam interface.
---

# Gleam API Design

Optimize for the caller's task: few concepts, few imports, predictable functions. Prefer fewer, larger cohesive modules and a small public surface. A large implementation can support a simple API.

## Design from use

Read the existing public API, representative callers, package version, and supported targets. Sketch the ordinary call site and one failure path before choosing modules or abstractions. For a new small library, begin with the package module; add boundaries only when a concrete use case benefits.

Use the [package survey](references/package-survey.md) when choosing precedents or explaining a tradeoff. It covers the top 25 packages by downloads on 2026-09-18, weighting official Gleam and lpil-owned APIs most heavily. It is evidence, not a dependency list. Verify external type and function names against installed source or versioned docs; label unverified sketches.

## Keep a concept together

- Put related types, errors, construction, parsing, and operations in the same module. A type does not automatically deserve its own module.
- Prefer private helpers inside that module. Line count, one type per file, or an abstract “single responsibility” rule are insufficient reasons to split it.
- Split for an independently useful domain, a distinct protocol/runtime adapter, or genuinely separate lifecycle. Explain the caller benefit. Request/response and calendar/duration/timestamp are good precedents.
- Watch for routine tasks requiring several imports from the same package, import cycles, and exports introduced solely for sibling modules. Reconsider the boundary before adding a facade over the same fragmentation.
- Use singular, domain-based names under the package namespace, with an optional `src/package.gleam` entrypoint. Keep implementation modules internal using the project's `internal_modules` configuration; defaults cover `package/internal` and its descendants.

## Make functions easy to compose

- Judge names as qualified calls: `parcel.parse`, `parcel.get_shipment_request`. Avoid redundant prefixes, synonyms, and public helpers without a caller use case.
- Put the value being transformed first when pipelines are natural; put a continuation callback last when `use` improves the call site. Check both direct and piped calls. These are ergonomic defaults, not universal argument-order rules.
- Add meaningful labels where roles would be ambiguous, especially adjacent arguments of the same type. Simple two-argument setters often read well without labels.
- Use ordinary functions and concrete domain types. Introduce generics for actual variation, such as a body or message type; do not invent a framework for hypothetical implementations.
- For optional configuration, start with required inputs and useful defaults, then return updated values from builder functions in the same module. Do not create a builder subsystem for a few arguments.

## Choose types that serve callers

- Reuse core types such as `Request`, `Response`, `Timestamp`, `Duration`, and `Decoder` when their meaning fits.
- Expose records and variants when callers should construct or inspect them. Use opacity to enforce a specific invariant or hide changeable representation; do not add getters and constructors mechanically.
- Use domain variants for meaningful alternatives and state combinations. Keep ordinary predicates as `Bool`.
- Return `Result(value, error)` for fallible operations, with `Nil` when no useful failure detail exists. Use `Option` for optional stored/input data; this does not forbid operations that transform an existing `Option`.
- Make recoverable errors matchable and retain actionable context. Do not replace them with strings or `Snag` when callers must choose recovery. Keep expected failure under caller control instead of panicking.

## Keep effects and contracts explicit

For a portable API client, consider paired request-building and response-interpreting functions using `gleam_http`. Let the caller send the request; an injected synchronous sender still excludes promise-based clients. Separate transport only when portability or caller control warrants it.

Document defaults, units, failure meaning, target restrictions, and effects that change correct usage. Annotate public signatures and include an ordinary usage example. Follow existing project naming and import conventions.

In reviews, show the proposed module layout, key signatures, a representative call site, and why the change helps. Preserve published compatibility: no local callers does not prove an export is unused. Identify migrations before changing module paths, labels, constructors, or error variants. Prefer the smallest change that removes demonstrated complexity.
