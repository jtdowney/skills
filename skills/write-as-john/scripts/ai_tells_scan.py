#!/usr/bin/env python3
"""
ai_tells_scan.py - flag AI writing tells and Strunk violations in a draft.

Usage:
    python3 ai_tells_scan.py draft.md
    cat draft.md | python3 ai_tells_scan.py
    python3 ai_tells_scan.py draft.md --json

Findings are evidence, not verdicts. Density and co-occurrence matter more than
any single hit. Read references/ai-tells.md before acting on output.

No third-party dependencies. Python 3.8+.
"""

import argparse
import json
import re
import sys
from collections import defaultdict

# ---------------------------------------------------------------------------
# Rules. Each: (id, category, severity, compiled regex, message)
# severity: high = almost always cut; med = usually cut, check context;
#           low = noise on its own, meaningful only in aggregate.
# ---------------------------------------------------------------------------

def _r(pattern, flags=re.IGNORECASE):
    return re.compile(pattern, flags)

RULES = [
    # --- Significance puffery -------------------------------------------------
    ("puffery-testament", "Significance puffery", "high",
     _r(r"\b(?:stands|serves|stood|served)\s+as\s+(?:a\s+|an\s+)?(?:testament|reminder|symbol|beacon|cornerstone|hallmark)\b"),
     "Delete. If it matters, the facts already show it."),
    ("puffery-role", "Significance puffery", "high",
     _r(r"\b(?:a|an|its|the)\s+(?:crucial|pivotal|vital|significant|key|critical|central|integral)\s+(?:role|moment|part|step|milestone|juncture)\b"),
     "Replace with what actually happened, or delete."),
    ("puffery-underscore", "Significance puffery", "high",
     _r(r"\b(?:underscor|highlight|emphasiz|reinforc|illustrat|demonstrat)(?:e|es|ed|ing)\s+(?:the\s+|its\s+|their\s+)?(?:importance|significance|need|value|critical|central|vital|role|commitment)\b"),
     "Delete the sentence or state the measurable claim behind it."),
    ("puffery-broader", "Significance puffery", "med",
     _r(r"\b(?:reflect|reflects|reflecting|part of)\s+(?:a\s+)?broader\b|\bbroader\s+(?:trend|movement|shift|landscape|context|effort)\b"),
     "Situating the topic in something bigger. Usually filler."),
    ("puffery-marks-shift", "Significance puffery", "med",
     _r(r"\b(?:mark(?:s|ed|ing)?|represent(?:s|ed|ing)?)\s+(?:a\s+)?(?:significant\s+|major\s+|fundamental\s+)?(?:shift|turning point|departure|evolution|transformation|new era|new chapter)\b"),
     "Name the change instead of announcing that it is one."),
    ("puffery-legacy", "Significance puffery", "med",
     _r(r"\b(?:indelible mark|lasting (?:impact|legacy|impression)|enduring legacy|deeply rooted|rich (?:history|heritage|tapestry|tradition)|evolving landscape|focal point|setting the stage for)\b"),
     "Stock legacy language."),

    # --- Superficial -ing tails ----------------------------------------------
    ("superficial-tail", "Superficial analysis tail", "high",
     _r(r",\s+(?:thereby\s+|thus\s+|further\s+)?(?:highlighting|underscoring|emphasizing|showcasing|reflecting|symbolizing|signaling|cementing|solidifying|reinforcing|demonstrating|illustrating|ensuring|fostering|cultivating|enhancing|contributing to|paving the way|positioning|establishing|marking|allowing for|enabling)\b"),
     "Trailing interpretation bolted onto a fact. Delete the clause."),

    # --- Promotional register -------------------------------------------------
    ("promo-adjectives", "Promotional language", "med",
     _r(r"\b(?:vibrant|groundbreaking|renowned|world-class|best-in-class|cutting-edge|state-of-the-art|seamless|seamlessly|unparalleled|innovative|transformative|game-chang(?:er|ing)|breathtaking|nestled|in the heart of|diverse array|wide array|rich(?:ly)? (?:diverse|varied))\b"),
     "Marketing register."),
    ("promo-commitment", "Promotional language", "med",
     _r(r"\b(?:commitment to|dedication to|passion for|strive[sd]? to|is dedicated to|remains committed)\b"),
     "State what was done, not what is aspired to."),
    ("promo-boasts", "Promotional language", "med",
     _r(r"\bboast(?:s|ed|ing)?\b"),
     "Use 'has'."),

    # --- Vague attribution ----------------------------------------------------
    ("weasel-attrib", "Vague attribution", "high",
     _r(r"\b(?:industry (?:reports|analysts|observers|sources)|experts?\s+(?:say|argue|note|agree|suggest|believe)|observers (?:have )?(?:noted|cited)|(?:some|many) (?:critics|analysts|observers|experts)|studies (?:show|suggest|indicate)|research (?:shows|suggests|indicates)|it is widely (?:believed|held|regarded|accepted)|(?:several|numerous|multiple) sources|commonly regarded as|widely (?:considered|regarded|seen as))\b"),
     "Name the source with a date, or drop the claim."),
    ("weasel-hedge", "Vague attribution", "low",
     _r(r"\b(?:arguably|generally speaking|in many ways|to some extent|by many accounts|often considered)\b"),
     "Hedge with no referent."),

    # --- Negative parallelism -------------------------------------------------
    ("negparallel-notonly", "Negative parallelism", "high",
     _r(r"\bnot\s+(?:only|just|merely|simply)\b"),
     "State the second half directly."),
    ("negparallel-itsnot", "Negative parallelism", "high",
     _r(r"\b(?:it'?s|this is|that'?s|these are|they'?re|isn'?t|aren'?t|wasn'?t)\s+(?:not\s+)?(?:just|merely|simply|only)\b"),
     "State the claim without the setup."),
    ("negparallel-ratherthan", "Negative parallelism", "low",
     _r(r"\brather than (?:a|an|the|just|simply|merely)\b"),
     "Check whether the contrast has a real referent."),

    # --- Copula avoidance -----------------------------------------------------
    ("copula-servesas", "Copula avoidance", "med",
     _r(r"\b(?:serves?|served|serving|functions?|operates?|acts?)\s+as\b|\brepresents?\s+(?:a|an|the)\b|\brefers?\s+to\s+(?:a|an|the)\b"),
     "Use 'is'."),
    ("copula-features", "Copula avoidance", "low",
     _r(r"\b(?:features?|offers?|maintains?|provides?|delivers?)\s+(?:a|an|the|several|multiple|comprehensive|robust)\b"),
     "Marketing verb where 'has' works."),

    # --- Vague connection -----------------------------------------------------
    ("vague-assoc", "Vague connection", "med",
     _r(r"\b(?:associated with|in association with|in connection (?:with|to)|connected (?:with|to)|related to|tied to)\b"),
     "Name the relationship: caused by, used for, owned by, reporting into."),

    # --- Editorializing -------------------------------------------------------
    ("editorial-note", "Editorializing aside", "high",
     _r(r"\b(?:it'?s|it is)\s+(?:important|worth|critical|crucial|essential|useful|helpful)\s+to\s+(?:note|remember|consider|mention|emphasize|highlight|understand|recognize)\b|\b(?:worth noting|it should be (?:noted|emphasized|remembered))\b"),
     "Delete the preamble, keep the content."),
    ("editorial-mayvary", "Editorializing aside", "low",
     _r(r"\bmay vary (?:depending|based|by)\b|\bresults may vary\b"),
     "Disclaimer filler."),

    # --- Restated conclusions -------------------------------------------------
    ("conclusion-restate", "Restated conclusion", "high",
     _r(r"(?:^|\n)\s*(?:#+\s*)?(?:In (?:summary|conclusion|closing)|Overall|Ultimately|To summarize|In short|All in all|At the end of the day)\b"),
     "Delete. A bottom-of-page recap is padding."),
    ("conclusion-section", "Restated conclusion", "med",
     _r(r"(?:^|\n)\s*#{1,6}\s*(?:Conclusion|Key Takeaways?|Final Thoughts?|Challenges(?: and .+)?|Future (?:Outlook|Prospects|Directions)|Looking Ahead)\s*$", re.IGNORECASE | re.MULTILINE),
     "Formulaic outline section."),
    ("conclusion-despite", "Restated conclusion", "high",
     _r(r"\bDespite (?:its|these|the|those|ongoing|such)\b.{0,80}?\b(?:challenges|limitations|obstacles|hurdles|setbacks)\b"),
     "The 'despite challenges' formula."),

    # --- Leftover machine artifacts -------------------------------------------
    ("artifact-chat", "Leftover chat artifact", "high",
     _r(r"\b(?:I hope this helps|Let me know if (?:you'?d like|there'?s|I can)|Would you like me to|is there anything else|Certainly!|Of course!|You'?re absolutely right|Great question|Here'?s a (?:detailed )?breakdown|I hope this (?:message |email )?finds you well)\b"),
     "Chatbot correspondence left in the text. Always remove."),
    ("artifact-model", "Leftover chat artifact", "high",
     _r(r"\b(?:as an AI(?: language model)?|as a large language model|as of my (?:last )?(?:knowledge|training) (?:update|cutoff)|based on (?:the )?available (?:sources|information|search results)|I (?:cannot|can'?t) (?:browse|access))\b"),
     "Model self-reference. Always remove."),
    ("artifact-citation", "Leftover chat artifact", "high",
     _r(r"contentReference|oaicite|oai_citation|turn\d+search\d+|attributableIndex|\[cite:\s*\d+\]|grok_render|:::writing"),
     "Citation markup from a chatbot. Always remove."),
    ("artifact-placeholder", "Leftover chat artifact", "high",
     _r(r"\[(?:insert|your|add|name|company|date|xx+|tbd|placeholder)[^\]]{0,40}\]", re.IGNORECASE),
     "Unfilled placeholder."),

    # --- Strunk: needless words ----------------------------------------------
    ("strunk-thefactthat", "Needless words", "high",
     _r(r"\bthe fact that\b"),
     "Rewrite. 'his failure', not 'the fact that he failed'."),
    ("strunk-padding", "Needless words", "med",
     _r(r"\b(?:in order to|due to the fact that|owing to the fact that|for the purpose of|in the event that|at this point in time|in terms of|with regard to|with respect to|in the process of|it should be noted that|there is no doubt (?:but )?that|the question as to whether|a (?:large )?number of|in many cases|in the case of|on a .{0,12} basis)\b"),
     "Compress. See strunk-checklist.md."),
    ("strunk-intensifier", "Needless words", "low",
     _r(r"\b(?:very|really|quite|rather|somewhat|fairly|pretty much|extremely|incredibly|truly|actually|basically|essentially|literally)\b"),
     "Intensifier. Delete or pick a stronger word."),
    ("strunk-utilize", "Needless words", "med",
     _r(r"\butiliz(?:e|es|ed|ing|ation)\b|\bleverag(?:e|es|ed|ing)\b(?!\s+(?:buyout|ratio|recap|finance|loan))"),
     "'Use'. 'Leverage' as a verb is corporate filler."),
    ("strunk-thereis", "Needless words", "low",
     _r(r"\b(?:there (?:is|are|were|was|will be|has been|have been))\s+(?:a|an|the|no|some|several|many|multiple)\b"),
     "Expletive construction. Usually a stronger verb is hiding here."),

    # --- Strunk: passive voice (heuristic) ------------------------------------
    ("strunk-passive", "Possible passive voice", "low",
     _r(r"\b(?:is|are|was|were|be|been|being|has been|have been|had been|will be)\s+(?:\w+ly\s+)?(?:\w+ed|written|given|taken|seen|shown|known|made|held|found|built|sent|kept|left|drawn|driven|chosen|brought)\b(?=\s+by\b|\s|[.,;])"),
     "Check whether the actor should be named. Some passives are correct."),

    # --- Rhythm and stock moves -----------------------------------------------
    ("stock-doing-work", "Stock move", "high",
     _r(r"\bdoing\s+(?:a\s+lot\s+of|some|real|most\s+of\s+the|the)\s+(?:heavy\s+)?(?:work|lifting)\b"),
     "Meta-commentary on a word. Just define the term."),
    ("stock-colon-reveal", "Stock move", "med",
     _r(r"\b(?:one|the\s+(?:only|real|big|other))\s+(?:wrinkle|catch|problem|twist|trick|difference|caveat|snag)\s*:"),
     "Announces a twist instead of stating it. Lead with the fact."),
    ("stock-quietly", "Stock move", "low",
     _r(r"\bquietly\b"),
     "Personifying adverb ('quietly followed me'). Usually decorative."),
    ("stock-exactly", "Stock move", "low",
     _r(r"\bexactly\s+the\s+(?:kind|sort|type)\s+of\b"),
     "Intensifier setup. Name the thing."),
    ("stock-rather-than", "Stock move", "low",
     _r(r"\brather\s+than\b"),
     "Fine once. Several per post reads as a tic; vary with 'instead of' or restructure."),

    # --- Formatting -----------------------------------------------------------
    ("fmt-emdash", "Formatting", "high",
     _r(r"—|\s–\s"),
     "Em dash (or spaced en dash). Use a comma, colon, parentheses, or period."),
    ("fmt-curly", "Formatting", "med",
     _r(r"[\u2018\u2019\u201c\u201d]"),
     "Curly quote or apostrophe. Use straight quotes."),
    ("fmt-emoji", "Formatting", "high",
     _r("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]"),
     "Emoji. Remove from professional prose."),
    ("fmt-boldbullet", "Formatting", "med",
     _r(r"^\s*(?:[-*+•]|\d+\.)\s+\*\*[^*]{1,60}\*\*\s*[::-]", re.MULTILINE),
     "Bold-lead bullet. Convert to prose or plain bullets."),
    ("fmt-thematicbreak", "Formatting", "low",
     _r(r"^\s*(?:---+|___+|\*\*\*+)\s*$", re.MULTILINE),
     "Thematic break between sections. Usually a Markdown artifact."),
    ("fmt-additionally", "Formatting", "low",
     _r(r"(?:^|\n)\s*(?:Additionally|Moreover|Furthermore|Notably|Consequently|Importantly)\s*,"),
     "Sentence-initial transition. Weak on its own; watch the count."),
]

