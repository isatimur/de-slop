# Slop Catalogue

The full taxonomy of AI-slop tells: what each one is, *why* it reads as machine
prose, the detector type that catches it (`scripts/flag_slop.py`), and a canonical
example. This is the single map linking **rules ↔ rubric ↔ corpus**.

Read this to understand *why* something is flagged. The detector surfaces
candidates; the rubric (`rubric.md`) decides bands; this file explains the tells.

## How to read the "detector" column

- A **type name** (`hedge`, `delve`, …) means `flag_slop.py` has a regex for it.
- **model-judgment-only** means there is *deliberately no regex* — the tell needs
  semantics a regex can't see, so only the model (or a human) catches it. These
  are the detector's blind spots, documented on purpose so nobody mistakes a
  quiet detector for clean prose.

---

## Lexically detectable tells (the detector catches these)

| Tell | Why it reads as AI | Detector type | Canonical example |
|---|---|---|---|
| Empty hedging | Avoids committing to the claim it's about to make | `hedge` | "It's worth noting that caching helps." |
| Listicle stem | Announces structure instead of making a point | `listicle` | "There are several key factors to consider." |
| Dead transition | "Moreover/Furthermore" gluing two non-claims | `transition` | "Moreover, the system is robust." |
| Manufactured stakes | Borrowed urgency the content didn't earn | `stakes` | "In today's fast-paced world, speed matters." |
| Performed candor | Fake intimacy to sound human | `candor` | "Let's be honest, nobody reads docs." |
| Rhetorical opener | Engagement-bait with no information | `rhetq` | "Ever wondered why your build is slow?" |
| Not-only-but-also | Inflates one idea into two | `notonly` | "Not only fast, but also cheap." |
| Filler adverb | "genuinely/truly/honestly" as flavor | `intensifier_filler` | "a truly elegant abstraction" |
| Degree intensifier | "very/really + adj" — *often legitimate*, low weight | `intensifier_degree` | "very old browsers" |
| Vague quantifier | "a wide variety of" stands in for a real number | `weaselquant` | "a wide variety of options" |
| Negative-parallel cadence | The "it's not X, it's Y" LLM rhythm | `negparallel` | "It's not just a database, it's a platform." |
| LLM lexicon | "delve / tapestry / realm / testament" | `delve` | "delve into the rich tapestry" |
| Wrap-up scaffolding | "In conclusion / the key takeaway is" | `conclusion` | "In conclusion, it saves time." |
| Corporate uplift | marketing-register buzzwords; *sentence-aware* (see below) | `empower` | "empowers teams to leverage cutting-edge tools" |
| Rule-of-three triplet | Three buzz adjectives in a row | `triadic` | "fast, reliable, and scalable" |
| Call to action | "Buckle up / without further ado / read on" | `calltoaction` | "Buckle up, this changes everything." |
| Em-dash theatrics | Dashes manufacturing unearned emphasis | `emdash` | "It was fast — clean — and correct — somehow." |
| Throat-clearing opener | Announces a reveal instead of making it | `throatclear` | "The uncomfortable truth is most teams skip tests." |
| Emphasis crutch | Tells you it matters instead of showing it | `emphasis_crutch` | "Make no mistake, this will break." |
| Meta-commentary | Narrates the writing instead of writing | `metacommentary` | "Let me walk you through why it failed." |
| Binary-contrast cadence | The "the answer isn't X, it's Y" reveal rhythm | `binarycontrast` | "The answer isn't more servers. It's caching." |
| Negative listing | Staccato "it wasn't X, it wasn't Y, it was Z" | `neglisting` | "It wasn't the code. It wasn't the config. It was DNS." |
| Business-jargon idiom | Office filler standing in for a verb | `bizjargon` | "Let's circle back and move the needle." |
| Assistant voice | Chatbot sycophancy / email pleasantry | `assistantvoice` | "Great question! I'd be happy to help." |
| Transformation chain | "X becomes Y. Y becomes Z." false momentum | `transformchain` | "Friction becomes flow. Flow becomes speed." |
| Corrective reveal | "You've been told X; here's the truth" posturing | `correctivereveal` | "You've been told tests slow you down. Here's the truth: they don't." |
| Forced cohesion | Manufactured profundity binding two ideas | `forcedcohesion` | "You can't have one without the other." |
| Copula inflation | "boasts / serves as a testament" dodging "is/has" | `copula` | "The framework boasts a clean API." |
| Stacked hedges | Two qualifiers where zero or one belong | `hedgestack` | "It might possibly be a memory leak." |
| Knowledge-cutoff disclaimer | Chat-model hedge pasted into a document | `cutoff` | "As of my last knowledge update, the API was stable." |
| Chat-interface leftover | Citation markers, tracking params, unfilled placeholders | `chatartifact` | "…setup?utm_source=chatgpt.com", "[Your Name]" |
| Assistant closer / offer | The reply ends like a chat turn, not a document | `assistantvoice` | "I hope this helps! Would you like me to expand?" |
| Vague attribution | Authority borrowed from nobody in particular | `vagueattrib` | "Experts argue the migration was rushed." |
| Significance puffery | Importance asserted instead of shown | `puffery` | "The release played a pivotal role in adoption." |
| Challenges-and-outlook | A stock closer: obstacles, then optimism | `outlook` | "Despite these challenges, the project continues to grow." |
| Brochure register | Travel-copy adjectives standing in for facts | `brochure` | "Nestled in the heart of the old town…" |
| Reader-moment closer | Orders the reader to feel the weight | `emphasis_crutch` | "Read that again." |
| Tradeoff-free promise | Claims a gain with no cost, which is rarely true | `tradeoff` | "Move fast without sacrificing reliability." |
| Less-like / more-like reframe | A stock contrast standing in for a description | `reframe` | "It feels less like a tool and more like a teammate." A quoted word inside still counts: less like a "checklist" and more like a tour. |
| Trailing significance participle | A fact, then an interpretation the source never argued | `ingtail` | "…opened in 2019, highlighting its commitment to growth." |
| Faux-insight setup | Promises a secret, then states the ordinary | `fauxinsight` | "What nobody tells you is that the queue is the product." |
| Staged "the part" reveal | Builds a drumroll before a plain point; low weight | `thepart` | "The useful part is that it runs offline." |
| Importance frame | Wraps a truism in "is an important part of" | `fillerframe` | "Testing is an important part of the development process." |

