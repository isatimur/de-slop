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
const out = texts.map(t => root.HHSlop.flag(t).map(h => [h.line, h.type, h.span]));
process.stdout.write(JSON.stringify(out));
"""

# The corpus is one line per text, so it cannot show a line number moving.
# These can: typeset marks on earlier lines, the hits on a later one.
_MULTILINE = [
    ("We shipped the parser on Monday.\n\nThe team’s tests came first.\n"
     "It’s worth noting that “in today’s fast-paced world” this matters.",
     [(4, "hedge", "It's worth noting"),
      (4, "stakes", "in today's fast-paced world")]),
    ("“Quoted opening,” she said.\r\nIt’s worth noting that it held.",
     [(2, "hedge", "It's worth noting")]),
]


def hit_key(h):
    """A hit as (line, type, span). Both scanners report spans in straight form."""
    return (h["line"], h["type"], h["span"])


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


def corpus_rows():
    """Every corpus row as (text, expected types). Only slop rows expect types."""
    rows = []
    for name in ("clean.jsonl", "slop.jsonl", "overcorrection.jsonl"):
        with open(os.path.join(_ROOT, "tests", "corpus", name), encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    row = json.loads(line)
                    rows.append((row["text"], row["expect"] if name == "slop.jsonl" else []))
    return rows


def corpus_texts():
    return [text for text, _ in corpus_rows()]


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
    rows = corpus_rows()
    base = [text for text, _ in rows]
    multi = [text for text, _ in _MULTILINE]
    texts = base + [curly(t) for t in base] + multi
    n_typeset = sum(1 for t in base if curly(t) != t)
    js = [Counter(map(tuple, hits)) for hits in js_hits(texts)]
    py = [Counter(hit_key(h) for h in flag(t)) for t in texts]
    problems = []
    # A check that compares nothing passes; refuse to.
    if not base or not n_typeset or not any(py) or not any(js):
        raise SystemExit(f"FAIL: nothing to compare ({len(base)} texts, "
                         f"{n_typeset} typeset, hits: python {sum(map(len, py))}, "
                         f"js {sum(map(len, js))})")
    # 1. Both scanners report the same hits, spans included, for every text.
    for text, ph, jh in zip(texts, py, js):
        if ph != jh:
            problems.append(f"  {text[:70]!r}\n    python {sorted(ph.elements())}\n"
                            f"    js     {sorted(jh.elements())}")
    # 2. Typesetting changes nothing either scanner finds. Spans come back in
    #    straight form, so typed and typeset hits are equal, spans included.
    n = len(base)
    for i, t in enumerate(base):
        for name, hits in (("python", py), ("js", js)):
            if hits[i] != hits[n + i]:
                problems.append(f"  {name}, typeset {t[:60]!r}\n"
                                f"    straight {sorted(hits[i].elements())}\n"
                                f"    typeset  {sorted(hits[n + i].elements())}")
    # 3. The JS scanner finds what the corpus expects on its own, so a bug
    #    shared by both scanners cannot hide behind their agreement.
    for (text, expect), jh in zip(rows, js):
        missing = set(expect) - {key[1] for key in jh}
        if missing:
            problems.append(f"  js misses {sorted(missing)} in {text[:60]!r}")
    # 4. Line numbers survive typeset marks on earlier lines.
    for (text, want), ph, jh in zip(_MULTILINE, py[2 * n:], js[2 * n:]):
        for name, hits in (("python", ph), ("js", jh)):
            if hits != Counter(want):
                problems.append(f"  {name}, multi-line {text[:40]!r}\n"
                                f"    want {sorted(want)}\n    got  {sorted(hits.elements())}")
    print(f"behaviour parity: {len(texts)} texts ({len(base)} corpus + "
          f"{len(base)} typeset, {n_typeset} of them changed by typesetting, "
          f"{len(multi)} multi-line)")
    if problems:
        print(f"FAIL: {len(problems)} text(s) flagged differently:")
        print("\n".join(problems[:20]))
        return 1
    print("OK: python and js flag every text identically")
    return 0


if __name__ == "__main__":
    sys.exit(main())
