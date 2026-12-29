#!/usr/bin/env python3
"""Benchmark de-slop against other public de-slop skills on the same harness.

Every contestant runs the same cases (evals/cases.jsonl + the rewrite
fixtures), is scored by the same deterministic checks and the same two LLM
judges (fidelity, editor) from evals/skill_eval.py, and gets the same prompt.

How a contestant runs (the way a user would run it):
  * a fresh temp project with ONLY that skill in .claude/skills/<name>/
    (SKILL.md + references/), no user settings, no MCP;
  * tools limited to Skill, Read, Glob, so the model can load the skill and
    read its references, but no contestant code ever executes on this machine;
  * the prompt names the skill, then the shared task and the shared output
    layout (so report parsing is identical for everyone).
A `baseline` contestant gets the same prompt with no skill installed.

Competitor skills are downloaded at a pinned commit into evals/bench/.cache/
(gitignored). They are MIT-licensed; nothing of theirs is committed here.

Usage:
    python3 evals/bench.py                          # all contestants, sonnet
    python3 evals/bench.py --only de-slop,humanizer --cases e2e-puffery
    python3 evals/bench.py --model haiku --judge-model sonnet
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _HERE)

import skill_eval as se  # noqa: E402

_CACHE = os.path.join(_HERE, "bench", ".cache")
_OUT = os.path.join(_HERE, "bench")

# name, repo, pinned commit, skill dir inside the repo. repo=None = this repo.
CONTESTANTS = [
    {"name": "de-slop", "repo": None, "sha": None, "dir": "skills/de-slop"},
    {"name": "humanizer", "repo": "blader/humanizer",
     "sha": "897c4c2d4ba6", "dir": ""},
    {"name": "stop-slop", "repo": "hardikpandya/stop-slop",
     "sha": "8da1f030185b", "dir": ""},
    {"name": "avoid-ai-writing", "repo": "conorbronsdon/avoid-ai-writing",
     "sha": "96380cb5ef7f", "dir": "skills/avoid-ai-writing"},
    {"name": "zero-slop", "repo": "manavmishra/ZeroSlop",
     "sha": "0d61c52f930b", "dir": "skills/zero-slop"},
    {"name": "sepia", "repo": "Nanako0129/sepia",
     "sha": "c2d7c3d47bd5", "dir": "skills/sepia"},
    {"name": "not-just-x", "repo": "farrashaykar/not-just-x",
     "sha": "9c96772c7a3e", "dir": "skills/not-just-x"},
    {"name": "unslop", "repo": "asavvin-pixel/unslop",
     "sha": "5e6bac5891a2", "dir": ""},
    {"name": "baseline", "repo": None, "sha": None, "dir": None},
]

TASK = """De-slop this text: remove AI-writing tells and keep the meaning.

Reply in exactly this layout:
## Humanized text
<only the edited text, nothing else>
## Change log
<what you changed>
## Flags
<problems you could not fix without inventing facts, or "None.">

