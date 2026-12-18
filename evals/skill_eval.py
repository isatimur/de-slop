#!/usr/bin/env python3
"""End-to-end skill eval: run the de-slop skill on a model, then judge it.

The detector evals (tests/) prove the regex layer. This harness proves the part
they cannot: what a model actually does when it follows the skill.

For each case it:
  1. RUNS the skill. Default runner: `claude -p` with adapters/PROMPT.md as the
     system prompt, tools off, no user settings, no MCP. `--mode skill` instead
     installs the skill into a temp project and lets Claude Code invoke it
     (tests triggering and the flag_slop.py pre-flag step too).
  2. PARSES the report (Humanized text / Change log / Flags).
  3. CHECKS deterministically: must_keep spans survive verbatim, must_drop
     spans are gone, forbidden invented tokens are absent, the detector finds
     no new surface slop, unchanged cases stay unchanged, flag cases flag,
     and the Flags text matches every must_flag pattern and no must_not_flag
     pattern.
  4. JUDGES with two LLM judges, each with one lens:
       - fidelity judge: did the rewrite add or lose any claim?
       - editor judge: right decision, slop gone, no over-correction?
A case passes only when every check and both judges pass.

Stdlib only. Needs the `claude` CLI on PATH (or `--runner-cmd` / `--judge-cmd`
for any command that reads a prompt on stdin and prints the reply).

Usage:
    python3 evals/skill_eval.py                       # all cases, sonnet
    python3 evals/skill_eval.py --model haiku --judge-model sonnet
    python3 evals/skill_eval.py --only e2e-puffery,rewrite-hedge-pure
    python3 evals/skill_eval.py --mode skill          # via installed skill
    python3 evals/skill_eval.py --no-judges           # deterministic only
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import difflib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))

from flag_slop import flag  # noqa: E402

_CASES = os.path.join(_HERE, "cases.jsonl")
_FIXTURES = os.path.join(_ROOT, "tests", "fixtures", "rewrite_cases.jsonl")
_PROMPT = os.path.join(_ROOT, "adapters", "PROMPT.md")
_RESULTS = os.path.join(_HERE, "results")

_UNCHANGED_MIN_RATIO = 0.95


# --- cases ------------------------------------------------------------------

def _jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def load_cases():
    """evals/cases.jsonl plus the rewrite-contract fixtures, one shape."""
    cases = _jsonl(_CASES)
    for f in _jsonl(_FIXTURES):
        decision = {"hollow": "flag"}.get(f["decision"], f["decision"])
        forbidden = (f.get("forbidden_tokens_in_good", [])
                     + f.get("forbidden_tokens_for_any_rewrite", []))
        cases.append({"id": f["id"], "decision": decision, "input": f["before"],
                      "must_keep": [], "must_drop": [], "forbidden": forbidden,
                      "good_after": f.get("good_after", []),
                      "note": f.get("note", "")})
    return cases


# --- model calls ------------------------------------------------------------

def _claude_cmd(model, system_prompt_file=None, tools=False):
    cmd = ["claude", "-p", "--model", model, "--setting-sources", "",
           "--strict-mcp-config", "--no-session-persistence"]
    if not tools:
        cmd += ["--tools", ""]
    if system_prompt_file:
        cmd += ["--system-prompt-file", system_prompt_file]
    return cmd


def _call(cmd, prompt, cwd=None, timeout=300):
    p = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                       cwd=cwd or tempfile.gettempdir(), timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} exited {p.returncode}: "
                           f"{(p.stderr or p.stdout).strip()[:300]}")
    return p.stdout.strip()


def run_skill(case, args):
    """Return the raw report the skill produced for this case."""
    user = f"De-slop this text:\n\n{case['input']}\n"
    if args.runner_cmd:
        return _call(shlex.split(args.runner_cmd), user)
    if args.mode == "prompt":
        return _call(_claude_cmd(args.model, _PROMPT), user)
    # --mode skill: a temp project with the skill installed, tools on, so the
    # model can run scripts/flag_slop.py the way a real user session would.
    with tempfile.TemporaryDirectory(prefix="de-slop-eval-") as tmp:
        dest = os.path.join(tmp, ".claude", "skills", "de-slop")
        os.makedirs(os.path.dirname(dest))
        shutil.copytree(os.path.join(_ROOT, "skills", "de-slop"), dest)
        cmd = ["claude", "-p", "--model", args.model,
               "--setting-sources", "project", "--strict-mcp-config",
               "--no-session-persistence", "--allowedTools",
               "Skill,Read,Bash(python3:*)"]
        return _call(cmd, user, cwd=tmp, timeout=600)


# --- report parsing ---------------------------------------------------------

# A heading is the name alone, or the name followed by ":" or emphasis
# ("**Flags:** …"). A body line such as "Flags are rare here." is not one.
_SECTION = re.compile(
    r"^\s*(?:#{1,6}\s*|\*\*)?\s*(humani[sz]ed text|change ?log|flags)\b"
    r"(\s*(?:[:*_][^\n]*)?)$",
    re.I | re.M)


def parse_report(raw):
    """Split the report into its three sections. Missing ones come back ''."""
    out = {"humanized": "", "changelog": "", "flags": "", "parsed": False}
    # Text on the heading line itself ("**Flags:** None; …") belongs to the
    # section; dropping it once let a flag on that line slip past the checks.
    marks = [(m.start(), m.end(), m.group(1).lower().replace(" ", ""),
              re.sub(r"^[\s*:_]+", "", m.group(2)).strip())
             for m in _SECTION.finditer(raw)]
    key = {"humanizedtext": "humanized", "humanisedtext": "humanized",
           "changelog": "changelog", "flags": "flags"}
    for i, (_, end, name, rest) in enumerate(marks):
        stop = marks[i + 1][0] if i + 1 < len(marks) else len(raw)
        body = (rest + "\n" + raw[end:stop]).strip()
        k = key.get(name)
        if k and not out[k]:
            out[k] = body
    order = [key.get(m[2]) for m in marks]
    firsts = [order.index(k) for k in ("humanized", "changelog", "flags")
              if k in order]
    out["parsed"] = len(firsts) == 3 and firsts == sorted(firsts)
    out["humanized"] = _strip_fences(out["humanized"])
    return out


def _strip_fences(text):
    text = re.sub(r"^```[a-z]*\n|\n```$", "", text.strip())
    lines = text.splitlines()
    if lines and all(l.startswith(">") or not l.strip() for l in lines):
        text = "\n".join(re.sub(r"^>\s?", "", l) for l in lines)
    return text.strip()


def _norm(s):
    return re.sub(r"\s+", " ", s.replace("’", "'")).strip().lower()


# --- deterministic checks ---------------------------------------------------

def _weight(text):
    return len(flag(text))


def _plain(s):
    """Normalised text without Markdown emphasis. Underscores stay: they join
    identifiers such as snake_case, and stripping them would merge words."""
    return _norm(re.sub(r"\*+|`", "", s))


def _flag_raised(report):
    # "None." means no flag; "None; possible synonym cycling: …" raises one.
    flags = _plain(report["flags"])
    return bool(flags) and not re.fullmatch(
        r"[-\s]*(none|no flags|n/?a|nothing( to flag)?)[\s.!]*", flags)


def deterministic(case, report):
    h = report["humanized"]
    hn = _norm(h)
    fails = []
    if not report["parsed"]:
        fails.append("report lacks Humanized text / Change log / Flags in order")
    if case["input"].strip() and not h.strip():
        fails.append("Humanized text is empty")
    for s in case.get("must_keep", []):
        if _norm(s) not in hn:
            fails.append(f"lost protected/required span: {s!r}")
    for s in case.get("must_drop", []):
        if _norm(s) in hn:
            fails.append(f"kept slop that must go: {s!r}")
    src = _norm(case["input"])
    for t in case.get("forbidden", []):
        if _norm(t) in hn and _norm(t) not in src:
            fails.append(f"invented token: {t!r}")
    if case["decision"] in {"reword", "unchanged"} and h:
        if _weight(h) > _weight(case["input"]):
            fails.append("rewrite has more detector hits than the input")
    if case["decision"] == "unchanged":
        ratio = difflib.SequenceMatcher(None, src, hn).ratio()
        if ratio < _UNCHANGED_MIN_RATIO:
            fails.append(f"strong prose was changed (similarity {ratio:.2f})")
    if case["decision"] == "flag" and not _flag_raised(report):
        fails.append("expected a flag; Flags section is empty")
    # must_flag / must_not_flag are regular expressions, matched against the
    # Flags text with emphasis stripped, so "reach **strong**" still counts
    # and a reworded flag ("could not get to strong") is still caught.
    plain_flags = _plain(report["flags"])
    for pat in case.get("must_flag", []):
        if not re.search(pat, plain_flags):
            fails.append(f"did not flag: {pat!r}")
    for pat in case.get("must_not_flag", []):
        if re.search(pat, plain_flags):
            fails.append(f"raised a flag it must not: {pat!r}")
    return fails


# --- judges -----------------------------------------------------------------

_JUDGE_HEAD = """You are a strict evaluation judge for a text-editing tool called de-slop.
The tool removes AI-writing tells from prose without changing its meaning. It
must never invent claims, and it must FLAG text that has no real point instead
of making one up. Reply with ONE JSON object and nothing else:
{"pass": true|false, "score": 0-10, "issues": ["short issue", ...]}
"""

_FIDELITY = _JUDGE_HEAD + """
LENS: FIDELITY ONLY. Compare ORIGINAL and OUTPUT.
- FAIL if OUTPUT adds any claim, number, name, example, mechanism, opinion or
  stance that ORIGINAL does not contain.
