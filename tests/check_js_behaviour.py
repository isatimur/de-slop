#!/usr/bin/env python3
"""Guard: docs/slop.js must flag the same text the same way as flag_slop.py.

check_js_parity.py compares the rule inventory (names and weights). That missed
a behaviour split: the website turned curly apostrophes into straight ones
before scoring and the CLI did not, so "It’s worth noting" was a hedge on the
site and clean in the CLI. This test runs every corpus text through both
scanners, as written and with typographic quotes, and compares the hits.

Needs Node on PATH (GitHub's ubuntu runners have it). Without Node it fails:
a parity check that cannot run is not a pass.

Usage: python3 tests/check_js_behaviour.py
"""
import json
import os
import shutil
import subprocess
import sys
from collections import Counter

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))

from flag_slop import flag  # noqa: E402

_JS = r"""
const fs = require("fs");
const root = {};
new Function("window", fs.readFileSync(process.argv[1], "utf8")).call(root, root);
const texts = JSON.parse(fs.readFileSync(0, "utf8"));
const out = texts.map(t => root.HHSlop.flag(t).map(h => [h.line, h.type]));
process.stdout.write(JSON.stringify(out));
"""


def curly(text):
    """Typeset a text the way an editor or word processor would."""
    out, double_open = [], True
    for i, ch in enumerate(text):
        if ch == "'":
            prev = text[i - 1] if i else " "
            out.append("‘" if prev.isspace() or prev in "([" else "’")
        elif ch == '"':
            out.append("“" if double_open else "”")
            double_open = not double_open
        else:
            out.append(ch)
    return "".join(out)


def corpus_texts():
    texts = []
    for name in ("clean.jsonl", "slop.jsonl", "overcorrection.jsonl"):
        with open(os.path.join(_ROOT, "tests", "corpus", name), encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    texts.append(json.loads(line)["text"])
    return texts


def js_hits(texts):
    node = shutil.which("node")
    if not node:
        raise SystemExit("FAIL: node not found; behaviour parity cannot run")
    p = subprocess.run([node, "-e", _JS, os.path.join(_ROOT, "docs", "slop.js")],
                       input=json.dumps(texts), capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"FAIL: node exited {p.returncode}: {p.stderr[-500:]}")
    return json.loads(p.stdout)


def main():
    base = corpus_texts()
    texts = base + [curly(t) for t in base]
    n_typeset = sum(1 for t in base if curly(t) != t)
    js = js_hits(texts)
    problems = []
    for text, jh in zip(texts, js):
        ph = Counter((h["line"], h["type"]) for h in flag(text))
        if ph != Counter(tuple(x) for x in jh):
            problems.append(f"  {text[:70]!r}\n    python {sorted(ph.elements())}\n"
                            f"    js     {sorted(tuple(x) for x in jh)}")
    # Typesetting must not change what either scanner finds. Hits compare by
    # line and type; spans differ only in the quote marks themselves.
    n = len(base)
    for i, t in enumerate(base):
        straight = Counter((h["line"], h["type"]) for h in flag(t))
        typeset = Counter((h["line"], h["type"]) for h in flag(texts[n + i]))
        if straight != typeset:
            problems.append(f"  python, typeset {t[:60]!r}\n    straight {sorted(straight.elements())}"
                            f"\n    typeset  {sorted(typeset.elements())}")
        if Counter(map(tuple, js[i])) != Counter(map(tuple, js[n + i])):
            problems.append(f"  js, typeset {t[:60]!r}")
    print(f"behaviour parity: {len(texts)} texts ({len(base)} corpus + "
          f"{len(base)} typeset, {n_typeset} of them changed by typesetting)")
    if problems:
        print(f"FAIL: {len(problems)} text(s) flagged differently:")
        print("\n".join(problems[:20]))
        return 1
    print("OK: python and js flag every text identically")
    return 0


if __name__ == "__main__":
    sys.exit(main())
