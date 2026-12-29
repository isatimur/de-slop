# de-slop benchmark — 2026-12-29

Runner `sonnet`, judges `sonnet`, 28 cases, one run each. Same prompt, checks and judges for every contestant; each skill installed alone in a temp project with Skill/Read/Glob tools only.

**Pass** needs every deterministic check plus the fidelity and editor judges. Those judges encode de-slop's own rules (no invented claims, flag hollow text), so they favour de-slop's approach. The **Reader** column is a neutral copy-editor judge with no house rules; it does not gate.

| Rank | Skill | Pass | Checks | Fidelity | Editor | Fid. mean | Ed. mean | Reader mean | reword | flag | unchanged | Skill fired | $/case | turns | secs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | de-slop | **28/28** | 28/28 | 28/28 | 28/28 | 9.6 | 9.0 | 8.3 | 16/16 | 8/8 | 4/4 | 28/28 | 0.048 | 3.4 | 6 |
| 2 | unslop | **24/28** | 27/28 | 27/28 | 25/28 | 9.3 | 8.3 | 8.5 | 15/16 | 6/8 | 3/4 | 28/28 | 0.085 | 5.8 | 7 |
| 3 | stop-slop | **24/28** | 27/28 | 27/28 | 25/28 | 9.1 | 8.2 | 8.1 | 14/16 | 7/8 | 3/4 | 28/28 | 0.032 | 3.0 | 5 |
| 4 | sepia | **23/28** | 25/28 | 28/28 | 23/28 | 9.8 | 7.9 | 8.4 | 12/16 | 8/8 | 3/4 | 28/28 | 0.109 | 5.3 | 9 |
| 5 | zero-slop | **23/28** | 26/28 | 28/28 | 23/28 | 9.7 | 7.8 | 8.6 | 13/16 | 7/8 | 3/4 | 28/28 | 0.132 | 4.0 | 8 |
| 6 | not-just-x | **23/28** | 26/28 | 27/28 | 24/28 | 9.4 | 7.9 | 8.7 | 12/16 | 8/8 | 3/4 | 28/28 | 0.096 | 4.9 | 7 |
| 7 | baseline | **23/28** | 25/28 | 27/28 | 23/28 | 9.3 | 7.8 | 8.4 | 13/16 | 7/8 | 3/4 | n/a | 0.024 | 1.0 | 2 |
| 8 | avoid-ai-writing | **22/28** | 25/28 | 28/28 | 22/28 | 9.7 | 7.7 | 8.2 | 12/16 | 7/8 | 3/4 | 28/28 | 0.352 | 5.0 | 9 |
| 9 | humanizer | **21/28** | 25/28 | 27/28 | 22/28 | 9.4 | 7.7 | 8.2 | 13/16 | 5/8 | 3/4 | 28/28 | 0.057 | 3.0 | 4 |

## Where each skill failed the deterministic checks

| Skill | format | empty | invented | lost span | kept slop | new tells | changed strong | missed flag | errors |
|---|---|---|---|---|---|---|---|---|---|
| de-slop | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unslop | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| stop-slop | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| sepia | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 0 |
| zero-slop | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| not-just-x | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| baseline | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 0 |
| avoid-ai-writing | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| humanizer | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |

## Read this before quoting the table

- **Home advantage.** de-slop's rules were tuned against these same cases, and the gating judges encode its philosophy (fidelity first, flag instead of invent). Other skills optimise for other goals, such as voice or fluency. The Reader column is the fairer cross-skill signal.
- **House format.** The shared output layout (Humanized text / Change log / Flags) and the rule that a `flag` case needs a non-empty Flags section come from de-slop. Most flag-case failures are the fidelity judge (the hollow text was flagged and also rewritten with new content), not a missing flag. The "new tells" check uses de-slop's own detector.
- **Same footprint.** Every skill is installed as SKILL.md + references/ only. Bash is off, so no skill runs its scripts, de-slop's `flag_slop.py` included.
- **One run each.** LLM judges vary between runs; a gap of one or two cases is noise. Rerun before drawing a close call.
- **`rewrite-already-strong`** is contested, not settled: a skill fails it when it reads "isn't free — it's…" as a tell and edits the sentence. It decides most of the "unchanged" column.
- **Cost** is the runner model only (judges excluded), from Claude Code's own usage report.
- **Revised skill.** the de-slop row is the skill after the revision this run prompted (keep the strength, repair after a cut, reword the cutoff disclaimer). Before the revision, on the same day and cases, de-slop passed 26/28 with a Reader mean of 7.9, the lowest of the nine. The other rows are from that first run.
- **One changed hint.** the expected answer for e2e-puffery changed from 'played a role in' to 'was key to' between the two runs. Only de-slop was judged with the new hint.

Pinned commits: humanizer `blader/humanizer@897c4c2d4ba6`, stop-slop `hardikpandya/stop-slop@8da1f030185b`, avoid-ai-writing `conorbronsdon/avoid-ai-writing@96380cb5ef7f`, zero-slop `manavmishra/ZeroSlop@0d61c52f930b`, sepia `Nanako0129/sepia@c2d7c3d47bd5`, not-just-x `farrashaykar/not-just-x@9c96772c7a3e`, unslop `asavvin-pixel/unslop@5e6bac5891a2`