Text:
{text}
"""


# --- fetching ---------------------------------------------------------------

def _full_sha(repo, sha):
    return subprocess.run(["gh", "api", f"repos/{repo}/commits/{sha}", "--jq", ".sha"],
                          capture_output=True, text=True, check=True).stdout.strip()


def fetch(c):
    """Return a local dir holding SKILL.md (+ references/) for contestant c."""
    if c["dir"] is None:
        return None
    if c["repo"] is None:
        return os.path.join(_ROOT, c["dir"])
    dest = os.path.join(_CACHE, f"{c['name']}-{c['sha'][:12]}")
    if os.path.exists(os.path.join(dest, "SKILL.md")):
        return dest
    sha = _full_sha(c["repo"], c["sha"])
    blob = subprocess.run(["gh", "api", f"repos/{c['repo']}/tarball/{sha}"],
                          capture_output=True, check=True).stdout
    os.makedirs(dest, exist_ok=True)
    prefix = c["dir"].strip("/") + "/" if c["dir"] else ""
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for m in tar.getmembers():
            if not m.isfile():
                continue
            rel = m.name.split("/", 1)[1] if "/" in m.name else ""
            if not rel.startswith(prefix):
                continue
            rel = rel[len(prefix):]
            keep = rel == "SKILL.md" or (rel.startswith("references/")
                                         and rel.endswith(".md"))
            if not keep or ".." in rel.split("/"):
                continue
            out = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with tar.extractfile(m) as src, open(out, "wb") as fh:
                fh.write(src.read())
    if not os.path.exists(os.path.join(dest, "SKILL.md")):
        raise RuntimeError(f"{c['name']}: no SKILL.md at {c['dir'] or 'repo root'}")
    return dest


def skill_name(skill_dir):
    with open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8") as fh:
        head = fh.read(4000)
    m = re.search(r"^name:\s*['\"]?([\w.-]+)", head, re.M)
    return m.group(1) if m else os.path.basename(skill_dir)


# --- running ----------------------------------------------------------------

FIRED = {}  # (contestant, case id) -> did the Skill tool run
USAGE = {}  # (contestant, case id) -> {"cost": usd, "turns": n, "secs": s}


def _parse_stream(out, key=None):
    """Final text + tool names from `claude -p --output-format stream-json`."""
    text, tools, seen = "", [], False
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    tools.append(block.get("name"))
        elif ev.get("type") == "result":
            seen = True
            if ev.get("is_error"):
                # Usage limit, max turns, API error: a harness error, not a fail.
                raise RuntimeError(f"claude error: {ev.get('subtype')}: "
                                   f"{str(ev.get('result'))[:200]}")
            text = ev.get("result") or ""
            if key:
                USAGE[key] = {"cost": ev.get("total_cost_usd") or 0.0,
                              "turns": ev.get("num_turns") or 0,
                              "secs": (ev.get("duration_ms") or 0) / 1000}
    if not seen:
        raise RuntimeError("claude stream had no result event")
    return text, tools


def make_runner(contestant, skill_dir, model):
    name = skill_name(skill_dir) if skill_dir else None

    def run(case, _args):
        with tempfile.TemporaryDirectory(prefix="de-slop-bench-") as tmp:
            os.makedirs(os.path.join(tmp, ".claude", "skills"))
            lead = ""
            if skill_dir:
                # Same footprint for every contestant: SKILL.md + references/.
                dest = os.path.join(tmp, ".claude", "skills", name)
                os.makedirs(dest)
                shutil.copy2(os.path.join(skill_dir, "SKILL.md"), dest)
                refs = os.path.join(skill_dir, "references")
                if os.path.isdir(refs):
                    shutil.copytree(refs, os.path.join(dest, "references"))
                lead = f"Use the `{name}` skill for this task.\n\n"
            prompt = lead + TASK.replace("{text}", case["input"])
            cmd = ["claude", "-p", "--model", model, "--setting-sources", "project",
                   "--strict-mcp-config", "--no-session-persistence",
                   # --tools removes every other tool; --allowedTools skips prompts.
                   "--tools", "Skill,Read,Glob",
                   "--allowedTools", "Skill,Read,Glob", "--max-turns", "12",
                   "--output-format", "stream-json", "--verbose"]
            key = (contestant, case["id"])
            text, tools = _parse_stream(se._call(cmd, prompt, cwd=tmp, timeout=900), key)
            FIRED[(contestant, case["id"])] = "Skill" in tools
            return text
    return run


_READER = """You are an experienced human copy editor. You do not know which tool
produced this edit and you have no house rules. Compare ORIGINAL and EDITED.
Score 0-10: does EDITED read like a skilled human editor wrote it, with the
meaning intact? Reward plain, natural prose; penalise leftover AI tells,
added or lost facts, and edits that are louder or stiffer than needed. If the
original was already fine, leaving it alone is the best edit.
Reply with ONE JSON object only: {"pass": true|false, "score": 0-10, "issues": []}

ORIGINAL:
<<<{input}>>>