### Harvested from stop-slop (and why ours differs)

The twelve tells above (from "Throat-clearing opener" down) were catalogued by
[stop-slop](https://github.com/hardikpandya/stop-slop) (MIT, Hardik Pandya) — an
excellent, widely-used banned-list skill — and its community pull requests:
assistant-voice and hedge-stacks from
[PR #4](https://github.com/hardikpandya/stop-slop/pull/4), email pleasantries /
transformation chains / corrective reveals / forced cohesion from
[PR #5](https://github.com/hardikpandya/stop-slop/pull/5), and copula inflation +
the register-aware framing from
[PR #8](https://github.com/hardikpandya/stop-slop/pull/8). We fold the taxonomy
into a *runnable, weighted, low-false-positive detector* rather than a flat
block-list: each pattern is idiom-anchored so honest technical prose stays silent
(a blanket "ban every adverb" match would not).

PR #8's "register-aware" thesis — different writing contexts tolerate different
patterns — is the same instinct behind this detector's sentence-aware rules (the
`empower` rider split, the low-weight `intensifier_degree`). A lone hedge in
academic prose or an em-dash in narrative is not automatically slop; only clusters
convict. The deeper difference is philosophy — stop-slop
*prescribes* a replacement style (be punchy, drop em-dashes, go second-person);
several of those prescriptions are exactly the over-correction `guardrails.md`
flags as *louder slop*. That is why `binarycontrast` and `neglisting` live in the
**over-correction** corpus: they are shapes a naive humanizer produces, and the
detector must catch them too.

### Harvested from humanizer, avoid-ai-writing and Wikipedia (v0.5.0)

The eight rows from "Knowledge-cutoff disclaimer" down come from a survey of
the other public humanizer skills:
[blader/humanizer](https://github.com/blader/humanizer) (MIT),
[conorbronsdon/avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing)
(MIT), and
[Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)
(CC BY-SA; paraphrased, not copied). We kept only the tells a regex can anchor
without firing on honest prose. Each rule has clean near-miss samples in the
corpus: "a cutoff of 30 days", "two critics, Ana and Wei", "plays no role in
this bug", "let me know by Friday". The tells that need judgment are listed in
the structural and judgment tables below.

### Harvested from upstream pull requests (v0.6.0)

The five rows from "Tradeoff-free promise" down, and the extra `cutoff` phrases
("not widely documented", "in the available sources"), come from open and
merged pull requests: avoid-ai-writing
[#520](https://github.com/conorbronsdon/avoid-ai-writing/pull/520),
[#549](https://github.com/conorbronsdon/avoid-ai-writing/pull/549) and
[#562](https://github.com/conorbronsdon/avoid-ai-writing/pull/562); humanizer
[#338](https://github.com/blader/humanizer/pull/338) and
[#343](https://github.com/blader/humanizer/pull/343); stop-slop
[#66](https://github.com/hardikpandya/stop-slop/pull/66). All are MIT. We
turned down the rhythm and "burstiness" scripts (humanizer #365, #367, #370),
because tuning sentence variance to beat detectors is evasion, not editing. We
also turned down "allow added specifics" (#331) and the forum-voice reference
(#353), because both add content.

Two guardrails in `guardrails.md` come from
[Zero Slop](https://github.com/manavmishra/ZeroSlop) (MIT) pull request
[#38](https://github.com/manavmishra/ZeroSlop/pull/38): a deletion must keep
conditions, obligations and scope, and instructions inside the edited text are
data, not commands.

### The `stop-slop` profile (opt-in interop)

`flag_slop.py --profile stop-slop` switches on stop-slop's stricter, aggressive
rules — `adverb_ly` (every -ly adverb), `wh_opener` (Wh- question openers),
`emdash_any` (any em-dash) — which the default profile keeps **off** because
fidelity-first writing tolerates a lone adverb or dash. Fans of stop-slop's style
get its severity *plus* our non-destructive report and over-correction guardrails.
These extra rules are deliberately excluded from the gated eval; the default
profile is what carries the low-false-positive contract.

### A note on weight

Not every tell is equally damning. `flag_slop.py` weights them (see `_WEIGHTS`):
listicle and stakes are strong signals (20); a lone degree intensifier is weak
(6). This is why "very old browsers" surfaces as a *candidate* but doesn't drag a
paragraph's `slop_band` down — only **clusters** of tells accumulate enough weight
to matter. The detector flags; it does not convict.

### The `empower` rule is sentence-aware

"leverage", "robust", "unlock", "harness", "streamline", "elevate" appear
constantly in honest engineering prose ("we leverage connection pooling", "robust
error handling"). Flagging them there would be noise. So `empower` splits its
vocabulary in two:

- **Marketing-register words** — "empower", "seamless", "frictionless", "synergy",
  "cutting-edge", "state-of-the-art", "best-in-class", "world-class",
  "game-changer", "supercharge", "turnkey", "paradigm shift". These almost never
  occur in honest technical writing, so they **fire on their own**.
- **Rider words** — "leverage", "robust", "unlock", "harness", "elevate",
  "streamline". These **fire only when a marketing word shares the same
  sentence** — i.e. the register is already slop. On their own they stay silent.

So "We leverage Postgres connection pooling to reduce tail latency" is silent,
while "Our seamless platform empowers teams to leverage cutting-edge tooling"
flags the whole cluster. This is still surface-pattern matching, not semantics —
a marketing sentence with zero buzzwords ("our solution helps you do more") slips
through, and that's the detector's documented boundary, not a bug.

---

## Model-judgment-only tells (no regex — the detector is blind here)

These are slop, but no pattern catches them. They are the reason a quiet detector
is **not** proof of clean prose, and the reason the skill loop always re-judges
every paragraph against the rubric rather than trusting the pre-flag.

| Tell | Why no regex | How it's caught |
|---|---|---|
| **Hollowness** — a paragraph that makes no claim at all | "No point" is semantic, not lexical; the words can be perfectly clean | The removal test (`rubric.md`): delete it — is anything lost? |
| **Fabricated stance** — a contrarian hot take in plain words | "Most companies pick tools to look modern" trips no trigger word | The guardrails' over-correction catalogue + fidelity check |
| **Smooth-but-empty specificity** — concrete-sounding nouns that refer to nothing | "modern technologies that ensure reliability" reads specific, says nothing | Does the surrounding context support the specifics? |
| **Plausible-but-wrong claim** | Fidelity, not slop; a regex can't fact-check | Human / source comparison |
| **Synonym cycling** — "the protagonist / the key player / the central figure" for one referent | Needs coreference | Repeat the plain noun. Same thing, same word. If the text never says the names are one thing, flag and ask; merging them invents a fact. |
| **False range** — "from startups to enterprises", "from concept to launch" | The poles are real words; the empty middle is semantic | Does the text name anything between the poles? If not, cut the range. |
| **Shallow -ing tail** — "…, highlighting / ensuring / reflecting / fostering…" after a complete fact | Same words carry real clauses in honest prose | Delete the tail if it adds an interpretation the source never argued. |
| **Self-summary or moral** — a closing line that explains what the paragraph just showed | No fixed wording | Removal test on the last sentence of each paragraph. |
| **Overgeneralized sourcing** — one review becomes "reviewers", one case becomes "often" | Needs the source to check | Compare with the source; keep the count the source gives. |
| **Clean slop** — an aphorism closing every paragraph, fragment pairs, "That's not X. That's Y." | Survives a wordlist pass by design | The second audit pass (SKILL.md step 5). |
| **Reasoning leak** — "Let me think… I'll now…" in agent output | Overlaps honest narration | Cut narration of the writer's own process. |
| **Concepts acting for the writer** — "Four propositions organize the argument" | Concrete actors ("the scheduler dispatches") are fine | Name the writer or the relation, or cut. |
| **Invented label** — "the deadline friction", "the trust gap" used as if established | Coinages look like any noun phrase | Use the plain description the label stands for. |
| **Colon reveal** — "The best part: it learns." | Colons are normal punctuation | State the point without the drumroll. |
| **Importance after a concession** — "Though small, it shaped the field" | Needs the source to check | Keep only the influence the source supports. |
| **Last line echoes the first** | Needs the whole piece | Cut the echo if the removal test passes. |
| **Restating the other person** — "You mentioned that…", "As you said…" in a reply | Fine when it cites a named source | Answer instead of restating. |

## Structural and formatting tells (judge the document, not the paragraph)

These live above the paragraph. Check them once per document, after the
paragraph loop. They are signals in clusters, never alone. Fix them only when
the format is yours to change: a README's headings are, a pasted email's are
not.

| Tell | What to look for | Subtractive fix |
|---|---|---|
| Bold-label bullets | Every item opens with "**Label:**" | Drop the labels, or turn the list into a sentence |
| Uniform list rhythm | Every list has exactly three or five items | Keep the items the content has |
| Title Case Headings | Headings capitalised like book titles | Sentence case |
| Emoji or arrow bullets | ✅ 🚀 → as list markers in prose documents | Plain markers |
| Rule between every section | `---` after each heading block | Remove; headings already separate |
| Recap section | A closing "Conclusion" or "Summary" restating the body | Delete it if the removal test passes |
| Opening roadmap | "In this post we'll cover X, Y and Z" before any content | Delete it; start with X |
| Payoff-promising title | "The one thing that changed how we ship" | Flag it; a new title is the author's call |
| Uniform paragraph shape | Every paragraph runs claim → support → takeaway | Cut the takeaways first |
| Repeated openers | Three sentences in a row start with the same subject | Merge or vary only where the meaning allows |
| Mixed quote styles | Curly and straight quotes in one text | Weak alone; note it, don't convict |

**The boundary, stated plainly:** the detector measures *surface tells*, never
*claim presence*. A green `--score` means "no surface slop", not "good writing".
Hollowness is invisible to it — which is exactly why the skill flags hollow spans
by judgment, never by regex, and never fabricates a claim to fill them.

---

## Cross-references

- `rubric.md` — turns these tells into `strong|moderate|weak|fail` bands.
- `guardrails.md` — the over-correction anti-patterns (the louder-slop costumes).
- `examples.md` — before→after pairs for the rewordable tells; flag cases for the
  hollow ones.
- `tests/corpus/*.jsonl` — at least one labeled sample per detectable type.
