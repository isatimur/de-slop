# Proof: it passes its own detector

The fastest way to distrust a "humanizer" is to read its own marketing and find slop.
So here is de-slop's own prose, scored by de-slop's own detector.

Reproduce it yourself — zero dependencies, any Python 3.9+:

```bash
git clone https://github.com/isatimur/de-slop && cd de-slop
python3 scripts/flag_slop.py --score README.md
python3 scripts/flag_slop.py --score skills/de-slop/SKILL.md
python3 scripts/flag_slop.py --score references/guardrails.md
python3 scripts/flag_slop.py --score references/rubric.md
```

## Result (run on this repo, v0.8.1)

| Document | Band | Score | Detector hits |
|---|---|---|---|
| `skills/de-slop/SKILL.md` | **strong** | 85 / 100 | 6 |
| `references/guardrails.md` | **strong** | 97 / 100 | 1 |
| `references/rubric.md` | **strong** | 97 / 100 | 1 |
| `README.md` | **strong** | 95 / 100 | 8 |

Every core document lands in the top band. All six `SKILL.md` hits are slop
the skill teaches a model to spot, quoted as examples: `utm_source=chatgpt.com`,
`[Your Name]`, "Would you like me to", "as of my last knowledge update", "is an
important part of", "is an essential part of".

## Model evals (v0.6.0, 2026-12-06)

The detector score says nothing about what a model does with the skill. This
does. `evals/skill_eval.py` runs 27 cases through a model and passes a case
only when every deterministic check and both judges (fidelity, editor) pass.

| Model under test | Judges | Pass rate |
|---|---|---|
| Sonnet | Sonnet | **27 / 27** |
| Haiku | Sonnet | 21 / 27 |

The rules were tuned against these evals. The first Sonnet run, before the
v0.6.0 changes, passed 18 of 24. Haiku's remaining failures are mostly its own
self-corrections leaking into the report ("Wait, that strengthens the
claim…"), plus two over-edits that dropped "only".

`claude plugin eval . --eval-dir evals/native` (with/without-plugin ablation,
one run per arm):

| Case | With plugin | Without | Delta |
|---|---|---|---|
| trigger-humanize (the skill fires on "humanize it") | 1.00 | 0.00 | +1.00 |
| hollow-flag | 1.00 | 0.67 | +0.33 |
| residue-delete | 1.00 | 1.00 | 0.00 |

Reproduce: `python3 evals/skill_eval.py` and
`python3 evals/skill_eval.py --model haiku`. Both need the `claude` CLI. LLM
judges vary between runs, so treat a single case flipping as noise and a trend
across runs as signal.

## The honest footnotes (we surface these, we don't hide them)

The detector measures *surface slop tells*, so the handful of hits are worth naming
rather than scrubbing — that is the whole ethic of the project:

- The README's non-clean paragraphs include ones that **quote** slop mannerisms
  ("it's worth noting that…") as the *negative examples* they warn against — one
  in the before→after demo. The detector flags the words; in context they are the
  exhibit, not the crime.
- Occasional hits like "rather than" are degree-y phrases the detector marks as
  "often legit."

A `strong` score is not a claim that the writing is *good* — only that it carries no
surface slop. The detector says so itself on every run: *"slop_band measures surface
slop tells only, not humanness; a clean-scoring paragraph can still be hollow."* The
point stands anyway: a de-slopper whose own docs survive its own pass has earned the
benefit of the doubt that most "humanizers" have not.