# AI vocabulary, counted separately since density is what matters.
AI_VOCAB = {
    "2023-mid2024": ["additionally", "boasts", "bolstered", "crucial", "delve", "delved", "delving",
                     "emphasizing", "enduring", "garner", "garnered", "intricate", "intricacies",
                     "interplay", "landscape", "meticulous", "meticulously", "pivotal", "underscore",
                     "underscores", "underscored", "tapestry", "testament", "vibrant"],
    "mid2024-mid2025": ["align", "aligns", "aligned", "bolstered", "crucial", "emphasizing", "enhance",
                        "enhances", "enhanced", "enhancing", "enduring", "foster", "fosters", "fostering",
                        "highlighting", "pivotal", "showcasing", "showcase", "showcases", "underscore",
                        "vibrant"],
    "mid2025+": ["emphasizing", "enhance", "enhances", "enhancing", "highlighting", "showcasing",
                 "showcases", "robust", "comprehensive", "holistic", "nuanced", "multifaceted"],
}
ALL_VOCAB = sorted({w for ws in AI_VOCAB.values() for w in ws})
VOCAB_RE = _r(r"\b(" + "|".join(ALL_VOCAB) + r")\b")

RULE_OF_THREE_RE = _r(
    r"\b([A-Za-z][\w-]{3,}),\s+([A-Za-z][\w-]{3,}),\s+and\s+([A-Za-z][\w-]{3,})\b"
)

