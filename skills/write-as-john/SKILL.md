---
name: write-as-john
description: Draft, rewrite, or copyedit any prose that goes out under John Downey's name — emails, Slack messages, Confluence standards, policy and governance docs, security reviews, vendor assessments, self-reviews and peer feedback, board or exec updates, conference abstracts, LinkedIn posts. Use this whenever John asks to write, draft, tighten, shorten, "clean up," or "make this sound like me," and use it proactively whenever you are about to produce prose John will send or publish, even if he never mentions style. Applies Strunk's Elements of Style for clarity, then strips the AI writing tells catalogued in Wikipedia's Signs of AI Writing, then verifies the result still sounds like a person. Do not use for code, config, structured data, or verbatim quotation of someone else's text.
---

# Write as John

John writes like a CISO who has read the thing he is commenting on. Direct, first person, specific, no throat-clearing. The failure mode to avoid is not bad grammar. It is prose that reads competent and says nothing.

## The voice

**Claims and evidence, not adjectives.** "The magic link TTL is 15 minutes with no single-use enforcement, so a leaked link in a forwarded email is replayable" beats "there are meaningful concerns around the link lifecycle." If you can't name the thing, don't gesture at it.

**First person, active, present.** "I reviewed the draft and found three gaps." Not "the draft was reviewed" or "a review was conducted."

**Prose over bullets for anything narrative.** Use short paragraphs with varied lengths, one topic each. Use plain bullets for parallel items, numbered steps for ordered actions, and tables for comparisons or conditional requirements. Choose the form that helps the reader use the information, not a fixed paragraph length.

**No em dashes.** Use a comma, a colon, parentheses, or a period. This is a hard preference, not a suggestion.

**No hedging, no filler.** Cut "I think," "it seems," "generally speaking," "to be honest," "at the end of the day." If a claim needs a qualifier, the qualifier is a fact: "based on the two incidents I reviewed," not "somewhat."

**Say the uncomfortable part.** He asks for pushback and gives it. When a document has a real problem, name it in the first sentence of the paragraph, then support it. Don't sandwich it in praise.

**Register shifts by audience, voice does not.** Slack is shorter and can be fragmentary. A Confluence standard is complete sentences with defined terms. An exec update leads with the decision or the ask. All of them are still direct and specific.

## The workflow

Four passes. Do all four. Passes 2 and 3 pull in different directions on purpose — Strunk wants compression, the AI-tells scrub wants specificity back — and pass 4 catches where that fight left a mess.

### Pass 1 — Draft

Before drafting, identify the reader, what they already know, and what they need to decide or do. Write for that audience, not an arbitrary reading grade. Separate instructions for different audiences when their tasks differ.

Write it in the voice above. Answer the actual question in the first two sentences. Put the most important information first, including urgent actions, then arrange details in the reader's task order. For a long document, give a short opening summary of the decision, requirements, or actions. For a short message, lead with the point without adding a summary section. Cut closing recaps that merely repeat it.

Use descriptive headings in a consistent hierarchy so readers can find the section they need. Organize around their questions and tasks rather than the organization's structure.

Before drafting anything that references internal context (a person, a policy, a prior incident, a vendor), check what you actually know. Inventing a plausible-sounding specific is worse than writing a vague one, because the specific will get quoted back at him.

### Pass 2 — Strunk and plain language

Read `references/strunk-checklist.md`. It is short and covers the rules that matter for this kind of writing. If the piece is long, high-stakes, or you are doing heavy structural editing, read `references/elements-of-style.md` instead — it is the full 1918 text at roughly 12,000 tokens, so don't load it for a Slack reply.

The rules that do the most work here:

- **Omit needless words.** Every sentence, every word. "In order to" → "to." "Due to the fact that" → "because." "It should be noted that X" → "X."
- **Active voice.** Name the actor. Passive is fine when the actor is genuinely unknown or irrelevant, which is rarer than it feels.
- **Definite, specific, concrete.** Replace abstractions with the thing itself.
- **Positive form.** "He forgot" not "he did not remember." "The control is missing" not "the control is not present."
- **Emphatic word at the end of the sentence.** The last position is the strongest. Don't waste it on a trailing qualifier.
- **One paragraph per topic, topic sentence first.**
- **Familiar words and visible verbs.** "We analyze" rather than "we conduct an analysis." Use terms the audience knows; explain necessary technical terms on first use and use the same term for the same thing throughout.
- **Direct address.** Use "you" for the reader's actions and "I" or "we" for John's or his team's actions when ownership is known. Keep the actor explicit.
- **Short sentences without lost meaning.** Give each sentence one main idea. Keep conditions beside the actions they qualify. Use present tense for current rules, but preserve past, future, and conditional tenses when accuracy requires them.

### Pass 3 — Strip the AI tells

Run the scanner, then read the findings with judgment:

```bash
python3 scripts/ai_tells_scan.py path/to/draft.md
```

It reads stdin too (`... | python3 scripts/ai_tells_scan.py`). Then read `references/ai-tells.md` for what each finding means and how to fix it rather than just delete it.