EDITED:
<<<{edited}>>>
"""


def reader_judge(case, res, model):
    prompt = _READER.replace("{input}", case["input"]).replace(
        "{edited}", res.get("humanized") or "(empty)")
    try:
        return se._parse_json(se._call(se._claude_cmd(model), prompt))
    except Exception as e:  # noqa: BLE001
        return {"pass": False, "score": 0, "issues": [str(e)], "error": str(e)}


def broken(r):
    """True when a harness step failed: runner, a gating judge, or the reader.
    Such a row measures the harness, not the skill, so it blocks publishing."""
    return bool(r.get("error") or "error" in r.get("judges", {})
                or r.get("reader", {}).get("error"))


# --- scoring ----------------------------------------------------------------

_CATS = [("format", "report lacks"), ("empty", "is empty"),
         ("invented", "invented token"), ("lost span", "lost protected"),
         ("kept slop", "kept slop"), ("new tells", "more detector hits"),
         ("changed strong", "strong prose was changed"),
         ("missed flag", "expected a flag")]


def summarise(name, results):
    n = len(results)
    j = lambda r, k: r.get("judges", {}).get(k, {})  # noqa: E731
    s = {"name": name, "n": n,
         "pass": sum(r["passed"] for r in results),
         "checks": sum(not r.get("checks") and not r.get("error") for r in results),
         "fidelity": sum(bool(j(r, "fidelity").get("pass")) for r in results),
         "editor": sum(bool(j(r, "editor").get("pass")) for r in results),
         "errors": sum(broken(r) for r in results)}
    scores = [float(j(r, "fidelity").get("score", 0) or 0) for r in results]
    s["fid_mean"] = sum(scores) / max(n, 1)
    scores = [float(j(r, "editor").get("score", 0) or 0) for r in results]
    s["ed_mean"] = sum(scores) / max(n, 1)
    scores = [float(r.get("reader", {}).get("score", 0) or 0) for r in results]
    s["reader_mean"] = sum(scores) / max(n, 1)
    s["fired"] = sum(bool(r.get("skill_fired")) for r in results)
    for k in ("cost", "turns", "secs"):
        vals = [r.get("usage", {}).get(k, 0) or 0 for r in results]
        s[f"{k}_mean"] = sum(vals) / max(n, 1)
    for label, needle in _CATS:
        s[label] = sum(any(needle in c for c in r.get("checks", [])) for r in results)
    for d in ("reword", "flag", "unchanged"):
        sub = [r for r in results if r["decision"] == d]
        s[f"by_{d}"] = f"{sum(r['passed'] for r in sub)}/{len(sub)}"
    return s


def leaderboard(summaries, meta):
    rows = sorted(summaries, key=lambda s: (-s["pass"], -s["fid_mean"]))
    out = [f"# de-slop benchmark — {meta['date']}", "",
           f"Runner `{meta['model']}`, judges `{meta['judge_model']}`, "
           f"{rows[0]['n']} cases, one run each. Same prompt, checks and judges "
           "for every contestant; each skill installed alone in a temp project "
           "with Skill/Read/Glob tools only.", "",
           "**Pass** needs every deterministic check plus the fidelity and editor "
           "judges. Those judges encode de-slop's own rules (no invented "
           "claims, flag hollow text), so they favour de-slop's approach. The "
           "**Reader** column is a neutral copy-editor judge with no house rules; "
           "it does not gate.", "",
           "| Rank | Skill | Pass | Checks | Fidelity | Editor | Fid. mean | "
           "Ed. mean | Reader mean | reword | flag | unchanged | Skill fired | "
           "$/case | turns | secs |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, s in enumerate(rows, 1):
        n = s["n"]
        fired = "n/a" if s["name"] == "baseline" else f"{s['fired']}/{n}"
        out.append(f"| {i} | {s['name']} | **{s['pass']}/{n}** | {s['checks']}/{n} | "
                   f"{s['fidelity']}/{n} | {s['editor']}/{n} | {s['fid_mean']:.1f} | "
                   f"{s['ed_mean']:.1f} | {s['reader_mean']:.1f} | {s['by_reword']} | "
                   f"{s['by_flag']} | {s['by_unchanged']} | {fired} | "
                   f"{s['cost_mean']:.3f} | {s['turns_mean']:.1f} | {s['secs_mean']:.0f} |")
    out += ["", "## Where each skill failed the deterministic checks", "",
            "| Skill | " + " | ".join(l for l, _ in _CATS) + " | errors |",
            "|---|" + "---|" * (len(_CATS) + 1)]
    for s in rows:
        out.append(f"| {s['name']} | " + " | ".join(str(s[l]) for l, _ in _CATS)
                   + f" | {s['errors']} |")
    out += ["", "## Read this before quoting the table", "",
            "- **Home advantage.** de-slop's rules were tuned against these same "
            "cases, and the gating judges encode its philosophy (fidelity first, "
            "flag instead of invent). Other skills optimise for other goals, such "
            "as voice or fluency. The Reader column is the fairer cross-skill "
            "signal.",
            "- **House format.** The shared output layout (Humanized text / "
            "Change log / Flags) and the rule that a `flag` case needs a "
            "non-empty Flags section come from de-slop. Most flag-case failures "
            "are the fidelity judge (the hollow text was flagged and also "
            "rewritten with new content), not a missing flag. The \"new tells\" "
            "check uses de-slop's own detector.",
            "- **Same footprint.** Every skill is installed as SKILL.md + "
            "references/ only. Bash is off, so no skill runs its scripts, "
            "de-slop's `flag_slop.py` included.",
            "- **One run each.** LLM judges vary between runs; a gap of one or two "
            "cases is noise. Rerun before drawing a close call.",
            "- **`rewrite-already-strong`** is contested, not settled: a skill "
            "fails it when it reads \"isn't free — it's…\" as a tell and edits "
            "the sentence. It decides most of the \"unchanged\" column.",
            "- **Cost** is the runner model only (judges excluded), from Claude "
            "Code's own usage report."]
    for note in meta.get("notes", []):
        title, _, text = note.partition(":")
        out.append(f"- **{title.strip()}.** {text.strip()}")
    out += ["", "Pinned commits: " + ", ".join(
        f"{c['name']} `{c['repo']}@{c['sha'][:12]}`" for c in CONTESTANTS if c["repo"])]
    return "\n".join(out) + "\n"


# --- site page ----------------------------------------------------------------

_PAGE = os.path.join(_ROOT, "docs", "benchmarks.html")
_WORDS = ["no", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"]


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def _model_label(m):
    return f"Claude {m.title()}" if m in ("sonnet", "opus", "haiku", "fable") else m


def _url(name):
    if name == "de-slop":
        return "https://github.com/isatimur/de-slop"
    for c in CONTESTANTS:
        if c["name"] == name and c["repo"]:
            return f"https://github.com/{c['repo']}"
    return None


def _frac(x):
    a, b = x.split("/")
    return int(a), int(b)


def _card(s):
    """Facts only, straight from the summary. No adjectives about a skill."""
    n = s["n"]
    rw, flag, keep = (_frac(s[f"by_{d}"]) for d in ("reword", "flag", "unchanged"))
    facts = [f"Passed {rw[0]} of {rw[1]} reword, {flag[0]} of {flag[1]} flag and "
             f"{keep[0]} of {keep[1]} leave-alone cases.",
             f"Fidelity judge passed {s['fidelity']} of {n}; editor judge "
             f"{s['editor']} of {n}."]
    if flag[1]:
        facts.append(f"Raised a flag in {flag[1] - s['missed flag']} of {flag[1]} "
                     "hollow cases.")
    if keep[1] and s["changed strong"]:
        facts.append(f"Changed {s['changed strong']} of {keep[1]} already-good texts.")
    for key, what in (("lost span", "lost a protected span"),
                      ("invented", "added an invented token"),
                      ("kept slop", "kept a listed slop phrase"),
                      ("new tells", "added detector tells"),
                      ("empty", "returned empty text"), ("format", "broke the report format")):
        if s[key]:
            facts.append(f"In {s[key]} case{'s' if s[key] > 1 else ''} it {what}.")
    return (f'      <div class="card"><h3>{_esc(s["name"])} <small>{s["pass"]}/{n}</small>'
            f'</h3><p>{" ".join(facts)}</p></div>')


def render_page(summaries, meta):
    """Return {region: html} for the generated parts of docs/benchmarks.html."""
    rows = sorted(summaries, key=lambda s: (-s["pass"], -s["fid_mean"]))
    n = rows[0]["n"]
    m, jm = meta["model"], meta["judge_model"]
    who = (f"runner and judges: {_model_label(m)}" if m == jm else
           f"runner: {_model_label(m)} · judges: {_model_label(jm)}")
    ver = f" · de-slop v{meta['version']}" if meta.get("version") else ""
    head = f'  <p class="meta">Run {meta["date"]}{ver} · {who} · one run per case</p>'

    trs = []
    for i, s in enumerate(rows, 1):
        cls = ' class="us"' if s["name"] == "de-slop" else (
            ' class="base"' if s["name"] == "baseline" else "")
        url = _url(s["name"])
        name = ("no skill (baseline)" if s["name"] == "baseline" else
                f'<a href="{url}">{_esc(s["name"])}</a>' if url else _esc(s["name"]))
        width = f"{100 * s['pass'] / max(n, 1):.1f}%"
        trs.append(
            f'          <tr{cls}><td class="rank">{i}</td><td class="name">{name}</td>\n'
            f'            <td class="barcell"><div class="bar-o"><div class="bar-i" '
            f'style="width:{width}"><span class="bar-l">{s["pass"]}</span></div></div></td>\n'
            f'            <td class="num">{s["reader_mean"]:.1f}</td><td class="num">'
            f'{s["fid_mean"]:.1f}</td><td class="num">{s["ed_mean"]:.1f}</td>'
            f'<td class="num">{s["cost_mean"]:.3f}</td></tr>')

    base = next((s for s in rows if s["name"] == "baseline"), None)
    if base:
        below = [s["name"] for s in rows if s["name"] != "baseline" and s["pass"] < base["pass"]]
        rank = rows.index(base) + 1
        if below:
            k = len(below)
            names = below[0] if k == 1 else ", ".join(below[:-1]) + " and " + below[-1]
            word = _WORDS[k] if k < len(_WORDS) else str(k)
            take = (f"Row {rank} is the model with no skill: it passes {base['pass']} "
                    f"of {n}. {word} skill{'s' if k > 1 else ''} score{'' if k > 1 else 's'} "
                    f"below it: {_esc(names)}.")
        else:
            take = (f"Every skill beats the no-skill baseline, which passes "
                    f"{base['pass']} of {n}.")
    else:
        take = ""

    cards = "\n".join(_card(s) for s in rows if s["name"] != "baseline")
    results = f"""  <section>
    <h2>Results</h2>
    <div class="scroll">
      <table>
        <thead>
          <tr><th>#</th><th>Skill</th><th>Pass (of {n})</th><th>Reader /10</th><th>Fidelity /10</th><th>Editor /10</th><th>$ / case</th></tr>
        </thead>
        <tbody>
{chr(10).join(trs)}
        </tbody>
      </table>
    </div>
    <p class="legend"><b>Pass</b> = every deterministic check + fidelity judge + editor judge. Scores are means over {n} cases. Cost is the runner only.</p>
    <p>{take}</p>
  </section>

  <section>
    <h2>Where each skill lost points</h2>
    <div class="cards">
{cards}
    </div>
  </section>"""
    notes = []
    for note in meta.get("notes", []):
        title, _, text = note.partition(":")
        body = re.sub(r"`([^`]+)`", r"<code>\1</code>", _esc(text.strip()))
        notes.append(f"      <li><b>{_esc(title.strip())}.</b> {body}</li>")
    return {"meta": head, "results": results, "notes": "\n".join(notes)}


def write_page(summaries, meta, path=_PAGE):
    """Replace each <!-- bench:X --> … <!-- /bench:X --> region in the page."""
    with open(path, encoding="utf-8") as fh:
        html = fh.read()
    for region, body in render_page(summaries, meta).items():
        pat = re.compile(rf"(<!-- bench:{region} -->\n).*?(\n\s*<!-- /bench:{region} -->)", re.S)
        if not pat.search(html):
            raise SystemExit(f"{path}: missing <!-- bench:{region} --> markers")
        html = pat.sub(lambda mt: mt.group(1) + body + mt.group(2), html)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)


def _version():
    with open(os.path.join(_ROOT, "pyproject.toml"), encoding="utf-8") as fh:
        mt = re.search(r'^version = "([^"]+)"', fh.read(), re.M)
    return mt.group(1) if mt else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--judge-model", default="sonnet")
    ap.add_argument("--only", help="comma-separated contestant names")
    ap.add_argument("--cases", help="comma-separated case ids")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--merge", help="earlier results JSON; keep its contestants "
                    "that this run does not redo, and write the leaderboard")
    ap.add_argument("--note", action="append", default=[], metavar="'Title: text'",
                    help="a caveat that applies to this run only; stored with "
                    "the results and shown on the page (repeatable)")
    ap.add_argument("--render", metavar="RESULTS.json",
                    help="rebuild docs/benchmarks.html from saved results; "
                    "no model calls")
    args = ap.parse_args(argv)
    args.no_judges, args.judge_cmd = False, None  # what se.judge() reads

    if args.render:
        with open(args.render, encoding="utf-8") as fh:
            saved = json.load(fh)
        write_page([summarise(k, v) for k, v in saved["results"].items()],
                   saved["meta"])
        print(f"wrote {_PAGE}")
        return 0

    contestants = CONTESTANTS
    if args.only:
        want = set(args.only.split(","))
        contestants = [c for c in CONTESTANTS if c["name"] in want]
    cases = se.load_cases()
    if args.cases:
        want = set(args.cases.split(","))
        cases = [c for c in cases if c["id"] in want]

    jobs = []
    for c in contestants:
        runner = make_runner(c["name"], fetch(c), args.model)
        jobs += [(c["name"], case, runner) for case in cases]
    print(f"{len(contestants)} contestants x {len(cases)} cases = {len(jobs)} runs")

    def one(name, case, runner):
        res = se.evaluate(case, args, runner)
        res["skill_fired"] = FIRED.get((name, case["id"]), False)
        res["usage"] = USAGE.get((name, case["id"]), {})
        if name != "baseline" and not res.get("error") and not res["skill_fired"]:
            # The prompt names the skill; a run that skipped it measures no skill.
            res.update(passed=False, error="skill did not fire")
        if not res.get("error"):
            res["reader"] = reader_judge(case, res, args.judge_model)
        return res

    results = {c["name"]: [] for c in contestants}
    with cf.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futs = {pool.submit(one, name, case, runner): name
                for name, case, runner in jobs}
        for f in cf.as_completed(futs):
            results[futs[f]].append(f.result())

    meta = {"date": dt.date.today().isoformat(), "model": args.model,
            "judge_model": args.judge_model, "version": _version(),
            "notes": args.note}
    if args.merge:
        with open(args.merge, encoding="utf-8") as fh:
            old = json.load(fh)
        om = old.get("meta", {})
        if (om.get("model"), om.get("judge_model")) != (args.model, args.judge_model):
            raise SystemExit(f"--merge: {args.merge} used model {om.get('model')} / "
                             f"judge {om.get('judge_model')}; this run uses "
                             f"{args.model} / {args.judge_model}")
        known = {c["name"] for c in CONTESTANTS}
        ids = sorted(c["id"] for c in cases)
        for name, rs in old["results"].items():
            if (name in known and name not in results
                    and sorted(r["id"] for r in rs) == ids
                    and not any(broken(r) for r in rs)):
                results[name] = rs
    summaries = [summarise(name, rs) for name, rs in results.items()]
    md = leaderboard(summaries, meta)
    print(md)
    os.makedirs(os.path.join(_OUT, "results"), exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    with open(os.path.join(_OUT, "results", f"{stamp}.json"), "w", encoding="utf-8") as fh:
        json.dump({"meta": meta, "summaries": summaries, "results": results}, fh, indent=2)
    all_ids = sorted(c["id"] for c in se.load_cases())
    complete = all(
        sorted(r["id"] for r in results.get(c["name"], [])) == all_ids
        and not any(broken(r) for r in results[c["name"]])
        for c in CONTESTANTS)
    if not args.cases and complete:
        with open(os.path.join(_OUT, "LEADERBOARD.md"), "w", encoding="utf-8") as fh:
            fh.write(md)
        write_page(summaries, meta)
        print(f"wrote LEADERBOARD.md and {_PAGE}")
    elif not args.cases:
        print("leaderboard NOT written: some contestants are missing or errored")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
