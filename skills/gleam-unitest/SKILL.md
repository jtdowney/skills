---
name: gleam-unitest
description: Use when writing, running, filtering, or configuring Gleam tests in a project that depends on unitest, or when migrating from gleeunit to unitest. Also use when Gleam tests tagged slow or integration are not skipped, a test returning Error passes, or a run stops with "No tests matched" or "Test functions must take 0 arguments".
---

# unitest

Gleam test runner for Erlang and JavaScript. Covers 2.x. In 1.x, `Options` was a public record; in 2.x it is opaque, so configure it with the builder functions below.

## Setup

```sh
gleam remove gleeunit   # when migrating
gleam add unitest gleam_time --dev   # gleam_time only for unitest.timeout
gleam clean
```

`gleam test` calls `main` in `test/<package>_test.gleam`:

```gleam
import gleam/time/duration
import unitest

pub fn main() -> Nil {
  unitest.defaults()
  |> unitest.ignored_tags(["slow"])
  |> unitest.check_results(True)
  |> unitest.auto_workers
  |> unitest.timeout(duration.seconds(10))
  |> unitest.run
}
```

Every builder is optional, and `unitest.main()` runs with the defaults: random order, 1 worker, 60 second timeout per test, no ignored tags, `Error` returns pass. The other builders are `workers(Int)` and `seed(Int)`. `auto_workers` uses one worker per CPU core. CLI flags override the builders.

Replace `gleeunit/should` calls with `assert` and `let assert`. unitest has no assertion functions.

## Writing tests

A test is a `pub fn` with no parameters whose name ends in `_test`, in any `.gleam` file under `test/`.

```gleam
import envoy
import gleam/result
import shop/cart
import unitest

pub fn saved_cart_reloads_test() {
  use <- unitest.tags(["slow", "integration"])
  use <- unitest.guard(envoy.get("DATABASE_URL") |> result.is_ok)
  let assert Ok(saved) = cart.load("wibble")
  assert cart.total(saved) == 42
}
```

- `unitest.tag("slow")` adds one tag; `unitest.tags([...])` adds several.
- `unitest.guard(condition)` skips the test when the condition is `False`, even when the test is selected by name or tag.
- `envoy` is a separate package: `gleam add envoy --dev`.
- On JavaScript, a returned promise is awaited.

## Running tests

Arguments go after `--`.

| Goal                      | Command                                                            |
| ------------------------- | ------------------------------------------------------------------ |
| One file                  | `gleam test -- test/shop/cart_test.gleam`                          |
| Test containing a line    | `gleam test -- test/shop/cart_test.gleam:42`                       |
| By name (repeat for more) | `gleam test -- --test shop/cart_test.total_test`                   |
| By tag (one only)         | `gleam test -- --tag slow`                                         |
| Repeat an order           | `gleam test -- --seed 99`                                          |
| Print each test           | `gleam test -- --trace`                                            |
| Slowest tests             | `gleam test -- --slowest 5`                                        |
| Workers                   | `gleam test -- --workers 4` or `--workers auto`                    |
| Timeout in ms, 0 disables | `gleam test -- --timeout 30000`                                    |
| Reports                   | `gleam test -- --junit-report junit.xml --json-report report.json` |

- `--test` takes the module path with slashes, then a dot, then the function name. It cannot be combined with a file argument. `--tag` can be combined with either.
- `--tag`, `--test`, and `file:line` run matching tests even if their tag is ignored. A plain file argument still skips ignored tags.
- No flag runs everything when tags are ignored. Run `gleam test`, then `gleam test -- --tag <tag>` for each ignored tag.
- The summary prints the seed. Pass it to `--seed` to repeat an order-dependent failure, and add `--workers 1` so tests don't overlap.
- A filter that matches nothing exits 1.

## Common mistakes

| Mistake                                         | Result                                 | Fix                                                   |
| ----------------------------------------------- | -------------------------------------- | ----------------------------------------------------- |
| `import unitest.{tag}` or `import unitest as u` | Tag silently ignored; test always runs | Call `unitest.tag` or `unitest.tags` by its full name |
| Tag from a constant or variable                 | Tag ignored, with a warning            | Use a string literal                                  |
| Tag inside a helper function or nested block    | Tag silently ignored                   | Put it at the top level of the test body              |
| Returning `Error` without `check_results(True)` | Test passes                            | Enable it, or use `let assert Ok(_)`                  |
| Public helper with parameters named `*_test`    | The whole run stops                    | Rename it, e.g. `assert_cart_total`                   |
| Private `fn wibble_test()`                      | Never runs                             | Make it `pub`                                         |

unitest reads tags from the source text, which is why the exact `unitest.tag("literal")` form matters. After tagging a test, confirm it with `gleam test -- --tag <tag> --trace`.