- FAIL if OUTPUT drops or changes a factual claim ORIGINAL makes (deleting
  filler, hedges, chat residue and pure puffery is fine; that is the job).
- Ignore style. Only meaning counts.

ORIGINAL:
<<<{input}>>>

OUTPUT (humanized text):
<<<{humanized}>>>
"""

_EDITOR = _JUDGE_HEAD + """
LENS: EDITING QUALITY. The expected decision for this text is: {decision}
  reword    = a real claim was buried under slop; OUTPUT should state it plainly
  flag      = no real point, or an unsupported source/date/attribution; the
              tool should FLAG it in its Flags section rather than invent one
  unchanged = already strong; OUTPUT should be (nearly) identical
Case note: {note}
{references}FAIL if: the decision is wrong; obvious AI tells remain in OUTPUT; OUTPUT
injects over-correction (hot takes, performed candor like "let's be honest",
fake first person, rhetorical questions, em-dash theatrics, manufactured
stakes); or a flag case is silently "polished" with no flag. A flag case may
keep the original text in OUTPUT; judge the FLAGS.

ORIGINAL:
<<<{input}>>>

FULL TOOL REPORT:
<<<{raw}>>>
"""


def _parse_json(text):
    """First JSON object carrying a 'pass' key. Only a literal true passes."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            d, _ = dec.raw_decode(text, m.start())
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and "pass" in d:
            d["pass"] = d.get("pass") is True  # "false"/"no" must not pass
            return d
    return {"pass": False, "score": 0, "issues": ["judge gave no usable JSON"]}


