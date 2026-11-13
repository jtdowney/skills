---
name: obsidian-cli
description: >-
  Manage John's Obsidian notes vault from the command line with the `obsidian-cli`
  tool. Use this whenever the user wants to capture, create, read, search, edit,
  move, rename, tag, or organize notes in their Obsidian vault — including working
  with frontmatter (status/tags/dates), routing notes into the PARA folders
  (Projects/Areas/Resources/Archive), appending to a note, opening the daily note,
  or pulling a note's contents back into the conversation. Trigger even when the
  user doesn't say "obsidian-cli" — phrases like "add this to my notes", "make a
  note about X", "what's in my note on Y", "file this under Projects", "tag that
  note done", "find my note about Z", or "log this to my vault" all apply. Prefer
  this over hand-writing files when the task is about managing the Obsidian vault.
---

# Managing an Obsidian vault with `obsidian-cli`

`obsidian-cli` is a Go CLI (Yakitrak, v0.2.x) for working with an Obsidian vault from
the terminal. This skill covers John's vault at `/Users/jtdowney/Notes`, which is
organized with the **PARA** method.

## The two command classes (read this first)

The commands split into two groups, and the difference matters for reliability:

- **File-based (headless, reliable):** `print`, `list`, `frontmatter`, `delete`,
  `move`, `print-default`. These read/write files directly and work non-interactively.
  Prefer these for anything you do on the user's behalf.
- **GUI-driven via `obsidian://` URIs:** `create`, `open`, `daily`, `search`,
  `search-content`. These hand off to the *running Obsidian app*. They need the
  Obsidian application open **and** the vault's registered *name* — not its path.

**Critical gotcha:** John's default vault is registered with its full path as the
"name", so URI commands silently no-op (exit 0, do nothing) unless you pass the real
folder name. **Always pass `--vault Notes` to `create`** (and to `open`/`daily`/`search`
if you use them). File-based commands don't need `--vault` — they use the default path.

Verify the vault any time you're unsure:

```bash
obsidian-cli print-default            # name + path
obsidian-cli print-default --path-only   # just the path (handy for rg/scripts)
```

## Note addressing

- Notes are addressed **by name without the `.md` extension**: `"Packing List"`.
- **Subfolders are part of the name**, relative to the vault root:
  `"3. Resources/Coffee Gear"`. This is how you place a note in a PARA folder.
- Names with spaces must be quoted.

## The PARA layout of this vault

```
/Users/jtdowney/Notes/
├── 1. Projects/    active efforts with a goal + a finish line
├── 2. Areas/       ongoing responsibilities to maintain (no end date)
├── 3. Resources/   reference material / topics of interest
├── 4. Archive/     inactive items moved out of the above three
├── Excalidraw/     drawings (leave alone unless asked)
└── (loose notes)   quick captures live at the root
```

**Routing new notes** — infer the bucket from intent; when genuinely ambiguous, ask:

- A goal with a deadline ("plan the Q3 launch") → `1. Projects/`
- A standing responsibility ("home maintenance", "health") → `2. Areas/`
- Reference/learning ("notes on Rust async", a book summary) → `3. Resources/`
- Something finished or dormant → `4. Archive/` (usually via `move`, not fresh create)
- A fast, uncategorized capture → vault root is fine; don't over-think placement.

Don't silently invent deep new folder hierarchies. Match folders that already exist
(`obsidian-cli list "1. Projects"`) before creating a new path.

## Core workflows

### Capture / create a note

```bash
# Create at the root
obsidian-cli create "Meeting with Sam" --content "Discussed roadmap..." --vault Notes

# Create inside a PARA folder
obsidian-cli create "1. Projects/Website Redesign" --content "## Goals\n..." --vault Notes

# Append to an existing note (doesn't clobber)
obsidian-cli create "Reading List" --append --content "\n- Project Hail Mary" --vault Notes

# Overwrite an existing note deliberately
obsidian-cli create "Scratch" --overwrite --content "fresh start" --vault Notes
```

Notes:
- `--content` takes the body; use `\n` for newlines (it's interpreted).
- You can include YAML frontmatter at the top of `--content` on creation.
- Without `--append`/`--overwrite`, creating over an existing note may not behave as
  you expect — check with `print` first if the note might already exist.

### Read a note back

```bash
obsidian-cli print "Cruise"                       # full contents to stdout
obsidian-cli print "Cruise" --mentions            # also append linked mentions
```

Use `print` to pull a note into the conversation so you can summarize or answer
questions about it.

### Search / find notes

For **headless retrieval, prefer ripgrep over the vault path** — `search-content` opens
the match in the Obsidian GUI and its fuzzy matching is unreliable (it can miss plain
substrings). Get the path once and grep:

```bash
VP="$(obsidian-cli print-default --path-only)"
rg -l --glob '*.md' "search term" "$VP"           # which notes mention it
rg -n --glob '*.md' "search term" "$VP"           # with line context
obsidian-cli list "2. Areas"                       # browse a folder
```

Only reach for `obsidian-cli search` / `search-content` when the user explicitly wants
the note **opened in the Obsidian app** for them to look at.

### Frontmatter (status, tags, dates)

```bash
obsidian-cli frontmatter "My Note" --print                              # show YAML
obsidian-cli frontmatter "My Note" --edit --key status --value done     # set/add a key
obsidian-cli frontmatter "My Note" --delete --key draft                 # remove a key
```

`--edit` adds the key if it's missing. Useful for tagging notes `status: done`,
adding `tags`, or stamping dates.

### Move / rename / archive

```bash
# Rename (and update backlinks across the vault)
obsidian-cli move "Old Title" "New Title"

# Move into a PARA folder — e.g. archive a finished project
obsidian-cli move "1. Projects/Website Redesign" "4. Archive/Website Redesign"
```

Argument order is `move "<source>" "<destination>"`. It rewrites links pointing at the
note, which is the main reason to use `move` instead of `mv`.

### Delete

```bash
obsidian-cli delete "Untitled"        # prints the deleted path; file-based
```

Deleting is destructive. Per John's preferences, confirm before deleting notes you
didn't just create, and never bulk-delete without explicit approval.

### Daily note

```bash
obsidian-cli daily --vault Notes      # create/open today's daily note in Obsidian
```

This is a GUI/URI command — it opens the app and needs `--vault Notes`.

## Operating guidance

- **Headless-first:** for tasks you perform on the user's behalf, lean on the
  file-based commands and `rg`. Use GUI commands (`open`, `search`, `daily`) only when
  the user wants something surfaced *in the Obsidian app*.
- **Read before you overwrite or delete.** `print` is cheap; use it to confirm a note's
  current state before a destructive change.
- **Confirm destructive or broad changes.** Single create/append is fine to just do;
  deleting, overwriting, or moving many notes warrants a quick confirmation.
- **Report what changed** — note the file path(s) touched, since `create`/`move`/`delete`
  echo them.
- **If a `create`/`daily`/`open` appears to do nothing**, you almost certainly forgot
  `--vault Notes` (or Obsidian isn't running). That's the first thing to check.

For the exhaustive flag-by-flag reference and every alias, see
`references/commands.md`.