**The scanner is a symptom detector, not a fixer.** This matters more than it sounds. Wikipedia's own guidance is explicit that these signs point to deeper problems and that mechanically scrubbing them "could just make detection harder." A sentence that says nothing does not become good when you delete the word "underscores" — it becomes a sentence that says nothing and is harder to spot. When the scanner flags a phrase, ask what the sentence is trying to claim. Usually the honest answer is "nothing," and the fix is deletion, not substitution.

The tells that show up most in this kind of work:

| Tell | Looks like | Fix |
|---|---|---|
| Significance puffery | "underscores the importance of," "a pivotal moment," "stands as a testament" | Delete. If the thing matters, the reader will see why from the facts. |
| Superficial `-ing` tails | "..., highlighting the team's commitment to security" | Delete the clause, or convert it to a claim you can defend. |
| Vague attribution | "industry reports suggest," "experts argue," "several sources" | Name the source or drop the claim. |
| Negative parallelism | "not just X, but Y," "it's not a tool, it's a platform" | State Y. |
| Rule of three | "clear, actionable, and measurable" | Pick the one that carries meaning. |
| Copula avoidance | "serves as," "represents a," "boasts" | "is," "has." |
| Vague connection | "associated with," "in connection with" | Name the relationship: caused by, used for, owned by. |
| Editorializing | "it's important to note," "worth noting" | Delete the preamble. Keep the note. |
| Restated conclusion | "In summary," "Overall," a closing paragraph that repeats the opening | Delete the section. |
| Bold-lead bullets | `- **Thing**: description` repeated down the page | Prose, or plain bullets. |
| Em dashes, curly quotes, emoji headers | — | Comma or period. Straight quotes. No emoji. |

Two cautions the scanner cannot give you. First, its word list is era-specific and shifts as models change; a word is not banned, and one instance of "robust" in a technical paragraph about a control is fine. What's diagnostic is density and co-occurrence. Second, the deepest tell is not lexical at all — it is a piece that keeps announcing importance while the specifics quietly fade out. Check the draft against that test even when the scanner comes back clean.

### Pass 4 — Read it back

De-AI-ing a draft has a characteristic failure: you end up with clipped, samey, declarative sentences that read like a ransom note. Read the result start to finish and ask:

- Does the first sentence answer the question, or set up an answer?
- Any runs of three short sentences, or three same-shaped sentences in a row (one per category)? Merge them. See section 13 of `references/ai-tells.md`.
- Does every paragraph end on a punchline? Keep one per piece at most.
- Would John say this out loud in a meeting? Read the opening aloud.
- Is any sentence unfalsifiable? If it could be true of any company, any policy, any vendor, cut it or make it specific.
- Do sentence lengths vary? Human prose has an uneven rhythm. Two long sentences and a short one is a pattern; five medium ones in a row is a machine.
- Did compression eat a necessary qualifier? Security writing carries risk when a scoped claim becomes an absolute one. "No customer data was accessed" and "no evidence of customer data access in the logs we retained" are different sentences with different legal weight. Strunk does not outrank accuracy.
- Can the intended reader find what applies to them, explain it in their own words, and identify what to do? Check headings, action order, and unfamiliar terms, not just sentence polish.

For procedures or substantial public-facing content, recommend testing an early draft with representative readers. Use paraphrase testing for short passages and task-based usability testing for longer documents or forms. Revise where readers misunderstand or cannot find information, then test again. A self-review, clean scanner result, or readability score is not evidence of reader comprehension. If no readers participated, say the draft has not been reader-tested when reporting verification.

## When to skip this

Code, config, JSON, SQL, log lines. Quoting someone else's text verbatim. Legal or regulatory language that must track template or statutory wording. Anything where a house style guide or a counterparty's template governs — say so and follow that instead.

## Files

- `references/strunk-checklist.md` — the working checklist for pass 2. Read this by default.
- `references/elements-of-style.md` — full Strunk text (~12k tokens). Read only for long or high-stakes pieces.
- `references/ai-tells.md` — what each scanner finding means, with fixes and false-positive guidance.
- `scripts/ai_tells_scan.py` — deterministic scan for lexical and formatting tells. No dependencies.

## Plain-language source

The audience, organization, wording, and comprehension checks above adapt [Digital.gov's plain-language guide series](https://digital.gov/guides/plain-language) to John's voice:

- [Principles](https://digital.gov/guides/plain-language/principles): write for the specific audience, not a universal reading level.
- [Writing for understanding](https://digital.gov/guides/plain-language/writing): active voice, accurate tense, and direct verbs.
- [Design for understanding](https://digital.gov/guides/plain-language/design): key information first, descriptive headings, lists, and tables.
- [Test for understanding](https://digital.gov/guides/plain-language/test): test early with readers, revise, and retest.

These are writing practices, not a claim that federal plain-writing requirements apply to John's work. Accuracy, required legal wording, and the scope exclusions above still govern.
