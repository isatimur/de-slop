#!/usr/bin/env python3
"""Guard: the skill eval's report parser and flag checks, offline.

evals/skill_eval.py needs a model to run, so CI never ran it, and two bugs in
its matcher went unseen: "**Flags:** None; possible synonym cycling" counted as
no flag, and a body line starting "Flags are…" split the report. This test runs
parse_report and deterministic() on canned reports. No model, no network.

Usage: python3 tests/check_skill_eval.py
"""
import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "evals"))

import skill_eval as se  # noqa: E402

CANT_REACH = ("reach(ed)? (the )?strong|(get|make it) to (the )?strong"
              "|stays? below (the )?strong")


def report(flags, text="Plain text.", log="- nothing changed"):
    return (f"## Humanized text\n{text}\n\n## Change log\n{log}\n\n"
            f"## Flags\n{flags}\n")


def fails(case, raw):
    base = {"input": "Plain text.", "decision": "unchanged"}
    base.update(case)
    return se.deterministic(base, se.parse_report(raw))


CHECKS = []


def check(name):
    def wrap(fn):
        CHECKS.append((name, fn))
        return fn
    return wrap


@check("'None.' is no flag")
def _():
    for none in ("None.", "none", "- None", "No flags.", "N/A", "Nothing to flag."):
        assert not se._flag_raised(se.parse_report(report(none))), none


@check("'None; …' with a real flag after it is a flag")
def _():
    for raw in (report("None; possible synonym cycling: scheduler / engine"),
                "**Humanized text:** Plain text.\n**Change log:** -\n"
                "**Flags:** None; possible synonym cycling: a / b\n"):
        r = se.parse_report(raw)
        assert r["parsed"], raw
        assert se._flag_raised(r), r["flags"]


@check("a body line starting with 'Flags' is not a heading")
def _():
    r = se.parse_report(report("possible synonym cycling",
                               text="Flags are rare here.\nThe rest holds."))
    assert r["parsed"]
    assert "Flags are rare here." in r["humanized"], r["humanized"]
    assert r["flags"] == "possible synonym cycling", r["flags"]


@check("text on the heading line belongs to the section")
def _():
    r = se.parse_report("**Humanized text:** A.\n**Change log:** B.\n**Flags:** C.\n")
    assert (r["humanized"], r["changelog"], r["flags"]) == ("A.", "B.", "C."), r


@check("must_not_flag catches the flag in any of its wordings")
def _():
    case = {"must_not_flag": [CANT_REACH]}
    for flag in ("couldn't reach strong — may need a real claim",
                 "could not reach **strong**",
                 "couldn’t reach the strong band",
                 "could not get to strong",
                 "the paragraph stays below the strong band"):
        assert fails(case, report(flag)), flag
    for flag in ("tell inside quoted speech: \"it's worth noting\"",
                 "possible synonym cycling: scheduler / orchestration engine"):
        assert not fails(case, report(flag)), flag


@check("must_flag requires each pattern")
def _():
    case = {"decision": "flag", "must_flag": ["game.?changer", "cutting.?edge"]}
    assert not fails(case, report("tells inside quotes: “game-changer”, “cutting-edge”"))
    missing = fails(case, report("unsourced figure: 300 ms"))
    assert len(missing) == 2, missing


@check("emphasis is stripped from flags, underscores are kept")
def _():
    assert se._plain("**reach** `strong`") == "reach strong"
    assert se._plain("rename snake_case") == "rename snake_case"


@check("every case in cases.jsonl compiles its flag patterns")
def _():
    import re
    with open(os.path.join(_ROOT, "evals", "cases.jsonl"), encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    assert cases
    for c in cases:
        for pat in c.get("must_flag", []) + c.get("must_not_flag", []):
            re.compile(pat)


def main():
    bad = 0
    for name, fn in CHECKS:
        try:
            fn()
            print(f"  ok    {name}")
        except Exception as e:  # an assertion, or a crash in the code under test
            bad += 1
            print(f"  FAIL  {name}: {type(e).__name__}: {e}")
    print(f"skill eval checks: {len(CHECKS) - bad}/{len(CHECKS)} pass")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
