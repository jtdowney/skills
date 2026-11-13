# AI writing tells: what to fix and how

Distilled from Wikipedia's *Signs of AI Writing* (WikiProject AI Cleanup) and adapted from an encyclopedia-editing context to professional and technical writing. Use with `scripts/ai_tells_scan.py`.

## Read this before fixing anything

Three things the source guide is emphatic about, all of which survive the move out of Wikipedia:

**The signs are symptoms, not the disease.** The guide warns that treating these as the problems to be fixed "could just make detection harder." A paragraph of empty significance-claiming does not improve when you swap "underscores" for "shows." It gets harder to notice. When something is flagged, the question is what the sentence claims, not which word to substitute.

**The list is descriptive, not prescriptive.** None of these words or constructions is forbidden. Humans write "crucial." Humans use em dashes. What is diagnostic is *density and co-occurrence*: one flagged word in a page is noise, eight in a paragraph is a fingerprint.

**The underlying mechanism is regression to the mean.** A model predicts the statistically likely continuation, so specific and unusual facts get smoothed into generic positive description. The guide's image is worth keeping: a portrait blurring into a generic sketch while the caption shouts louder that the subject is important. The text becomes simultaneously *less specific and more exaggerated*. That trade is the thing to watch for. Every check below is a proxy for it.

---

## Language and tone

### 1. Undue emphasis on significance and legacy
**Markers:** stands as / serves as, is a testament to, a crucial/pivotal/vital/significant/key role or moment, underscores its importance, reflects broader, symbolizing its lasting, contributing to the, setting the stage for, marking a shift, key turning point, evolving landscape, focal point, indelible mark, deeply rooted.

**What it is:** puffing up the subject by asserting that some arbitrary aspect of it represents or contributes to something bigger. Models do this even for mundane subjects, and sometimes hedge first ("while a minor detail") before doing it anyway.

**Fix:** delete the claim. If significance is real, it follows from the facts you already stated. In a security memo, "this marked a pivotal shift in our detection posture" is either false or is a claim you should be able to write as "median detection time went from 14 days to under 4 hours."

### 2. Superficial analysis tacked onto facts
**Markers:** a trailing present participle clause — "..., highlighting X," "..., underscoring Y," "..., reflecting Z," "..., ensuring," "..., fostering," "..., contributing to," "..., demonstrating a commitment to."

**What it is:** interpretive filler appended to a factual sentence to make it sound analyzed. Retrieval-augmented models make this worse by attaching the interpretation to a real named source that never said it.

**Fix:** delete the clause. If the interpretation matters, promote it to its own sentence with its own support. Never leave one attached to a source unless the source actually makes that point.

### 3. Promotional and advertisement-like language
**Markers:** boasts a, vibrant, rich, profound, robust, enhancing, showcasing, exemplifies, commitment to, groundbreaking, renowned, seamless, cutting-edge, diverse array, world-class, best-in-class.

**What it is:** models drift toward marketing register even when told not to. It shows up in vendor writeups, tool evaluations, and anything describing a team or a program. Newer models are subtler — less "the best," more "a robust and comprehensive approach."

**Fix:** for a vendor or product, describe what it does and what it costs. For a team, describe what it shipped. "Commitment to" is almost always deletable: "our commitment to least privilege" → "we enforce least privilege" or, if you don't, say that instead.

### 4. Vague attribution and overgeneralized opinions
**Markers:** industry reports suggest, experts argue, observers have noted, some critics argue, studies show, it is widely believed, several sources.

**What it is:** weasel wording, plus inflating one source into a consensus. Common failure: presenting one analyst's view as what "the industry" thinks.

**Fix:** name the source, with a date, or drop the claim. In a security context this is not just style — an unattributed "industry benchmarks indicate" in a risk memo is a claim someone will ask you to produce.

### 5. Rule of three
**Markers:** "adjective, adjective, and adjective" or three parallel short phrases, especially in a summary or a recommendation.

**What it is:** models default to triplets, and use the triplet to make thin analysis look comprehensive. Two of the three items are usually the same idea in different words.

