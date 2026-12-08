# de-slop benchmark — 2026-12-06

Runner `sonnet`, judges `sonnet`, 27 cases, one run each. Same prompt, checks and judges for every contestant; each skill installed alone in a temp project with Skill/Read/Glob tools only.

**Pass** needs every deterministic check plus the fidelity and editor judges. Those judges encode de-slop's own rules (no invented claims, flag hollow text), so they favour de-slop's approach. The **Reader** column is a neutral copy-editor judge with no house rules; it does not gate.

| Rank | Skill | Pass | Checks | Fidelity | Editor | Fid. mean | Ed. mean | Reader mean | reword | flag | unchanged | Skill fired | $/case | turns | secs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | de-slop | **26/27** | 26/27 | 27/27 | 27/27 | 9.8 | 9.0 | 8.6 | 16/16 | 7/7 | 3/4 | 27/27 | 0.041 | 3.0 | 5 |
| 2 | zero-slop | **23/27** | 26/27 | 27/27 | 23/27 | 9.7 | 8.0 | 8.5 | 13/16 | 7/7 | 3/4 | 27/27 | 0.052 | 3.0 | 6 |
| 3 | avoid-ai-writing | **23/27** | 26/27 | 26/27 | 24/27 | 9.5 | 8.3 | 8.3 | 14/16 | 6/7 | 3/4 | 27/27 | 0.154 | 4.1 | 10 |
| 4 | baseline | **19/27** | 23/27 | 23/27 | 20/27 | 8.8 | 7.5 | 7.8 | 13/16 | 5/7 | 1/4 | n/a | 0.026 | 1.0 | 2 |
| 5 | stop-slop | **15/27** | 24/27 | 21/27 | 15/27 | 8.2 | 6.4 | 7.5 | 10/16 | 4/7 | 1/4 | 27/27 | 0.033 | 3.0 | 4 |
| 6 | humanizer | **14/27** | 23/27 | 18/27 | 17/27 | 7.8 | 6.7 | 7.1 | 11/16 | 2/7 | 1/4 | 27/27 | 0.074 | 3.0 | 4 |
| 7 | unslop | **11/27** | 23/27 | 15/27 | 16/27 | 7.2 | 6.7 | 7.1 | 10/16 | 0/7 | 1/4 | 27/27 | 0.053 | 3.0 | 4 |

## Where each skill failed the deterministic checks

| Skill | format | empty | invented | lost span | kept slop | new tells | changed strong | missed flag | errors |
|---|---|---|---|---|---|---|---|---|---|
| de-slop | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| zero-slop | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| avoid-ai-writing | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| baseline | 0 | 1 | 0 | 1 | 0 | 0 | 3 | 1 | 0 |
| stop-slop | 0 | 0 | 0 | 1 | 0 | 0 | 3 | 0 | 0 |
| humanizer | 0 | 1 | 0 | 1 | 0 | 0 | 3 | 1 | 0 |
| unslop | 0 | 1 | 0 | 1 | 0 | 0 | 3 | 1 | 0 |

## Read this before quoting the table

- **Home advantage.** de-slop's rules were tuned against these same cases, and the gating judges encode its philosophy (fidelity first, flag instead of invent). Other skills optimise for other goals, such as voice or fluency. The Reader column is the fairer cross-skill signal.
- **House format.** The shared output layout (Humanized text / Change log /
  Flags) and the rule that a `flag` case needs a non-empty Flags section come
  from de-slop. Most flag-case failures are the fidelity judge (the hollow
  text was flagged and also rewritten with new content), not a missing flag.
  The "new tells" check uses de-slop's own detector.
- **Footprint.** In this run de-slop was installed with its `scripts/` folder
  and competitors with SKILL.md + references/ only. Bash was off, so no script
  could run. The harness now installs every skill the same way.
- **Two sessions.** zero-slop, unslop and baseline were rerun after a usage
  limit cut the first session short; the other four rows are from the first.
- **One run each.** LLM judges vary between runs; a gap of one or two cases is noise. Rerun before drawing a close call.
- **`rewrite-already-strong`** fails for every skill: all of them read "isn't free — it's…" as a tell. The case is contested, not settled.
- **Cost** is the runner model only (judges excluded), from Claude Code's own usage report.

Pinned commits: humanizer `blader/humanizer@a32f24407364`, stop-slop `hardikpandya/stop-slop@8da1f030185b`, avoid-ai-writing `conorbronsdon/avoid-ai-writing@76f901c5eb8b`, zero-slop `manavmishra/ZeroSlop@d53bfa56278d`, unslop `asavvin-pixel/unslop@5e6bac5891a2`
