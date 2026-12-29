# de-slop

**The de-slopper that won't fake a voice — and [passes its own detector](PROOF.md).**

[![CI](https://github.com/isatimur/de-slop/actions/workflows/ci.yml/badge.svg)](https://github.com/isatimur/de-slop/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9–3.13](https://img.shields.io/badge/python-3.9%E2%80%933.13-blue.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-success.svg)](tests/check_no_deps.py)
[![Star on GitHub](https://img.shields.io/github/stars/isatimur/de-slop?style=social)](https://github.com/isatimur/de-slop/stargazers)

**Version 0.8.1** · stdlib-only, zero-dependency · [Website + free slop scorer](https://de-slop-ai.vercel.app/) · [What is AI slop?](https://de-slop-ai.vercel.app/ai-slop) · [Changelog](CHANGELOG.md) · MIT

![A red cat says "I'm editing" and swats the filler off a sentence: "It's worth noting that, in many cases, caching can often lead to significant improvements in performance for a wide variety of applications" becomes "Caching improves performance for many applications", and the de-slop score goes from 53 to 100](docs/demo.gif)

Waffles, the editor. The sentence is the example below, and both scores come from the detector.

## Two surfaces (read this first)

| Surface | What it does | What it does **not** do |
|---|---|---|
| **CLI / in-browser flagger** (`de-slop`, `flag_slop.py`, site scorer) | Detects surface slop *candidates*; optional `--score` bands | Does **not** rewrite prose |
| **Skill / adapters / paste `PROMPT.md`** | Full loop: judge → triage → rewrite or flag hollow → report | Silent overwrite without your approval |

Install the skill when you want rewrites. Use the CLI when you want a fast, offline, deterministic detector. They share the same tell taxonomy; only the skill does the model-side judgment.

## Install

Pick the line for your tool. Each one is a single step.

| You use | Run |
|---|---|
| **Claude Code** (plugin, auto-updates) | `/plugin marketplace add isatimur/de-slop`, then `/plugin install de-slop@de-slop` |
| **Any agent** (Claude Code, Cursor, Copilot, Gemini, Codex, 60+ more) | `npx skills add isatimur/de-slop` |
| **Any chatbot**, no install | paste [`adapters/PROMPT.md`](adapters/PROMPT.md), then your text |
| **Terminal** detector, no model | `uvx --from de-slop-ai de-slop draft.md` |

Then say *"humanize this"*, *"de-slop this"*, or *"this reads like ChatGPT"*.
You get the same three-part report every time: **Humanized text**, **Change
log**, **Flags**. Nothing is overwritten until you accept it.

## See it work

**Before** — the single most common AI tell: hedging that smothers a real claim.

> It's worth noting that, in many cases, caching can often lead to significant
> improvements in performance for a wide variety of applications.

**After** — same claim, stated outright. Padding deleted. No invented mechanism.

> Caching improves performance for many applications.

The hedging is gone ("it's worth noting", "in many cases", "often", "significant",
"a wide variety"); the original claim stays. Meaning preserved, voice not faked,
no new statistics — that's the whole bar. [More before→after pairs →](references/examples.md)

> ⭐ **If this saves you from one more "it's worth noting that…" paragraph, star the repo** — it's how other people find the skill.

A skill that turns AI-slop prose into writing that survives a hostile editor's red
pen — **without** swapping one kind of slop for another. Portable to **every AI
tool**: Claude Code, Cursor, GitHub Copilot, Codex (`AGENTS.md`), Gemini,
Windsurf, or any chatbot via a paste-anywhere prompt — all generated from one
source.

It detects the tells of machine-flavored writing (empty hedging, listicle stems,
smooth transitions that hide the absence of a claim, generic filler), rewrites the
fixable parts toward a real point of view, self-scores against an embedded rubric,
and iterates to a bar. It **reports rather than overwrites**, and it **flags hollow
spans instead of inventing claims** to fill them.

## What makes it different

Most "humanizer" tools trade AI-slop for a louder slop — forced hot takes,
em-dash theatrics, fake first-person, "let's be honest…" mannerisms. This skill
treats that as a failure, not a fix. Two hard rules:

1. **Fidelity over flair** — preserve the original meaning and claims exactly;
   only subtract hedging and sharpen what's already there.
2. **Flag hollow spans, don't fabricate** — prose that's weak because it has no
   point to make can't be reworded into having one. Those get flagged, not faked.

## The loop

1. **Pre-flag** — a deterministic regex pass (`scripts/flag_slop.py`) cheaply
   surfaces obvious slop as *candidates*.
2. **Judge** — score each paragraph against the embedded humanness rubric
   (`strong | moderate | weak | fail`).
3. **Triage** — below-strong paragraphs are *rewordable* (real claim, buried) or
   *hollow* (no claim) — the central judgment call.
4. **Rewrite** the rewordable ones under strict fidelity guardrails.
5. **Self-score & iterate** — bar = strong, cap = 3 passes; keep the best and flag
   anything that can't reach the bar.
6. **Report** — humanized text + a per-paragraph change log + flags. The human
   decides what to accept.

Properties: **fail-honest** (hollow/capped spans always surfaced), **idempotent**
(already-strong prose returned unchanged), **non-destructive** (report, not
in-place edit).

## Install — one command, 60+ agents

```bash
npx skills add isatimur/de-slop
```

That's it. The [`skills` CLI](https://github.com/vercel-labs/skills) installs this
skill into **whatever coding agents you have** — Claude Code, Cursor, GitHub Copilot,
Gemini CLI, Codex, Cline, Windsurf, OpenCode, Zed, Warp, Continue, Goose, Kilo, Roo,
Qwen, Droid, and [60+ more](https://www.skills.sh/) — each to its own path, from one
source `SKILL.md`. Then invoke with *"humanize this"*, *"de-slop this"*, *"make this
sound less like AI"*, or *"this reads like ChatGPT"*.

### Manual install (no CLI / fallback)

Prefer to drop in a file yourself? Each adapter is generated from the same `SKILL.md`:

| Tool | Install |
|---|---|
| **Claude Code** | copy [`skills/de-slop/`](skills/de-slop) → `~/.claude/skills/` |
| **Cursor** | copy [`adapters/cursor/de-slop.mdc`](adapters/cursor/de-slop.mdc) → `.cursor/rules/` |
| **GitHub Copilot** | copy [`adapters/copilot/…instructions.md`](adapters/copilot/de-slop.instructions.md) → `.github/instructions/` |
| **Codex / Amp / Jules / Pi / etc.** | append [`adapters/AGENTS.md`](adapters/AGENTS.md) to `AGENTS.md` at the repo root |
| **Gemini CLI** | append [`adapters/gemini/GEMINI.md`](adapters/gemini/GEMINI.md) to `GEMINI.md` at the repo root or in `~/.gemini/` |
| **Windsurf** | copy [`adapters/windsurf/de-slop.md`](adapters/windsurf/de-slop.md) → `.windsurf/rules/` |
| **Any chatbot** | paste [`adapters/PROMPT.md`](adapters/PROMPT.md) into ChatGPT/Claude/Gemini |

```bash
# Claude Code — replaces any earlier copy in ~/.claude/skills/de-slop
tmp="$(mktemp -d)" && git clone -q -c advice.detachedHead=false --depth 1 \
  --branch v0.8.1 https://github.com/isatimur/de-slop "$tmp/de-slop" \
  && mkdir -p ~/.claude/skills && rm -rf ~/.claude/skills/de-slop \
  && cp -R "$tmp/de-slop/skills/de-slop" ~/.claude/skills/

# Cursor (example) — fetch just the adapter
mkdir -p .cursor/rules && curl -fsS -o .cursor/rules/de-slop.mdc \
  https://raw.githubusercontent.com/isatimur/de-slop/v0.8.1/adapters/cursor/de-slop.mdc

# Codex and other AGENTS.md tools — appends once, keeps what you have
grep -qs build_adapters.py AGENTS.md || { new="$(curl -fsS \
  https://raw.githubusercontent.com/isatimur/de-slop/v0.8.1/adapters/AGENTS.md)" \
  && printf '\n%s\n' "$new" >> AGENTS.md; }
```

Editing the rules? Change `skills/de-slop/SKILL.md` / `references/` and run
`python3 scripts/build_adapters.py` to regenerate every adapter (CI enforces sync).

## CLI: the deterministic flagger

Run the zero-dependency pre-flagger anywhere. It is on PyPI as
[`de-slop-ai`](https://pypi.org/project/de-slop-ai/) (PyPI already has `deslop`);
the command is `de-slop`. **`uv` is the recommended installer**:

```bash
# one-off, no install
uvx --from de-slop-ai de-slop yourfile.md --score

# install as a tool
uv tool install de-slop-ai          # or: pipx install de-slop-ai
de-slop yourfile.md                 # flagged tells, one per line
de-slop yourfile.md --score         # per-paragraph slop_band
de-slop yourfile.md --profile stop-slop   # aggressive opt-in rules
pbpaste | de-slop --score           # stdin works too
```

On a terminal you get a readable report. Piped or with `--json`, you get JSON
for scripts.

Every command above installs a released version: the PyPI package, or files
at the release tag. Or score text with no install at all in the
**[free in-browser tool](https://de-slop-ai.vercel.app/#tool)**.

### Why does a quote count against my score?

The CLI scores every word, including words inside quote marks. If you quote a
speaker who says "really tricky", that hit counts. The skill counts it too,
but it never rewrites quoted speech. It names the tell in its Flags instead, so
you can see which slop is the speaker's (see `references/guardrails.md`).

The CLI does not drop quoted words from the score, for two reasons. Quote marks
do not prove anyone said the words: scare quotes around "seamless" are the
writer's own. And on the quote-heavy prose we measured, masking every quoted
word changed no paragraph's band.

A per-hit `in_quotes` tag is the useful form, and it is not built yet. Two
things come first: hits must record their position in the line, and the CLI
must apply the quoted-speech definition from `references/guardrails.md`.
Open an issue if you need it.

## Languages

The detector and its corpus are English only. Do not trust its score on other
languages: it scores Spanish slop as clean, and it reads the normal Russian or
Spanish dash as a tell. The skill itself still works there. It skips the
detector, judges by the rubric, and keeps every fidelity rule, but no test
measures that yet. Spanish comes first
([#33](https://github.com/isatimur/de-slop/issues/33)). A language joins the
detector when it has a native reviewer and its own clean corpus.

## Layout

```
skills/de-slop/          # all that `npx skills add` or a manual copy installs
  SKILL.md               # invocation surface: triggers + the loop (canonical source)
  references/, scripts/  # GENERATED copies of the reference files and flag_slop.py
references/
  rubric.md              # the 4 bands, slop indicators, two tests, triage, substance lens
  guardrails.md          # fidelity rules + over-correction anti-pattern catalogue
  examples.md            # before→after pairs; flag-don't-fabricate; PASS/FAIL cases
  slop-catalogue.md      # full taxonomy: each tell → its detector type (or none)
scripts/
  flag_slop.py           # stdlib-only regex pre-pass → JSON; --selftest, --score, --profile
  build_adapters.py      # renders SKILL.md + references/ → every tool's format; --check
adapters/                # GENERATED — one per tool (cursor, copilot, AGENTS.md, …) + PROMPT.md
pyproject.toml           # packages flag_slop.py as the `de-slop` CLI (uv/pipx)
docs/                    # the website (Vercel): landing page, glossary, slop.js scorer
tests/                   # dev-only; omittable from a runtime install
  corpus/*.jsonl         # labeled slop / clean / over-correction samples
  eval.py                # deterministic detector gate (recall, specificity, …)
  rewrite_eval.py        # fidelity rewrite-contract fixtures
  check_js_parity.py     # docs/slop.js must match flag_slop.py's rule inventory
  thresholds.json        # pass/fail gates
evals/                   # model evals (on demand, need the claude CLI)
  skill_eval.py          # runner + deterministic checks + fidelity/editor judges
  cases.jsonl            # end-to-end cases (residue, cutoff, protected spans, …)
  native/                # `claude plugin eval` cases: trigger, hollow flag, residue
  bench.py               # same harness, five competitor skills + a no-skill baseline
  bench/LEADERBOARD.md   # latest benchmark table
.github/workflows/ci.yml # self-test + eval + rewrite-contract + adapter-sync + parity, Python 3.9–3.13, no pip
```

The runtime skill is `skills/de-slop/` (or a single adapter from `adapters/`).
Everything else is development or distribution assets. `npx skills add` and the
manual copy leave it out. The Claude Code plugin installs from the repo root.

## Detector & the ecosystem

The detector's taxonomy folds in and extends
[stop-slop](https://github.com/hardikpandya/stop-slop) (MIT) and its community
PRs — rendered as *weighted, idiom-anchored* rules rather than a flat block-list,
so honest technical prose stays silent. The design bet differs: where banned-list
tools *prescribe* a replacement style (be punchy, drop em-dashes, go
second-person), this skill treats those prescriptions as **over-correction** —
louder slop in a different costume — and guards against them.

Later rules and guardrails come from
[humanizer](https://github.com/blader/humanizer),
[avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing) and
[Zero Slop](https://github.com/manavmishra/ZeroSlop) (all MIT). Credit and the
full rationale live in [`references/slop-catalogue.md`](references/slop-catalogue.md).

## Verify

```bash
python3 scripts/flag_slop.py --selftest    # detector smoke test
python3 tests/eval.py                      # full detector eval against the corpus
python3 tests/rewrite_eval.py              # fidelity rewrite-contract fixtures
python3 tests/check_no_deps.py             # confirm it's still stdlib-only
python3 tests/check_js_parity.py           # docs/slop.js mirrors the Python rule set
python3 scripts/build_adapters.py --check  # adapters + plugin copy in sync with source
```

CI runs these on Python 3.9–3.13, no `pip install` step anywhere.

### Model evals (judges)

The gates above prove the detector and the fixtures. These prove what a model
does when it follows the skill. They need the `claude` CLI and cost tokens, so
they run on demand, not in CI.

```bash
python3 evals/skill_eval.py                 # 24 cases, runner + 2 judges on sonnet
python3 evals/skill_eval.py --model haiku   # stress test: a small model must cope too
python3 evals/skill_eval.py --mode skill    # through the installed skill, tools on
claude plugin eval . --eval-dir evals/native   # native: skill trigger + with/without-plugin delta
```

`skill_eval.py` runs each case, parses the three-part report, and runs
deterministic checks: protected spans survive, slop is gone, no invented tokens,
no new detector hits, strong text unchanged. A **fidelity judge** then checks
that no claim was added or lost, and an **editor judge** checks the decision,
leftover tells and over-correction. A case passes only when every check and both
judges pass. Scores per release are in [`PROOF.md`](PROOF.md).

### Benchmark against other de-slop skills

```bash
python3 evals/bench.py        # de-slop vs humanizer, stop-slop, avoid-ai-writing, Zero Slop, unslop, no skill
python3 evals/bench.py --render evals/bench/results/<run>.json   # rebuild the site page, no model calls
python3 evals/bench.py --note "Two sessions: …"   # a caveat for this run only, kept with its results
```

A complete run writes `evals/bench/LEADERBOARD.md` and the generated parts of
[`docs/benchmarks.html`](https://de-slop-ai.vercel.app/benchmarks) together, so
the two cannot drift.

Each skill is downloaded at a pinned commit and installed alone in a temp
project. Every skill gets the same prompt, cases, checks and judges, with only
the Skill, Read and Glob tools, so no competitor code runs. A neutral
copy-editor judge with no house rules scores every output too, because the
fidelity and editor judges encode de-slop's own rules. The table also logs
whether the skill fired, cost per case, turns and seconds. Results:
[`evals/bench/LEADERBOARD.md`](evals/bench/LEADERBOARD.md).

The detector also emits a per-paragraph **slop score** with
`python3 scripts/flag_slop.py --score <file>`. That score measures *surface slop
tells only* — it is **not** a humanness judge. A paragraph with no slop words can
still be hollow (no claim) and fail the rubric; only a reader or the model loop
can catch that. A green eval means the candidate-surfacer behaves, never "the
writing is good."

## Origin

The rubric is adapted from the **humanness** judge in
[book-mash](https://github.com/isatimur), the multi-judge quality engine behind
[*From Copilot to Colleague*](https://fromcopilottocolleague.com/). This skill is
the inverse of that judge: where the judge *measures* slop, this *removes* it.

## More skills from the same author

Each one turns a sentence into something you can print. All are free and MIT.

- [comic-md](https://github.com/isatimur/comic-md): a lettered comic page.
- [floorplan-md](https://github.com/isatimur/floorplan-md): a scaled floor plan.
- [quiz-md](https://github.com/isatimur/quiz-md): a pub-quiz pack with answer sheets and a scoreboard.

## Contributing

The highest-value contribution is a labeled sample: prose the skill got wrong, as
the one line that proves it. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the funnel
(wrong-silence → `slop.jsonl`, false-positive → `clean.jsonl`, over-correction →
`overcorrection.jsonl`), the rule-authoring checklist, and the verification suite.
The skill stays stdlib-only — CI enforces it.

## License

MIT © Timur Isachenko