**Fix:** keep the one that carries information. "Clear, actionable, and measurable guidance" → "measurable guidance," or specify the measure.

### 6. Negative parallelism
**Markers:** "not only X but also Y," "it's not just X, it's Y," "no X, no Y, just Z," "rather than X, this is Y."

**What it is:** a rhetorical setup that corrects a misconception the reader never had. Widely considered the single most reliable tell.

**Fix:** state Y. If X genuinely needs contrast, make it a real one with a real referent: "the finding is a logging gap, not a data breach" is fine because someone actually claimed the latter.

### 7. Copula avoidance
**Markers:** serves as, stands as, functions as, operates as, represents a, boasts, features, maintains, offers, refers to.

**What it is:** models systematically avoid plain *is* and *has*, replacing them with marketing-adjacent verbs. Measured as a >10% drop in *is*/*are* in academic writing after 2023.

**Fix:** *is*. *has*. "Panther serves as our primary audit log store" → "Panther is our audit log store." Note that this compounds with rule 3: *features* and *offers* are also promotional.

### 8. Vague connection or association
**Markers:** associated with, in connection with, in association with, connected to, related to.

**What it is:** abstracting away a relationship instead of naming it. Often paired with buzzspeak.

**Fix:** name the relationship. Caused by, used for, owned by, reported by, reporting into, downstream of. "Risks associated with the vendor" → "risks the vendor introduces" or "risks in how we've configured the vendor," which are different sentences and you should know which one you mean.

### 9. Editorializing asides
**Markers:** it's important to note, it's worth noting, it's crucial to remember, it should be emphasized, may vary.

**What it is:** an older tell (2022–2024) that still recurs. Signals to the reader that what follows is important instead of writing something important.

**Fix:** delete the preamble, keep the content. If it's worth noting, note it.

### 10. Restated conclusions and challenge/future-prospect formulas
**Markers:** In summary, In conclusion, Overall, Ultimately; a closing section titled Conclusion, Challenges, Future Outlook, or Key Takeaways; "Despite these challenges..."

**What it is:** the model finishes by summarizing what it just said, or by generating a rigid outline section that says nothing specific.

**Fix:** delete. Exception: an executive summary at the *top* of a long document is real and useful. A summary at the bottom of a two-page memo is padding. If John asked for a "so what," that is a recommendation with an owner and a date, not a recap.

### 11. AI vocabulary density
**Markers by era, since the vocabulary drifts:**
- 2023–mid 2024: additionally, boasts, bolstered, crucial, delve, emphasizing, enduring, garner, intricate, interplay, key, landscape, meticulous, pivotal, underscore, tapestry, testament, valuable, vibrant
- mid 2024–mid 2025: align with, bolstered, crucial, emphasizing, enhance, enduring, fostering, highlighting, pivotal, showcasing, underscore, vibrant
- mid 2025 onward: emphasizing, enhance, highlighting, showcasing, plus notability/coverage language

**Important:** this applies to the *specific words*, not their synonyms, and not to formal or long words in general. "Fancy prose" is not a tell. Context matters — *underscore* can mean an underline, *landscape* can be literal, *robust* is a legitimate engineering term. Look at the count, not the presence.

### 12. Elegant variation
Cycling through synonyms to avoid repeating a word, from an old repetition penalty. In technical writing this is actively harmful: if it's a "magic link" in paragraph one, it is not a "passwordless token," "authentication link," or "one-time credential" in paragraphs two through four. Pick the term and repeat it.

### 13. Rhythm and stock moves in personal writing
Patterns a humanizer (Rephrasy) rewrote in John's own blog posts. They read as polished-by-a-model even when every word is his. The scanner flags the lexical ones; the rest need a read.

- **Staccato runs.** "One chapter of fiction. Next session, one chapter of non-fiction. Next, one chapter of technical. Then back around." Three or more clipped sentences in a row. Merge into one sentence: "I read one chapter of fiction, one of non-fiction, and one technical chapter, then went back around."
- **Sentence-level triads.** Three consecutive sentences with the same shape, one per category: "Technical books demanded precision. Non-fiction kept me focused on incentives. Fiction reminded me..." This is rule of three at paragraph scale. Fold them into one sentence, or break the parallelism so each item gets the length it actually needs.
- **Meta-commentary on a word.** "'Technical' is doing some work here." Define the term: "By technical I mean..."
- **Colon reveals.** "One wrinkle: ...", "Each move works the same way: ..." The setup announces a twist. State it, or open with a plain question ("But how do you scan a phone's own screen?").
- **Aphoristic paragraph closers.** "It read like a replay." "The answer was often all three." One per post can land. One per paragraph is a pattern; fold the point into the sentence before it.
- **Decorative adverbs and intensifiers.** "quietly followed me," "exactly the kind of thing," "exactly the fiction I wanted."
- **Abstract-noun topic sentences.** "Dense books became survivable." "Meaning under constraint was the third thread." "The downsides were real." Labels the paragraph instead of starting it. Lead with the concrete claim.
- **"Rather than" density.** Four in one post is a tic.

**Blog register exception to the hedging rule.** In a personal post, a hedge about your own experience ("still within the realm of realistic, I think") is honest and adds the uneven rhythm humans have. The no-hedging rule still applies to claims about facts, systems, and other people.

**Humanizer output is a suggestion list, not a draft.** Rephrasy also invented facts (a different year, books "I'd read," a leadership team recommendation that never happened), dropped all Markdown, and reversed meanings. Take its phrasing sentence by sentence, verify every claim against the original, and never paste it wholesale.

---

## Formatting

| Tell | Note | Fix |
|---|---|---|
| Em dashes | Models overuse them, usually spaced, where a comma or colon belongs. As of 2026 studies, Claude in particular still uses them above professional-writer baseline. John's standing preference is zero. | Comma, colon, parentheses, or period. |
| Bold-lead bullets | `- **Term**: description` repeated down a page. Inherited from readmes and slide decks. | Prose, or plain bullets with no inline bold. |
| Excessive boldface | Bolding every instance of a key term, "key takeaways" style. | Bold for genuine emphasis, roughly once per screen. |
| Title Case Headings | Models capitalize every main word in headings. | Sentence case. |
| Curly quotes and apostrophes | ChatGPT and DeepSeek default to them; also produced by Word and macOS, so weak on its own. | Straight quotes in anything going into a wiki, ticket, or code path. |
| Emoji as formatting | Emoji prefixing headings or bullets. | Remove. |
| Thematic breaks between sections | `---` between every section, a Markdown artifact. | Remove unless the format needs it. |
| Level-1 heading repeating the title | Model doesn't know the doc already has a title. | Remove. |
| Skipped heading levels | Jumping H1 to H3. | Fix the hierarchy. |
| Unnecessary tables | Two-row tables that should be a sentence. | Prose. |
| Sentence-initial "Additionally," | Also Moreover, Furthermore, Notably. Weak on its own, since human essayists do it too. | Vary or delete; usually the connection is already clear. |

## Leftover machine artifacts

Always fatal, always check before sending: "I hope this helps," "Certainly!," "Would you like me to," "Let me know if you'd like," "As an AI language model," "as of my last knowledge update," "based on the available sources," bracketed placeholders like `[Insert name]`, and citation markers such as `contentReference`, `oaicite`, `turn0search0`, `[cite: 1]`. Also: "I hope this message finds you well" in anything that is not a letter.

## What is *not* a tell

Do not chase these; you will damage the writing:

- Formal or academic register on its own
- Correct grammar and clean formatting
- Transition words in isolation
- Any single word from the vocabulary list
- Em dashes used by someone who has always used them (though John does not)
- Curly quotes from Word or macOS autocorrect
- Consistent structure in a document that is supposed to be structured, like a standard or a runbook

## The test that beats every checklist

Read the draft and ask: could this paragraph be true of any company, any vendor, any incident? If yes, it is generic regardless of which words it uses. Specificity is the actual signal. Everything above is a proxy for it.
