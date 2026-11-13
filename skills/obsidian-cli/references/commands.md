# `obsidian-cli` command reference

Exhaustive reference for `obsidian-cli` v0.2.x (Yakitrak). Verified against the vault at
`/Users/jtdowney/Notes`. The vault folder name is **`Notes`** — pass `--vault Notes`
to the URI-based commands.

## Table of contents

- [Global](#global)
- [Command class summary](#command-class-summary)
- [create](#create)
- [print](#print)
- [list](#list)
- [frontmatter](#frontmatter)
- [move](#move)
- [delete](#delete)
- [daily](#daily)
- [open](#open)
- [search / search-content](#search--search-content)
- [print-default / set-default](#print-default--set-default)

## Global

```
obsidian-cli [command] [flags]
-h, --help       help for any command (e.g. `obsidian-cli create --help`)
-v, --version    print version
```

Most commands accept `-v, --vault <name>` to target a vault other than the default.

## Command class summary

| Command          | Aliases | Class      | Needs `--vault Notes`? | What it does |
|------------------|---------|------------|------------------------|--------------|
| `create`         | `c`     | URI (app)  | **Yes**                | Create/append/overwrite a note |
| `open`           | `o`     | URI (app)  | **Yes**                | Open a note in Obsidian |
| `daily`          | `d`     | URI (app)  | **Yes**                | Create/open today's daily note |
| `search`         | `s`     | URI (app)  | **Yes**                | Fuzzy-find and open a note |
| `search-content` | `sc`    | URI (app)  | **Yes**                | Find content and open the match |
| `print`          | `p`     | File       | No                     | Print note contents to stdout |
| `list`           | `ls`    | File       | No                     | List files/folders |
| `frontmatter`    | `fm`    | File       | No                     | View/edit/delete YAML keys |
| `move`           | `m`     | File       | No                     | Move/rename + update links |
| `delete`         | `delete`| File       | No                     | Delete a note |
| `print-default`  | `pd`    | File       | n/a                    | Show default vault name/path |
| `set-default`    | `sd`    | File       | n/a                    | Set the default vault |

> **Why URI commands need the name:** they shell out to `obsidian://new`, `obsidian://open`,
> `obsidian://daily`, etc., which require Obsidian to be running and the vault's *registered
> name*. This vault's default name was set to the full path, so omitting `--vault Notes`
> makes these commands exit 0 while doing nothing.

## create

```
obsidian-cli create "<name-or-subpath>" [flags] --vault Notes
```

| Flag | Short | Meaning |
|------|-------|---------|
| `--content <string>` | `-c` | Body text. `\n` is interpreted as a newline. May include YAML frontmatter. |
| `--append`  | `-a` | Append `--content` to an existing note instead of replacing. |
| `--overwrite` | `-o` | Replace the note's contents. |
| `--open`    |      | Open the note after creating. |
| `--editor`  | `-e` | With `--open`, open in `$EDITOR` instead of Obsidian. |
| `--vault`   | `-v` | Vault name (**required here** — use `Notes`). |

- Name can include a folder path: `create "1. Projects/Launch"` → `.../1. Projects/Launch.md`.
- Without `--append`/`--overwrite`, behavior over an existing note is ambiguous; `print` first.

## print

```
obsidian-cli print "<name>" [--mentions]
```

- Prints the raw note (including frontmatter) to stdout.
- `--mentions` / `-m` appends a list of linked mentions (backlinks) after the body.

## list

```
obsidian-cli list [path]
```

- No arg → lists the vault root. `list "2. Areas"` → lists that folder.
- Folders are shown with a trailing `/`.

## frontmatter

```
obsidian-cli frontmatter "<name>" --print
obsidian-cli frontmatter "<name>" --edit   --key <k> --value <v>
obsidian-cli frontmatter "<name>" --delete --key <k>
```

| Flag | Short | Meaning |
|------|-------|---------|
| `--print`  | `-p` | Print the note's frontmatter only. |
| `--edit`   | `-e` | Set `--key` to `--value` (adds the key if absent). |
| `--delete` | `-d` | Remove `--key`. |
| `--key`    | `-k` | Key to edit/delete. |
| `--value`  |      | Value (required with `--edit`). |

## move

```
obsidian-cli move "<source>" "<destination>"
```

- Renames and/or relocates; **rewrites wiki-links** that pointed at the note.
- Source and destination are name-or-subpath (no `.md`).
- `--open`/`-o`, `--editor`/`-e` open the result after moving.

## delete

```
obsidian-cli delete "<name>" [--open]
```

- Destructive. Echoes the deleted absolute path.
- `--open`/`-o` opens a new note afterward.

## daily

```
obsidian-cli daily --vault Notes
```

- Creates or opens today's daily note via `obsidian://daily`. GUI command.

## open

```
obsidian-cli open "<name>" [--section "Heading"] --vault Notes
```

- Opens the note in Obsidian. `--section`/`-s` jumps to a heading (case-sensitive).

## search / search-content

```
obsidian-cli search --vault Notes                  # fuzzy match a note name, then open
obsidian-cli search-content "<term>" --vault Notes # find a note by content, then open
```

- Both **open the result in Obsidian** rather than printing matches.
- `search-content` fuzzy matching is unreliable (can miss plain substrings).
- **For headless retrieval, use ripgrep instead:**
  ```bash
  rg -n --glob '*.md' "term" "$(obsidian-cli print-default --path-only)"
  ```

## print-default / set-default

```
obsidian-cli print-default [--path-only]
obsidian-cli set-default <vault-name>
```

- `print-default` shows the registered name and path; `--path-only` prints just the path.
- `set-default` registers the default vault. NOTE: if given a path, the path also becomes
  the "name", which breaks URI commands — register the bare folder name (`Notes`) to make
  `create`/`open`/`daily` work without an explicit `--vault`.
