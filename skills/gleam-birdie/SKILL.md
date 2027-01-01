---
name: gleam-birdie
description: Use when a Gleam project uses birdie for snapshot tests, when writing or changing `birdie.snap` calls, when `.new` or `.accepted` files appear under `birdie_snapshots`, when setting up a stale snapshot check in CI, or on "Birdie snapshot test failed", "duplicate snapshot title", "stale snapshot found", or "cannot read user input".
---

# Birdie

`birdie.snap(content, title:)` compares a `String` with the accepted snapshot of that title. A new or changed snapshot fails the test and writes a `.new` file; accepting it makes the test pass. An accepted snapshot is an assertion, so read it before you accept it.

Behaviour below was checked against birdie 2.0.3.

## Writing tests

```sh
gleam add --dev birdie
```

```gleam
import birdie
import gleam/string
import shop

pub fn receipt_lists_each_item_on_its_own_line_test() {
  let assert Ok(receipt) =
    shop.receipt([shop.Item("Coffee", 350, 2), shop.Item("Bagel", 425, 1)])

  receipt
  |> birdie.snap(title: "receipt lists each item on its own line")
}

pub fn receipt_rejects_an_empty_order_test() {
  shop.receipt([])
  |> string.inspect
  |> birdie.snap(title: "receipt rejects an empty order")
}
```

- **Content:** snapshot rendered text as is. For other values, write a small formatter that shows what matters; `string.inspect` is fine for small ones.
- **Size:** one behaviour per snapshot. For a short fixed value, a plain `assert` is simpler.
- **Determinism:** replace timestamps, random ids, absolute paths and anything else that varies between runs before snapping.
- **Title:** a unique string literal, written directly in the `birdie.snap` call, that says what a reviewer should see.

### Titles

The title becomes the file name, in snake case with `/ \ . :` treated as spaces. `"Error: a.b"` and `"error a b"` both use `error_a_b`, so two such tests overwrite each other with no warning. Make titles differ in their words, not only in case or punctuation.

Birdie finds duplicates only between identical literal titles, and only when the CLI runs. A title passed through a helper or built with `<>` still works, but gets no duplicate check and no `file`/`test_name` in the `.accepted` file. (`.new` files never have those lines.) To share setup, have the helper return the `String` and call `birdie.snap` in each test.

## Reviewing

| Command | Effect |
|---|---|
| `gleam run -m birdie` | interactive review, for a person at a terminal |
| `gleam run -m birdie accept` | accepts **every** pending `.new` file |
| `gleam run -m birdie reject` | deletes every pending `.new` file |
| `gleam run -m birdie stale check` | lists accepted snapshots the last test run didn't use, and exits 1 if there are any |
| `gleam run -m birdie stale delete` | deletes those snapshots, without listing them |

Without a terminal the interactive review fails with "cannot read user input". Don't pipe answers to it: the order of snapshots is not predictable. As an agent, do this instead:

1. Before editing, check `git diff` for changes you didn't make, then run `gleam test` and note any snapshot that already fails or is pending.
2. Make the change and run `gleam test` again.
3. Read every file matching `test/birdie_snapshots/*.new`. For a changed snapshot, diff it against the `.accepted` file of the same name, ignoring the header between the `---` lines.
4. Sort out each one:
   - **Follows from the task:** leave the `.new` file for step 6.
   - **Clearly a bug:** fix the code or the test and rerun. A matching run removes the `.new` file.
   - **Changed for a reason the task doesn't mention**, such as an uncommitted source edit you didn't make: leave it pending and ask the user. A request to make the suite pass is not an answer to that question.
   - **No test uses its title:** it is left over from a renamed or deleted test. Delete it, or `accept` will accept it too. If it was there before you started, tell the user its title and content, since git may not have a copy.
5. If any `.new` file is waiting on the user, stop here: don't run `accept`, because it can't accept only some. List the pending snapshots and your question.
6. Otherwise run `gleam run -m birdie accept`, then `gleam test`.
7. Tell the user which snapshots you accepted, and that no person has reviewed them.

Never write or edit the content of `.accepted` files by hand.

## Files

Snapshots live in `test/birdie_snapshots/`. Commit `.accepted` files with the tests. `.new` files are pending and Gleam's default `.gitignore` doesn't cover them, so add `*.new` or check before committing.

Before 2.0 the folder was `birdie_snapshots/` in the project root. Any review, accept, reject or stale command moves it; commit the move.

## Stale snapshots

Renaming a title or deleting a test leaves its old `.accepted` file behind. To clean up, review and accept the new snapshot as above, then:

```sh
gleam test                           # the full suite
gleam run -m birdie stale check      # read the list
gleam run -m birdie stale delete
```

"Stale" means "not used by the last test run", so after a filtered or interrupted run, valid snapshots are listed and `stale delete` removes them. If that happens, restore them from git. Commit the deletions along with the test change.

In CI, run the check in the same job as the tests, because the record of used snapshots is kept in the temp directory:

```yaml
- run: gleam test
- run: gleam run -m birdie stale check
```

CI needs no other setup: an unaccepted snapshot already fails `gleam test`. Never run `accept` in CI.
