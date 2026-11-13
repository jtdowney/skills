---
name: documentation-audit
description: Use when reviewing library docs, auditing module documentation, checking doc comments match code, or when docs sound AI-generated. Triggers on "review docs", "audit documentation", "check docs", or documentation quality concerns.
---

# Documentation Audit

Audit public API documentation for accuracy, completeness, and human voice.

## Voice Principles

Documentation should sound like a direct, experienced engineer wrote it. Not an AI.

### AI-Voice Red Flags

Strip these on sight:

| Pattern | Problem |
|---------|---------|
| `## Parameters` / `## Returns` sections restating type signatures | Type signatures already communicate this |
| "This module provides functionality to..." | Filler. Just say what it does. |
| "This function is responsible for..." | Same. |
| "simplifies the process of" | Vague. Say what it actually does. |
| Bolded bullet lists of "features" | Promotional AI tone |
| Every function doc following identical template | Rigid uniformity is an AI fingerprint |
| "This is a [category]" framing | Over-explaining ("This is a security feature") |
| Provenance descriptions ("Decoded from...", "Encoded as...", "Parsed from...") on field/parameter docs | Document what the value *is*, not how it got there. The receiver doesn't need the upstream encoding. "Raw challenge bytes." beats "Decoded from the base64url string in the request JSON." |
| Non-ASCII characters anywhere in docs (em dashes —, en dashes –, Unicode arrows →⇒←, smart quotes "" '', bullets •, ellipsis …, etc.) | Non-ASCII characters are AI fingerprints. They must be **critical** to the documentation to stay (e.g., a project's established notation, content that genuinely requires them). Otherwise replace with ASCII: colons/periods/commas for em dashes, "to"/"becomes" for arrows, plain `"`/`'` for smart quotes, `-`/`*` for bullets, `...` for ellipsis. Rewrite in context, don't just swap the character. |
| `- **Bold label**: description` bullet pattern | Humans write plain bullets; bold-label lists signal AI formatting |

### What Good Docs Look Like

- **First sentence does the work.** If someone only reads line 1, they know what the function does.
- **Only add detail the type signature doesn't convey.** Format requirements, behavioral quirks, protocol constraints. Not parameter names and return types.
- **Document what, not provenance.** Describe the value as the reader receives it ("Raw bytes", "User handle"). Don't explain how upstream code produced it ("Decoded from the base64url string in the JSON envelope"). Provenance belongs in the parser, not the field.
- **Vary structure.** Some functions need one line. Some need an example. Don't force every doc into the same mold.
- **Use imperative mood.** "Builds a request" not "This function builds a request."
- **Keep examples where they earn their place.** Module-level examples showing the full workflow: yes. Per-function examples that duplicate the module example: no.

## Audit Workflow

### 1. Scope

Find all public API surface. Skip non-public and non-library items:
- Language-specific: `pub` (Gleam), `pub` (Rust), `__all__` (Python), exported (Go/TS)
- Skip `@internal`, `internal/` modules, `_`-prefixed, `pub(crate)`, etc.
- Skip example applications. Examples are learning-by-reading code, not doc targets.
- Internal modules (`internal/`) exist for the library's own use and don't need doc comments

### 2. Completeness

| Item | Required | Recommended |
|------|----------|-------------|
| Module | Purpose statement | Usage example |
| Function | What it does (1 line) | Detail only when non-obvious |
| Type | What it represents | Field docs for non-obvious fields |
| Constant | What it represents | (none) |

### 3. Accuracy

Compare docs against code:
- Do stated behaviors match implementation?
- Do examples compile and reflect current API?
- Are error conditions documented correctly?

### 4. AI-Voice Scan

For every doc comment, ask: "Would a human write this?" Look for:
- Templated `## Parameters` / `## Returns` that just restate types
- "This module provides..." / "This function is responsible for..."
- Redundant information the type signature already communicates
- Identical structure across every function regardless of complexity
- Promotional qualifiers ("Well tested", "Comprehensive", "Robust")
- Provenance descriptions on field/parameter docs ("Decoded from...", "Encoded as...", "Parsed from..."). Document what the value is, not how it got there.
- Any non-ASCII characters. Run a scan such as `rg -nP '[^\x00-\x7f]'` against the doc files. Each non-ASCII character must be **critical** to the documentation (project-established notation, content that genuinely requires it). Otherwise replace with ASCII: em dashes/en dashes become colons, periods, commas, or conjunctions; Unicode arrows (→⇒←) become "to" or "becomes"; smart quotes ("" '') become plain `"` and `'`; bullets (•) become `-` or `*`; ellipsis (…) becomes `...`. Rewrite in context, don't just swap the character.
- `- **Bold label**: description` bullet pattern (plain bullets read as human-written)

### 5. Consistency

- Same concept = same word everywhere
- Consistent mood (imperative preferred)
- Code blocks formatted uniformly

## Output

```markdown
## Documentation Audit: [Module/Project]

### Summary
- Public items: X, Documented: Y (Z%)
- AI-voice issues: N
- Accuracy issues: N
- Missing docs: N

### AI-Voice Issues
- `module.gleam`: "This module provides functionality to..." (rewrite)
- `build` functions: Templated ## Parameters sections (strip)

### Accuracy Issues
- `function_name`: Doc says X, code does Y

### Missing Documentation
- [ ] `function_name`: no doc comment
- [ ] `TypeName`: undocumented

### Recommendations
1. Priority fixes (accuracy + AI voice)
2. Missing docs for key entry points
```

## Language-Specific

### Gleam
- Module docs: `////`, function docs: `///`
- All `pub` items need doc comments
- Types with multiple constructors: each constructor gets a doc
- Type signatures are visible in hexdocs. Don't restate them in prose.

### Rust
- Item docs: `///`, module docs: `//!`
- Skip `#[doc(hidden)]` items
- Verify doctests compile

### Go
- Comment before declaration
- Package comment in one file
- Exported names (capitalized) need docs

### Python
- Docstrings on modules, classes, functions
- Check `__all__` exports
- Verify type hints match docstrings

### TypeScript
- JSDoc on exported items
- Check `index.ts` exports