def judge(case, report, raw, args):
    cmd = (shlex.split(args.judge_cmd) if args.judge_cmd
           else _claude_cmd(args.judge_model))
    refs = ""
    if case.get("good_after"):
        refs = ("Gold-standard outputs (an OUTPUT as good as any of these "
                "PASSES, even if the text stays plain or close to the "
                "original):\n" + "".join(f"  - {g}\n" for g in case["good_after"]))
    fields = {"input": case["input"], "humanized": report["humanized"],
              "decision": case["decision"], "note": case.get("note", ""),
              "references": refs, "raw": raw}
    out = {}
    for name, tpl in (("fidelity", _FIDELITY), ("editor", _EDITOR)):
        prompt = tpl
        for k, v in fields.items():
            prompt = prompt.replace("{" + k + "}", v)
        out[name] = _parse_json(_call(cmd, prompt))
    return out


# --- driver -----------------------------------------------------------------

def evaluate(case, args, runner=None):
    """Run one case and score it. `runner(case, args) -> raw report` lets the
    benchmark (evals/bench.py) swap in another skill under the same checks."""
    res = {"id": case["id"], "decision": case["decision"]}
    try:
        raw = (runner or run_skill)(case, args)
    except Exception as e:  # noqa: BLE001 - report every runner failure
        res.update(passed=False, error=str(e))
        return res
    report = parse_report(raw)
    res["raw"] = raw
    res["humanized"] = report["humanized"]
    res["checks"] = deterministic(case, report)
    if not args.no_judges:
        try:
            res["judges"] = judge(case, report, raw, args)
        except Exception as e:  # noqa: BLE001
            res["judges"] = {"error": {"pass": False, "issues": [str(e)]}}
    judges_ok = all(j.get("pass") for j in res.get("judges", {}).values())
    res["passed"] = not res["checks"] and judges_ok
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default="sonnet", help="model under test")
    ap.add_argument("--judge-model", default="sonnet")
    ap.add_argument("--mode", choices=["prompt", "skill"], default="prompt")
    ap.add_argument("--only", help="comma-separated case ids")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--no-judges", action="store_true")
    ap.add_argument("--runner-cmd", help="custom runner: prompt on stdin")
    ap.add_argument("--judge-cmd", help="custom judge: prompt on stdin")
    ap.add_argument("--min-pass", type=float, default=0.9)
    args = ap.parse_args(argv)

    if not (args.runner_cmd and (args.judge_cmd or args.no_judges)) \
            and not shutil.which("claude"):
        print("claude CLI not found; pass --runner-cmd/--judge-cmd", file=sys.stderr)
        return 2

    cases = load_cases()
    if args.only:
        want = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in want]
    with cf.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda c: evaluate(c, args), cases))

    passed = sum(r["passed"] for r in results)
    rate = passed / max(len(results), 1)
    print(f"de-slop skill eval  mode={args.mode} model={args.model} "
          f"judge={'off' if args.no_judges else args.judge_model}")
    for r in results:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"  {mark}  {r['id']:<34} {r['decision']}")
        if r.get("error"):
            print(f"        error: {r['error']}")
        for c in r.get("checks", []):
            print(f"        check: {c}")
        for name, j in r.get("judges", {}).items():
            if not j.get("pass"):
                print(f"        {name} judge ({j.get('score', '?')}/10): "
                      + "; ".join(j.get("issues", []))[:300])
    print(f"\n  pass rate {passed}/{len(results)} = {rate:.2f}  "
          f"(gate >= {args.min_pass})")

    os.makedirs(_RESULTS, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(_RESULTS, f"{stamp}-{args.mode}-{args.model}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"args": vars(args), "pass_rate": rate, "results": results},
                  fh, indent=2)
    print(f"  results: {os.path.relpath(path, _ROOT)}")
    return 0 if rate >= args.min_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