SEV_ORDER = {"high": 0, "med": 1, "low": 2}
SEV_LABEL = {"high": "HIGH", "med": "MED ", "low": "LOW "}


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def snippet(text, start, end, width=38):
    lo = max(0, start - width)
    hi = min(len(text), end + width)
    frag = text[lo:hi].replace("\n", " ")
    frag = re.sub(r"\s+", " ", frag).strip()
    hit = text[start:end].replace("\n", " ")
    pre = "..." if lo > 0 else ""
    post = "..." if hi < len(text) else ""
    return f"{pre}{frag}{post}", hit


def strip_code(text):
    """Blank out fenced code and inline code so we don't lint someone's YAML."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    text = re.sub(r"```.*?```", blank, text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]+`", blank, text)
    return text


def dedupe(findings):
    """Two rules often match the same phrase ('not just' and 'it's not just').
    Keep the highest-severity, longest match per overlapping span per category."""
    kept = []
    order = sorted(findings, key=lambda f: (f["category"], SEV_ORDER[f["severity"]],
                                            -(f["end"] - f["start"]), f["start"]))
    for f in order:
        clash = any(
            k["category"] == f["category"] and f["start"] < k["end"] and k["start"] < f["end"]
            for k in kept
        )
        if not clash:
            kept.append(f)
    return kept


def scan(raw):
    text = strip_code(raw)
    words = re.findall(r"[A-Za-z']+", text)
    wc = len(words)

    findings = []
    for rid, cat, sev, rx, msg in RULES:
        for m in rx.finditer(text):
            ctx, hit = snippet(text, m.start(), m.end())
            findings.append({
                "id": rid, "category": cat, "severity": sev, "line": line_of(text, m.start()),
                "start": m.start(), "end": m.end(),
                "match": hit.strip(), "context": ctx, "fix": msg,
            })

    # Rule of three, reported separately with lower confidence.
    for m in RULE_OF_THREE_RE.finditer(text):
        ctx, hit = snippet(text, m.start(), m.end())
        findings.append({
            "id": "rule-of-three", "category": "Rule of three", "severity": "low",
            "line": line_of(text, m.start()), "start": m.start(), "end": m.end(),
            "match": hit.strip(), "context": ctx,
            "fix": "Triplet. Check whether two of the three say the same thing.",
        })

    # Staccato runs: 3+ consecutive short sentences in one paragraph.
    # Blank link targets and bare URLs (same length) so their dots don't split sentences.
    prose = re.sub(r"\]\([^)\s]*\)|https?://\S+", lambda m: " " * len(m.group(0)), text)
    for para in re.finditer(r"[^\n]+(?:\n(?!\s*\n)[^\n]+)*", prose):
        sents = list(re.finditer(r"[^.!?]+[.!?]+", para.group(0)))
        run = []
        for s in sents + [None]:
            if s is not None and len(s.group(0).split()) <= 6:
                run.append(s)
                continue
            if len(run) >= 3:
                start, end = para.start() + run[0].start(), para.start() + run[-1].end()
                ctx, hit = snippet(text, start, end, width=0)
                findings.append({
                    "id": "staccato-run", "category": "Rhythm", "severity": "med",
                    "line": line_of(text, start), "start": start, "end": end,
                    "match": hit.strip(), "context": ctx,
                    "fix": "Run of clipped sentences. Merge into one sentence that carries the rhythm.",
                })
            run = []

    findings = dedupe(findings)

    # AI vocabulary density.
    vocab_hits = defaultdict(list)
    for m in VOCAB_RE.finditer(text):
        vocab_hits[m.group(1).lower()].append(line_of(text, m.start()))
    vocab_total = sum(len(v) for v in vocab_hits.values())
    per_1k = round(vocab_total / wc * 1000, 1) if wc else 0.0

    # Formatting metrics.
    bold = len(re.findall(r"\*\*[^*\n]+\*\*", text))
    emdash = len(re.findall(r"—|\s–\s", text))
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\n+", " ", text)) if len(s.split()) > 1]
    lens = [len(s.split()) for s in sentences]
    avg_len = round(sum(lens) / len(lens), 1) if lens else 0.0
    # Rhythm: stdev of sentence length. Uniform length reads mechanical.
    if len(lens) > 1:
        mean = sum(lens) / len(lens)
        stdev = round((sum((x - mean) ** 2 for x in lens) / (len(lens) - 1)) ** 0.5, 1)
    else:
        stdev = 0.0

    # Title-case headings.
    title_case = []
    for m in re.finditer(r"^\s*#{1,6}\s+(.+)$", text, re.MULTILINE):
        h = m.group(1).strip()
        hw = [w for w in h.split() if len(w) > 3]
        if len(hw) >= 3 and sum(1 for w in hw if w[0].isupper()) / len(hw) > 0.75:
            title_case.append((line_of(text, m.start()), h))

    return {
        "word_count": wc,
        "findings": sorted(findings, key=lambda f: (SEV_ORDER[f["severity"]], f["line"])),
        "vocab": {"total": vocab_total, "per_1000_words": per_1k,
                  "words": {k: len(v) for k, v in sorted(vocab_hits.items(), key=lambda kv: -len(kv[1]))}},
        "metrics": {"bold_spans": bold, "em_dashes": emdash, "sentences": len(sentences),
                    "avg_sentence_words": avg_len, "sentence_length_stdev": stdev},
        "title_case_headings": title_case,
    }


def report(res):
    out = []
    m = res["metrics"]
    out.append("=" * 72)
    out.append(f"AI TELLS SCAN  |  {res['word_count']} words, {m['sentences']} sentences")
    out.append("=" * 72)

    by_sev = defaultdict(int)
    for f in res["findings"]:
        by_sev[f["severity"]] += 1
    out.append(f"Findings: {by_sev['high']} high, {by_sev['med']} med, {by_sev['low']} low")
    out.append(f"AI vocabulary: {res['vocab']['total']} hits "
               f"({res['vocab']['per_1000_words']} per 1000 words)")
    out.append(f"Em dashes: {m['em_dashes']}   Bold spans: {m['bold_spans']}   "
               f"Avg sentence: {m['avg_sentence_words']}w (stdev {m['sentence_length_stdev']})")
    out.append("")

    # Interpretation of the aggregate numbers.
    notes = []
    if res["vocab"]["per_1000_words"] >= 12:
        notes.append("Vocabulary density is high. Density and co-occurrence are the real tell, "
                     "not any single word.")
    if m["em_dashes"] > 0:
        notes.append(f"{m['em_dashes']} em dash(es). John's standing preference is zero.")
    if res["word_count"] > 150 and m["bold_spans"] / max(res["word_count"], 1) * 100 > 2:
        notes.append("Boldface density is high. Bold should be rare enough to mean something.")
    if m["sentences"] >= 6 and m["sentence_length_stdev"] < 5:
        notes.append(f"Sentence lengths are uniform (stdev {m['sentence_length_stdev']}). "
                     "Human prose varies more. Vary the rhythm.")
    if notes:
        out.append("Aggregate signals")
        out.append("-" * 72)
        for n in notes:
            out.append(f"  * {n}")
        out.append("")

    if res["title_case_headings"]:
        out.append("Title Case Headings")
        out.append("-" * 72)
        for ln, h in res["title_case_headings"]:
            out.append(f"  L{ln}: {h}")
        out.append("  -> use sentence case")
        out.append("")

    if res["findings"]:
        cur = None
        out.append("Findings by category")
        out.append("-" * 72)
        for f in sorted(res["findings"], key=lambda x: (x["category"], SEV_ORDER[x["severity"]], x["line"])):
            if f["category"] != cur:
                cur = f["category"]
                out.append("")
                out.append(f"## {cur}")
            out.append(f"  [{SEV_LABEL[f['severity']]}] L{f['line']}: \"{f['match']}\"")
            out.append(f"          {f['context']}")
            out.append(f"          -> {f['fix']}")
        out.append("")

    if res["vocab"]["words"]:
        out.append("AI vocabulary hits")
        out.append("-" * 72)
        items = [f"{w} x{c}" if c > 1 else w for w, c in res["vocab"]["words"].items()]
        out.append("  " + ", ".join(items))
        out.append("")

    out.append("-" * 72)
    out.append("These are symptoms, not verdicts. A flagged sentence that says nothing does not")
    out.append("improve by word substitution. Ask what the sentence claims; if the answer is")
    out.append("'nothing', delete it. See references/ai-tells.md.")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Scan prose for AI writing tells and Strunk violations.")
    ap.add_argument("path", nargs="?", help="file to scan; reads stdin if omitted")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--min-severity", choices=["high", "med", "low"], default="low")
    args = ap.parse_args()

    if args.path:
        with open(args.path, "r", encoding="utf-8") as fh:
            raw = fh.read()
    else:
        raw = sys.stdin.read()

    res = scan(raw)
    cutoff = SEV_ORDER[args.min_severity]
    res["findings"] = [f for f in res["findings"] if SEV_ORDER[f["severity"]] <= cutoff]

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(report(res))


if __name__ == "__main__":
    main()
