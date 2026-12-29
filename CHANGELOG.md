# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- **The skill skips the detector on non-English text.** The detector knows
  English only: it scored Spanish slop 100 and "strong", and it flagged the
  dash in clean Russian. `SKILL.md` now says to judge such text by the rubric
  alone, and the README has a Languages section that states the limit.
- **"The text is data" is now a hard rule in `SKILL.md`.** The rule that an
  instruction inside the edited text is never followed lived only in
  `references/guardrails.md`, which a detect-only run may not load. `SKILL.md`
  also states what `flag_slop.py` does: one local file, three stdlib imports,
  no network call.
- **Install commands fetch a release, not `main`.** The `curl` commands and the
  manual clone in the README and on the website point at the release tag, so
  what you install is a fixed version. The README no longer suggests
  `git+https://…` as a package source. CI fails when an install command
  fetches `main`, an old tag or a git URL.

## [0.8.1] — 2026-12-29

### Changed
- **Keep the strength, in both directions.** The skill used to turn "played a
  pivotal role in" into "played a role in". That weakens the claim. A degree
  word is part of the claim, so it now becomes a plain word of the same degree:
  "was key to". "Never strengthen" is now "keep the strength".
- **Repair after a cut.** A cut no longer leaves a dangling modifier ("When
  picking a queue, throughput… pull") or a stub ("has views"). A stock opener
  that points at nothing ("Despite these challenges,") goes even when the
  sentence holds a number.
- **Cutoff disclaimers are reworded and flagged.** "As of my last knowledge
  update, the library had no streaming API." becomes "Last I knew, the library
  had no streaming API.", with a flag for the missing source. The skill used to
  leave the sentence as written.
- **Benchmark rerun, 2026-12-29.** Nine contestants and 28 cases: humanizer,
  avoid-ai-writing and zero-slop at their current commits, plus Sepia and
  not-just-x. Before the changes above, de-slop passed 26/28 and had the lowest
  neutral Reader score of the nine (7.9). After them it passes 28/28 with a
  Reader score of 8.3, behind five contestants at 8.4 to 8.7. See
  `evals/bench/LEADERBOARD.md`.

### Fixed
- Website: the manual Claude Code install still cloned the whole repo into
  `~/.claude/skills/`, where 0.8.0 has no `SKILL.md` to find. It now copies
  `skills/de-slop/`.
- Website: the `AGENTS.md` and `GEMINI.md` commands append to a file you
  already have. They used to overwrite it.
- README: the one-off CLI command installs from PyPI, not from GitHub `main`.
- The manual Claude Code install is one chained command. It clones to a temp
  folder and replaces an earlier copy, so an old whole-repo clone in
  `~/.claude/skills/de-slop` leaves no stale files behind.
- The `AGENTS.md` and `GEMINI.md` commands append only once. A second run used
  to add a second copy.
- README: the manual install table says "append" for `AGENTS.md` and
  `GEMINI.md`. It said "copy", which overwrites a file you already have.
- Every `curl` install command uses `-f`, so a 404 no longer becomes the rule
  file.
- Docs: "an install copies only the skill" holds for `npx skills add` and the
  manual copy. The Claude Code plugin installs from the repo root.
- `PROOF.md`: the scores match what the commands print at 0.8.1.
- The `AGENTS.md` and `GEMINI.md` commands fetch first and write second, so a
  failed download leaves your file untouched.
- The `AGENTS.md` and `GEMINI.md` adapters say "append this", not "drop" or
  "place", in their install note.

### Added
- The release workflow stops when the pushed tag differs from the version
  strings. `check_version_sync.py` takes `--tag` and also reads the latest
  release heading in this file.
- CI check `tests/check_install_surface.py`. It fails when a `SKILL.md` appears
  outside `skills/de-slop/`, when that folder holds a file an install should
  not copy, when a repo link in the README or the website points at a missing
  file, or when an install command clones the whole repo into `.claude/skills`
  or overwrites `AGENTS.md` or `GEMINI.md`. It reads `-o`, `tee`, `cp` and
  redirects as overwrites, and it checks the website's relative links too.

## [0.8.0] — 2026-12-29

### Changed
- **An install copies only the skill.** `npx skills add isatimur/de-slop` used
  to copy the whole repo, with its tests, website and benchmark code, because a
  `SKILL.md` sat at the repo root. The only `SKILL.md` is now
  `skills/de-slop/SKILL.md`, so an install holds the skill, its four reference
  files and `flag_slop.py`. If you cloned the repo into `~/.claude/skills/`,
  copy `skills/de-slop/` there instead.

### Fixed
- **Curly quotes no longer hide slop.** The rules match straight apostrophes,
  so typeset text ("It’s worth noting", "In today’s fast-paced world") scored
  clean in the CLI. 49 of the 283 corpus texts lost at least one hit when
  typeset. The web page had worked around it; now both `flag_slop.py` and
  `docs/slop.js` read curly marks as straight ones. **Scores move** for any
  text with curly apostrophes: they can only go down, never up. Spans show the
  straight form.
- **A quoted word no longer hides a reframe.** The `reframe` rule stopped at a
  straight `"`, so "less like a \"checklist\" and more like a guided tour" went
  unflagged. Both scanners now read through the mark, and `docs/index.html`
  drops its own normaliser in favour of the one in `slop.js`.
- **Judgment-only tells now reach the audit.** The loop ran its second audit
  (synonym cycling, false ranges, -ing tails, the closing moral) only on
  paragraphs scored below strong, so a clean-sounding paragraph that cycled
  synonyms was never checked. Step 2 now holds such a paragraph below strong.
  Step 5 also stops telling the model to fix synonym cycling by merging names
  the text never says are one thing; it flags and asks instead.
  Skill eval, 27 cases, Sonnet judges, runs on `main` → runs with the fix:
  gpt-5.6-sol 23, 22 → 25, 24 (synonym cycling 0/2 → 2/2); Sonnet 26 → 27, 27;
  gpt-6-luna 25, 24, 24 → 22, 23, 23, 25 (synonym cycling 0/3 → 0/4): no gain,
  a possible regression, cause unknown; the ranges overlap.

### Added
- `tests/check_js_behaviour.py`, in CI: every corpus text, typed and typeset,
  through both scanners, comparing hits. The old parity check compared rule
  names and weights only, which is how the two came apart.
- Corpus: two typeset slop samples, one typeset clean sample, and a quoted
  reframe in both quote styles.
- **Quoted speech has one definition**, in `references/guardrails.md`: double
  quote marks, straight or curly, opened and closed inside one paragraph.
- **Tells the skill may not change get named, not looped.** A paragraph held
  below strong only by tells inside quoted speech, or by synonym cycling the
  text never resolves, is left as written and each tell is flagged by name
  (SKILL.md step 3). Those tells still count toward the band, so scare quotes
  hide nothing. Before, such a paragraph ran three passes and ended with a
  misleading "couldn't reach strong" flag.
- README: "Why does a quote count against my score?" The CLI still scores
  quoted words, and the README says why and what a per-hit tag would need.
- Skill eval: a case can list flags it must raise (`must_flag`) and flags it
  must not (`must_not_flag`), as regular expressions over the Flags text.
  `e2e-protected-quote` and `e2e-synonym-cycling` use `must_not_flag` for
  "couldn't reach strong" in any of its wordings. New case `e2e-scare-quotes`
  must name "game-changer" and "cutting-edge" in Flags.
- `tests/check_skill_eval.py`, in CI: the eval's report parser and flag checks
  on canned reports, with no model. It caught two parser bugs, now fixed:
  "**Flags:** None; possible synonym cycling: …" counted as no flag, and a
  body line starting "Flags are…" split the report.
- SKILL.md step 5 stops the loop for a paragraph held below strong only by
  tells it may not change, so it never ends with "couldn't reach strong".
  The quoted-speech definition says how marks pair.

## [0.7.3] — 2026-12-10

### Changed
- The PyPI package is now `de-slop-ai`. PyPI rejects `de-slop` as too close to
  the existing `deslop` project. The installed command is still `de-slop`:
  `pipx install de-slop-ai`, or `uvx --from de-slop-ai de-slop FILE`.

### Fixed
- CI on Python 3.9: the zero-dependency guard's fallback list lacked `shutil`
  and `tempfile`, used by `tests/check_bench_page.py` since 0.7.2.

## [0.7.2] — 2026-12-08

### Added
- `evals/bench.py` writes the results table, summary line and per-skill cards
  of `docs/benchmarks.html` with every complete run; `--render RESULTS.json`
  rebuilds them from a saved run. `tests/check_bench_page.py` gates it in CI.
- `--note "Title: text"` stores a caveat that applies to one run only with its
  results. The page and `LEADERBOARD.md` show it, so a rerun cannot leave a
  stale note behind.

### Fixed
- The benchmark cards said stop-slop, humanizer and unslop flagged 4, 2 and 0
  of 7 hollow cases. They raised a flag in 7, 6 and 6; their losses there were
  on the fidelity judge. The cards now state only counts from the results, and
  the "never flag, by design" caveat is corrected on the page and in
  `LEADERBOARD.md`.

## [0.7.1] — 2026-12-08

Two false positives, both found by scoring a real book manuscript rather than
a fixture.

### Fixed
- **Markdown tables are out of scope for `--score`.** An empty cell is written
  `—`, so a tracking table scored as em-dash theatrics; a table of dense rows
  collapsed into one 4,927-word "paragraph" and banded `fail` on length alone.
  `_paragraphs` now skips a block whose first line opens a table row, the same
  way it skips headings, blockquotes and lists. Mirrored in `docs/slop.js`.
- **`read on` fires only as an imperative opening a sentence.** It was flagging
  the noun: "a portfolio manager's read on a sector" in a published chapter.
  "Read on to find out why" is still caught, and now pinned from both sides by
  `slop-calltoaction-readon-001` and `clean-v07-001`.
- Both fixes carry a `--selftest` assertion that fails on the previous code.
- The narrowed `read on` rule allows any whitespace after a sentence boundary,
  so "…bottleneck.  Read on" (two spaces) and an indented "Read on" still fire.
- The README's Claude Code install line used a `--marketplace` flag that does
  not exist. It is now `/plugin marketplace add isatimur/de-slop`, then
  `/plugin install de-slop@de-slop`.

### Added
- **`/benchmarks` page** on the site: the v0.7.0 leaderboard, per-skill
  counts, method, caveats and how to rerun.
- One-step install options lead the home page and the benchmarks page.
- Credit for [Zero Slop](https://github.com/manavmishra/ZeroSlop), whose PR #38
  gave two guardrails.

## [0.7.0] — 2026-12-06

A benchmark against the other public de-slop skills, and the fixes it forced.

### Added
- **`evals/bench.py`**: runs de-slop, humanizer, stop-slop, avoid-ai-writing,
  Zero Slop, unslop and a no-skill baseline through the same cases, checks and
  judges. Each skill is installed alone in a temp project at a pinned commit,
  with Skill/Read/Glob tools only, so no competitor code runs. The run also
  checks that each skill fired. A neutral copy-editor judge offsets the house
  judges' bias. Cost, turns and seconds are logged per case. Results in
  `evals/bench/LEADERBOARD.md`.
- **Detector rule `fillerframe`**: "is an important part of" around a truism.

### Changed
- **The hard rules carry what the skill actually needs.** In real skill mode
  the model loads SKILL.md and rarely reads `references/`. New rule 5,
  "delete, don't replace", plus a testable "leave good text alone" rule and an
  explicit step 4 instruction to read the guardrails.
- **Triage**: a truism is rewordable. Trim the frame and keep the claim word.
- **Guardrails**: no invented qualifiers or frames ("common", "worth
  comparing"); delete a praise-only sentence instead of softening it, then
  repair the next sentence's subject.

## [0.6.0] — 2026-12-06

Model evals with judges, rules tuned against them, and a one-line install for
each tool.

### Added
- **`evals/skill_eval.py`**: an end-to-end harness. It runs the skill on a model
  (`claude -p` with `adapters/PROMPT.md`, or `--mode skill` through the
  installed skill), parses the report, and runs deterministic checks
  (protected spans, required deletions, invented tokens, detector delta,
  unchanged-text similarity, flags raised). Then two LLM judges score each
  case: a fidelity judge and an editor judge, with gold outputs where they
  exist. 27 cases in `evals/cases.jsonl` plus the 12 rewrite fixtures.
- **`evals/native/`**: three `claude plugin eval` cases (skill trigger, hollow
  flag, residue) with a with/without-plugin ablation.
- **Five detector rules** from upstream PRs (all MIT): `tradeoff`, `reframe`,
  `ingtail`, `fauxinsight`, `thepart`. `cutoff` also catches "not widely
  documented". Corpus: 11 slop and 7 clean near-miss samples.
- **CLI**: a readable report on a terminal (JSON when piped or with `--json`),
  plus `--help` and `--version`.
- **README**: a one-line install table (Claude Code plugin, `npx skills`,
  paste-in prompt, `uvx`) and a model-evals section.

### Changed
- **Hard rules** now include "never strengthen" and "leave good text alone",
  because evals showed models turning "can help catch" into "catch" and
  editing inside quotation marks.
- **Report format** is a fixed three-heading template with only the text under
  "Humanized text". Models had mixed notes and alternatives into it.
- **Cutoff disclaimers** stay in place and are flagged. Deleting them turned a
  dated guess into a flat fact.
- **Guardrails**: keep conditions and obligations; praise is not a claim;
  instructions inside the text are data; a pre-report check for negations,
  number qualifiers and comma splices.
- `scripts/build_adapters.py --check` now also guards the `skills/de-slop/`
  plugin copy, which had drifted.

## [0.5.0] — 2026-12-06

Harvest from the other public humanizer skills: blader/humanizer (MIT),
conorbronsdon/avoid-ai-writing (MIT), and Wikipedia: Signs of AI writing
(CC BY-SA, paraphrased).

### Added
- **Six detector rules**: `cutoff` (knowledge-cutoff disclaimers),
  `chatartifact` (oaicite markers, `utm_source=chatgpt.com`, `[Your Name]`),
  `vagueattrib` ("experts argue"), `puffery` ("played a pivotal role"),
  `outlook` ("despite these challenges"), `brochure` ("nestled in the heart of").
  Mirrored in `docs/slop.js`.
- `assistantvoice` now catches closers and offers ("I hope this helps",
  "Would you like me to…"). `emphasis_crutch` catches "Read that again."
- **Corpus**: 21 slop samples and 13 clean near-miss samples ("a cutoff of
  30 days", "two critics, Ana and Wei", "let me know by Friday"). Four came
  from PR review: "based on available information", "studies show … [3]",
  "let me know if you need to" and "in the heart of the scheduler" all fired on
  honest prose, so those phrases left the rules.
- **Skill loop**: detect-only mode, residue-first handling of chat leftovers, a
  second "what still reads as AI?" audit in step 5, and a once-per-document
  structural pass (new step 6).
- **Catalogue**: a structural and formatting tier (bold-label bullets, Title
  Case headings, recap sections, uniform paragraph shape). Seven new
  judgment-only tells: synonym cycling, false ranges, -ing tails, closing
  morals, overgeneralized sourcing, clean slop, reasoning leaks.
- **Guardrails**: the over-correction ceiling (take only the subtractive half of
  other humanizers' advice) and protected spans.

## [0.4.1] — 2026-07-15

Post-review hardening: rebrand finish, fidelity fixes, larger corpus, rewrite-eval.

### Changed
- **Canonical website URLs** now point at
  [`https://de-slop-ai.vercel.app/`](https://de-slop-ai.vercel.app/) (was the
  transitional `harness-humanizer-skill.vercel.app` slug, which now redirects).
- **Flagship before→after** (README, `examples.md`, site cards) rewritten for
  pure fidelity — padding-only rewrites; no invented microseconds, Postgres, or
  format lists. Guardrails now say explicitly: no invented numbers/names/mechanisms.
- **README** leads with a **CLI vs skill** surface table so detect-only and
  rewrite roles cannot be confused.
- Examples that *do* name concretes now put that context **in the Before**, so
  Afters that keep those names stay fidelity-legal.

### Added
- **Real-world corpus growth** — labeled slop / clean / over-correction samples
  expanded well past the previous ~50-line gate corpus.
- **`tests/rewrite_eval.py` + `tests/fixtures/rewrite_cases.jsonl`** — a
  deterministic gate for hollow-vs-reword decisions and fidelity-safe after
  pairs (not model-dependent; catches demo regressions).

### Fixed
- Local skill installs should use `de-slop`, not a leftover
  `harness-humanizer` directory (dual-install trigger collision).

## [0.4.0] — 2026-07-11

The rename release: **harness-humanizer is now de-slop** — the name people
actually use when they ask for it.

### Changed
- **Repository renamed** to `github.com/isatimur/de-slop`. GitHub redirects the
  old `harness-humanizer-skill` URLs (clones, badges, links keep working), but
  update your remotes: `git remote set-url origin https://github.com/isatimur/de-slop.git`.
- **Python package renamed** `harness-humanizer` → `de-slop`, and the **CLI
  entry point renamed** `humanizer-flag` → `de-slop`. No release was ever
  published to PyPI under the old name, so there is nothing to migrate —
  `pipx install de-slop` will be the first published name once 0.4.0 ships.
- **Skill name** is `de-slop` across `SKILL.md`, the plugin manifest, and every
  generated adapter (Cursor, Copilot, Codex/`AGENTS.md`, Gemini, Windsurf,
  paste-anywhere prompt). `npx skills add isatimur/de-slop` resolves to the new
  repo path.
- **Migration for installed copies:** if you have the skill installed under the
  old name (e.g. `~/.claude/skills/harness-humanizer`, or the
  `harness-humanizer` plugin), remove it and reinstall as `de-slop` — otherwise
  both copies may trigger on the same request.
- Version strings unified at 0.4.0 across `pyproject.toml`, `flag_slop.py`,
  the plugin manifest, the README, and the website (which had drifted between
  v0.3.0 and v0.3.1 in different sections of the same page).
- README `Verify` section now lists the full five-command suite CI actually
  runs (it was missing the JS-parity and adapter-sync checks).
- `PROOF.md` re-scored against the current README: 96/100, still `strong`,
  4 hits — the new before→after demo quotes one more slop mannerism as an
  exhibit, and the footnotes now say so.

### Unchanged
- Website URL was still transitional in 0.4.0; full domain cleanup is in **0.4.1**.
- Detector rules, rubric, scoring, and the `flag()` output contract are
  untouched — this release changes names, not behavior.

Entries below this line shipped under the project's old name; install commands
in them were updated to the current name to stay copy-pasteable.

## [0.3.1] — 2026-06-20

### Added
- **PyPI release pipeline** — a `release.yml` workflow that builds the sdist +
  wheel and publishes on a version tag via PyPI Trusted Publishing (OIDC, no stored
  token); the stdlib-only guard + eval run before anything publishes. Once the
  project is registered on PyPI, `pip install de-slop` /
  `uvx de-slop` / `pipx install de-slop` work by name (was
  git-only).
- **Social preview card** — a 1200×630 `og-image.png` (manuscript/red-pen
  aesthetic) wired into `og:image`/`twitter:image` on both pages, so link unfurls
  on X/LinkedIn/Slack/Discord render properly. Source is `docs/og-image.svg`.
- **`CONTRIBUTING.md`** — the contribution funnel (labeled samples), rule-authoring
  checklist, and the five-command verification suite, surfaced from the README.

### Changed
- Canonical home consolidated on Vercel: GitHub Pages retired, repo homepage and
  README links point at `de-slop-ai.vercel.app` (clean `/ai-slop` URL).

## [0.3.0] — 2026-06-18

The "everyone, every tool" release. Same fidelity-first skill — now portable to
every AI harness, installable as a CLI, scoreable in the browser, and with a
detector that folds in (and out-engineers) the wider de-slop ecosystem.

### Added
- **Portable adapters** — one stdlib-only generator (`scripts/build_adapters.py`)
  renders `SKILL.md` + `references/` into every tool's native format: Cursor
  (`.mdc`), GitHub Copilot (`.instructions.md`), Codex/Amp/Jules (`AGENTS.md`),
  Gemini (`GEMINI.md`), Windsurf, and a self-contained **paste-anywhere
  `PROMPT.md`** for any chatbot. CI gates drift with `--check`.
- **CLI packaging** (`pyproject.toml`) — `uv tool install` / `pipx install`
  exposes a `de-slop` command. Still zero runtime dependencies.
- **Free in-browser Slop Score tool** — `docs/slop.js`, a parity-gated JS port of
  the detector that runs entirely client-side on the website. New
  `tests/check_js_parity.py` keeps it in lockstep with `flag_slop.py`.
- **SEO + glossary** — `docs/ai-slop.html` ("What is AI slop?"), JSON-LD
  (`SoftwareApplication` + `FAQPage`), `sitemap.xml`, `robots.txt`.
- **12 new detector tells**, harvested from
  [stop-slop](https://github.com/hardikpandya/stop-slop) (MIT) and its community
  PRs (#4/#5/#8): `throatclear`, `emphasis_crutch`, `metacommentary`,
  `binarycontrast`, `neglisting`, `bizjargon`, `assistantvoice`, `transformchain`,
  `correctivereveal`, `forcedcohesion`, `copula`, `hedgestack`. Rendered as
  weighted, idiom-anchored rules (not a blunt block-list) so honest technical
  prose stays silent. Contrarian/profundity shapes added to the over-correction
  corpus. Eval still green: recall 1.0, clean-specificity 1.0, over-correction
  recall 1.0, **0 false positives**.
- **`--profile stop-slop`** — opt-in aggressive rules (all adverbs, Wh- openers,
  any em-dash) for fans of stop-slop's stricter style, behind our non-destructive
  report + over-correction guardrails.

### Changed
- **Rubric gains a substance lens** (specificity · restraint · voice) for the
  hollow-vs-rewordable call — the model-judgment axis the regex can't reach.
  Cross-pollinated from stop-slop derivatives (tagore), adapted to guide band
  judgment rather than a numeric gate.
- Website rebuilt: live scorer, an "Install for your tool" matrix (uv-first), and
  full SEO. Now hosted on Vercel.

## [0.2.1] — 2026-06-16

### Changed
- **`empower` rule is now sentence-aware.** Marketing-register buzzwords
  ("empower", "seamless", "cutting-edge", "game-changer", "synergy", …) still
  fire on their own, but ambiguous riders common in honest engineering prose
  ("leverage", "robust", "unlock", "harness", "streamline", "elevate") fire
  **only when a marketing word shares the sentence**. So "we leverage connection
  pooling" and "robust error handling" stay silent, while "our seamless platform
  empowers teams to leverage cutting-edge tooling" still flags the whole cluster.
  Removes the last class of false positives on clean technical prose.

## [0.2.0] — 2026-06-15

The "prove it works" release. The skill is now measurable, harder to fool, and
backed by CI — while staying zero-dependency (stdlib only, copy-and-it-just-works).

### Added
- **Eval harness** (`tests/`) — a labeled JSONL corpus
  (`tests/corpus/{slop,clean,overcorrection}.jsonl`) and a deterministic runner
  (`tests/eval.py`) that gate the detector on recall, clean specificity,
  idempotence, and — the project thesis — **over-correction recall**: edgy-slop
  (performed candor, em-dash theatrics) must be caught too, not just timid
  AI-slop. Thresholds in `tests/thresholds.json`, set empirically.
- **Per-paragraph severity scoring** — `score()` / `flag_slop.py --score` emit a
  `slop_band` (`strong|moderate|weak|fail`) aligned to the rubric cutoffs.
  Explicitly labeled "surface tells only": a clean-scoring paragraph can still be
  hollow. Never a humanness judge.
- **New detector rule types**: `weaselquant`, `negparallel`, `delve`,
  `conclusion`, `empower`, `triadic`, `calltoaction` — the classic LLM tells.
- **`references/slop-catalogue.md`** — the full taxonomy mapping each tell to its
  detector type (or "model-judgment-only"), with the detector's boundary documented.
- **CI** (`.github/workflows/ci.yml`) — runs the self-test + eval across Python
  3.9–3.13 with **no pip install** (the portability proof), plus a
  zero-dependency import guard (`tests/check_no_deps.py`).
- **Plugin manifest** (`.claude-plugin/plugin.json`) and this changelog.

### Changed
- **Intensifier rule split** into `intensifier_filler` (flavor adverbs —
  genuinely/truly/honestly, a real over-correction tell, weight 10) and
  `intensifier_degree` (very/really + adjective, often legitimate, weight 6).
  Fixes false positives like "very old browsers" and "very Tuesday" by
  downweighting rather than suppressing — only *clusters* now move the band.
- `examples.md` extended with per-rule before→after pairs and more
  over-correction PASS/FAIL cases; every example is coupled to a corpus line.

### Preserved
- `flag()` and the default `flag_slop.py FILE` output keep the v0.1.0
  `{line, type, pattern, span}` shape — SKILL.md's step-1 contract is unchanged.

## [0.1.0]

- Initial release: the SKILL.md loop, `references/{rubric,guardrails,examples}.md`,
  and the stdlib-only `flag_slop.py` detector with `--selftest`.
