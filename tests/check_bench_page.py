#!/usr/bin/env python3
"""Guard: evals/bench.py can still regenerate docs/benchmarks.html.

Renders two synthetic contestants into a temp copy of the page, offline, and
checks that the markers survive, the rows and cards appear, and a second
render changes nothing. The real page is never written.

Usage: python3 tests/check_bench_page.py
"""
import os
import shutil
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "evals"))

import bench  # noqa: E402


def _row(i, decision, passed, checks=(), flag_judge=True):
    return {"id": f"c{i}", "decision": decision, "passed": passed,
            "checks": list(checks), "skill_fired": True,
            "judges": {"fidelity": {"pass": flag_judge, "score": 9},
                       "editor": {"pass": passed, "score": 8}},
            "reader": {"score": 8}, "usage": {"cost": 0.04, "turns": 3, "secs": 5}}


def main():
    skill = [_row(0, "reword", True), _row(1, "flag", True),
             _row(2, "unchanged", False, ["strong prose was changed (similarity 0.8)"])]
    base = [_row(0, "reword", False), _row(1, "flag", False,
                                           ["expected a flag; Flags section is empty"]),
            _row(2, "unchanged", True)]
    sums = [bench.summarise("de-slop", skill), bench.summarise("baseline", base)]
    meta = {"date": "2026-01-01", "model": "sonnet", "judge_model": "sonnet",
            "version": "9.9.9", "notes": ["Footprint: one `x` <note>"]}

    tmp = tempfile.mkdtemp()
    try:
        page = os.path.join(tmp, "benchmarks.html")
        shutil.copy(bench._PAGE, page)
        bench.write_page(sums, meta, path=page)
        html = open(page, encoding="utf-8").read()
        bench.write_page(sums, meta, path=page)
        again = open(page, encoding="utf-8").read()
    finally:
        shutil.rmtree(tmp)

    problems = []
    for region in ("meta", "results", "notes"):
        if html.count(f"<!-- bench:{region} -->") != 1 or \
                html.count(f"<!-- /bench:{region} -->") != 1:
            problems.append(f"markers for '{region}' lost or duplicated")
    for needle in ("de-slop v9.9.9", "Pass (of 3)", 'class="us"', 'class="base"',
                   "no skill (baseline)", "Changed 1 of 1 already-good texts",
                   "Raised a flag in 1 of 1 hollow cases",
                   "Every skill beats the no-skill baseline",
                   "<li><b>Footprint.</b> one <code>x</code> &lt;note&gt;</li>"):
        if needle not in html:
            problems.append(f"missing: {needle}")
    if html.count('<div class="card">') != 1:
        problems.append("expected exactly one card (baseline gets none)")
    if html != again:
        problems.append("second render changed the page (not idempotent)")

    if problems:
        print("bench page check FAILED:\n  " + "\n  ".join(problems))
        return 1
    print("bench page check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
