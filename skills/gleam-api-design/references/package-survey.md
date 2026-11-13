# Gleam API design: package evidence

## Scope and weighting

Read on **2026-09-18**. The [Internet Points page](https://packages.gleam.run/internet-points/) labels its first table **Packages total downloads**. This survey uses the first 25 entries in that order, not stars, recent downloads, or the separate owner ranking. Popularity identifies the sample; it does not prove design quality.

Each package's HexDocs landing page, module list, and representative API pages were inspected. This is a public-surface survey, not a complete source audit. Versions below are the documentation versions inspected; links are pinned to them. Repository links and owner usernames were checked through the [Hex package API](https://hex.pm/api/packages/gleam_stdlib) (`/api/packages/{name}`). “Official” below means the linked repository is under `gleam-lang`; “lpil” means lpil is a listed Hex owner, not necessarily the sole author. Wisp and Snag are weighted on ownership, not on a `gleam-lang` repository claim.

**Weighting:** use explicit current Gleam conventions first, repeated official-package patterns next, then lpil-owned packages, then other packages as corroboration or counterexamples. The sample contains 11 official packages, 9 additional lpil-owned packages, and 5 others. Interpret these as qualitative priorities, not numerical scores.

## The 25 packages

| Rank | Package / version | Weight | Representative HexDocs evidence and design lesson |
|---:|---|---|---|
| 1 | gleam_stdlib 1.0.5 | Official; lpil | [list](https://hexdocs.pm/gleam_stdlib/1.0.5/gleam/list.html), [dict](https://hexdocs.pm/gleam_stdlib/1.0.5/gleam/dict.html): broad cohesive collections, data-first combinators, meaningful labels, `Result(_, Nil)` lookups. |
| 2 | gleeunit 1.11.0 | lpil | [gleeunit](https://hexdocs.pm/gleeunit/1.11.0/gleeunit.html): one `main` function is a sufficient runner entrypoint; implementation complexity need not surface as configuration. |
| 3 | gleam_erlang 1.3.0 | Official; lpil | [process](https://hexdocs.pm/gleam_erlang/1.3.0/gleam/erlang/process.html): subjects, selectors, monitors, and their operations live together; typed messages give useful generic parameters. |
| 4 | gleam_otp 1.3.0 | Official; lpil | [actor](https://hexdocs.pm/gleam_otp/1.3.0/gleam/otp/actor.html): construction, callbacks, start results, and continuation values share one module; supervisors form separate concepts. |
| 5 | gleam_json 3.1.0 | Official; lpil | [json](https://hexdocs.pm/gleam_json/3.1.0/gleam/json.html): parsing and encoding share a module; `parse` takes the standard `Decoder(t)` and returns `Result(t, DecodeError)`. |
| 6 | simplifile 2.7.0 | Other | [simplifile](https://hexdocs.pm/simplifile/2.7.0/simplifile.html): a broad filesystem API keeps operations and errors together; labels distinguish paths and contents. |
| 7 | filepath 1.1.2 | lpil | [filepath](https://hexdocs.pm/filepath/1.1.2/filepath.html): direct string operations in one module; no path object, manager, or builder is required. |
| 8 | gleam_http 4.4.0 | Official; lpil | [request](https://hexdocs.pm/gleam_http/4.4.0/gleam/http/request.html), [response](https://hexdocs.pm/gleam_http/4.4.0/gleam/http/response.html): separate useful values, public records parameterized by body, immutable setters, shared transport vocabulary. |
| 9 | gleam_crypto 1.6.0 | Official; lpil | [crypto](https://hexdocs.pm/gleam_crypto/1.6.0/gleam/crypto.html): concrete algorithm variants and direct operations; incremental hashing adds a handle only where state is needed. |
| 10 | exception 2.1.1 | lpil | [exception](https://hexdocs.pm/exception/2.1.1/exception.html): three focused operations for exception handling; cleanup/body callbacks enable `use`. This specialized purpose is not a model for ordinary fallible APIs. |
| 11 | glisten 9.0.1 | Other | [glisten](https://hexdocs.pm/glisten/9.0.1/glisten.html): central builder and typed event loop; socket and transport modules express operational distinctions. |
| 12 | gleam_regexp 1.1.1 | Official; lpil | [regexp](https://hexdocs.pm/gleam_regexp/1.1.1/gleam/regexp.html): pattern compilation, options, matches, errors, and operations stay together. `from_string` provides defaults; `compile` accepts options. |
| 13 | envoy 1.2.0 | lpil | [envoy](https://hexdocs.pm/envoy/1.2.0/envoy.html): `all`, `get`, `set`, `unset`; missing variables use `Result(String, Nil)` without an invented error hierarchy. |
| 14 | gleam_javascript 1.0.1 | Official; lpil | [promise](https://hexdocs.pm/gleam_javascript/1.0.1/gleam/javascript/promise.html): `map`, `await`, and result-aware variants; typed failures belong inside `Promise(Result(a, e))`. |
| 15 | mist 6.0.3 | Other | [mist](https://hexdocs.pm/mist/6.0.3/mist.html): one substantial server module covers builders, bodies, streaming, and websockets; several related types need not imply several public modules. |
| 16 | gleam_time 1.10.0 | Official; lpil | [calendar](https://hexdocs.pm/gleam_time/1.10.0/gleam/time/calendar.html), [duration](https://hexdocs.pm/gleam_time/1.10.0/gleam/time/duration.html), [timestamp](https://hexdocs.pm/gleam_time/1.10.0/gleam/time/timestamp.html): meaningful semantic boundaries; explicit units/formats and differing visibility choices. |
| 17 | logging 1.5.0 | lpil | [logging](https://hexdocs.pm/logging/1.5.0/logging.html): a level type and three functions; no logger factory or configuration module for the documented use case. |
| 18 | argv 1.1.0 | lpil | [argv](https://hexdocs.pm/argv/1.1.0/argv.html): one `load` operation returns an inspectable record. Small APIs can be complete APIs. |
| 19 | gramps 6.0.1 | Other | [http](https://hexdocs.pm/gramps/6.0.1/gramps/http.html), [websocket](https://hexdocs.pm/gramps/6.0.1/gramps/websocket.html): separate protocols; parse results retain remaining input and distinguish incomplete data. |
| 20 | gleam_yielder 1.1.0 | Official; lpil | [yielder](https://hexdocs.pm/gleam_yielder/1.1.0/gleam/yielder.html): familiar list-like operations for lazy traversal; reuses core continuation and collection types. |
| 21 | wisp 2.2.2 | lpil | [wisp](https://hexdocs.pm/wisp/2.2.2/wisp.html): response creation, middleware, request helpers, and related types share a substantial module. [wisp_mist](https://hexdocs.pm/wisp/2.2.2/wisp/wisp_mist.html) is a distinct adapter. |
| 22 | lustre 5.7.1 | Other | [lustre](https://hexdocs.pm/lustre/5.7.1/lustre.html): `simple` and `application` entrypoints serve different needs through ordinary typed callbacks. Elements, effects, and events justify separate conceptual modules. |
| 23 | marceau 1.3.0 | lpil | [marceau](https://hexdocs.pm/marceau/1.3.0/marceau.html): two conversion functions; function names identify conversion direction without introducing extra objects. |
| 24 | gleam_httpc 5.0.0 | Official; lpil | [httpc](https://hexdocs.pm/gleam_httpc/5.0.0/gleam/httpc.html): straightforward `send` plus `configure`/`dispatch` for customization, using shared HTTP types. |
| 25 | snag 1.2.0 | lpil | [snag](https://hexdocs.pm/snag/1.2.0/snag.html), [usage guidance](https://hexdocs.pm/snag/1.2.0/): contextual diagnostic errors, with explicit advice to use custom errors when recovery decisions matter. |

## Applying the evidence

These are design inferences from the sample, not claims that every package follows one universal template.

### A cohesive module can be substantial

Wisp, JSON, regexp, and Mist show why keeping a public concept together matters more than keeping files short. For a small shipment library, begin with `parcel.gleam` containing `Shipment`, `TrackingCode`, parsing, errors, and request helpers. Make tracking codes opaque there if validation needs it. Move them to `parcel/tracking_code` only when independent consumers and a meaningful operation set justify a separate API; the existence of a custom type alone is insufficient.

Private functions can organize implementation without expanding the public vocabulary. A root forwarding facade over `client`, `config`, `types`, `decode`, and `error` can conceal an unchanged structural problem. Revisit actual ownership before adding aliases and wrappers. A facade or alias is useful when it provides a deliberate stable entrypoint or integrates existing types, as Wisp's HTTP aliases do.

Counterexamples matter: time has distinct calendar, duration, and timestamp semantics; Gramps has HTTP and WebSocket protocols. Keep these distinctions. Do not merge an established package merely to lower its module count.

### Shape functions around real call sites

The list and yielder APIs provide consistent collection-first pipelines; decoder fields and Wisp middleware put continuations last. Labels explain roles without changing the semantic model. HTTP setters demonstrate that labels are not required on every multi-argument function. `httpc.dispatch` takes configuration first, so “always data first” would misstate the sample.

Prefer one obvious operation, then a more configurable form when callers need it. Regexp's default/configured compilation and httpc's send/dispatch split illustrate this. Do not duplicate the whole API into “simple,” “advanced,” “builder,” and “raw” families speculatively.

### Opacity and genericity should remove obligations

Compare public HTTP records and calendar records with opaque durations, timestamps, actors, and decoders. Public construction is appropriate when representation is useful to callers; hiding representation is appropriate when callers should not depend on it or must preserve an invariant. Neither choice follows automatically from “public API.” A type alias documents meaning or exposes an existing type but is not itself a validation boundary.

The generic body in `Request(body)` allows multiple transports to share an API. Generic message types make actor protocols checkable. Those parameters remove conversions and prevent real misuse. Extra generic backends, strategy objects, or state markers need similarly concrete benefits.

### Match failure information to decisions

Envoy's missing-variable result and filepath's missing-extension result need no invented payload. JSON and regexp supply structured diagnostic detail. [Option's own documentation](https://hexdocs.pm/gleam_stdlib/1.0.5/gleam/option.html) distinguishes failure from optional data; its transformation functions naturally still return options.

Snag's prose errors fit report-and-stop applications; its README advises custom errors for libraries and API clients whose users need recovery. Preserve domain variants and useful context at those boundaries. This does not require wrapping every existing error in another type when its semantics already fit.

Exception handling and OTP supervision are specialized contexts. Their presence in popular packages does not justify panics for routine parse, validation, or I/O failure.

### Share vocabulary across effect boundaries

JSON accepts the stdlib [Decoder](https://hexdocs.pm/gleam_stdlib/1.0.5/gleam/dynamic/decode.html). HTTP clients and servers share request/response types. Reuse these contracts before inventing parallel abstractions.

For an SDK that must support multiple transports, an endpoint can expose `get_shipment_request` and `get_shipment_response` in the same domain module. The caller handles sending, retries, and scheduling. A sender callback with a synchronous result does not accommodate JavaScript's promises; making the core pure avoids that restriction. A concrete transport library such as httpc has a different purpose and should expose its effects directly.

## Additional authoritative checks

- [Gleam conventions](https://gleam.run/documentation/conventions-patterns-and-anti-patterns/) explicitly reject premature module fragmentation and grouping by implementation category. They support singular names, domain errors, builders, and transport-independent client functions. The skill adopts those directions while using the package docs for concrete tradeoffs.
- [Module visibility configuration](https://gleam.run/documentation/gleam-toml-reference/): internal modules are excluded from the package's public API and documentation. Respect an existing `internal_modules` setting rather than assuming every nested module is internal.
- [Documentation comments](https://tour.gleam.run/functions/documentation-comments/): use module and item documentation to teach the contract at its public entrypoint.

The survey is not a universal style checklist. In particular, do not copy every historical abbreviation, boolean option, target-specific exception, or ownership convention. Existing published users also matter: an absent local call site cannot establish that a public export is unused.
