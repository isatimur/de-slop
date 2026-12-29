#!/usr/bin/env python3
import os
import re
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))

from build_adapters import PLUGIN_MIRROR  # noqa: E402

SKILL_DIR = os.path.join("skills", "de-slop")
ONLY_SKILL_MD = os.path.join(SKILL_DIR, "SKILL.md")
INSTALL_DOCS = ["README.md", os.path.join("docs", "index.html")]
REPO_URL = re.compile(
    r"https://(?:github\.com/isatimur/de-slop/(?:blob|tree)/main"
    r"|raw\.githubusercontent\.com/isatimur/de-slop/main)/([^\s\"'<>)#?;]+)")
MARKDOWN_LINK = re.compile(r"\]\(([^)\s]+)\)")
OVERWRITING_REDIRECT = re.compile(r"(?<=\s)>\s*(?:AGENTS|GEMINI)\.md")


def tracked_files():
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=_ROOT, check=True, capture_output=True, text=True).stdout
    return [p for p in listing.splitlines()
            if os.path.exists(os.path.join(_ROOT, p))]


def skill_md_files(files):
    return sorted(p for p in files if os.path.basename(p) == "SKILL.md")


def installed_files(files):
    prefix = SKILL_DIR.replace(os.sep, "/") + "/"
    return {p[len(prefix):] for p in files if p.startswith(prefix)}


def check_skill_location(files):
    found = skill_md_files(files)
    if found == [ONLY_SKILL_MD.replace(os.sep, "/")]:
        return []
    return [f"SKILL.md must exist only at {ONLY_SKILL_MD}; found {found}"]


def check_installed_file_set(files):
    expected = {"SKILL.md"} | set(PLUGIN_MIRROR)
    actual = installed_files(files)
    problems = [f"{SKILL_DIR}/{p}: not part of the install, remove it"
                for p in sorted(actual - expected)]
    problems += [f"{SKILL_DIR}/{p}: missing"
                 for p in sorted(expected - actual)]
    return problems


def is_local_link(target):
    return not re.match(r"[a-z][a-z0-9+.-]*:|#|//", target, re.I)


def check_links(doc, text):
    targets = set(REPO_URL.findall(text))
    if doc.endswith(".md"):
        targets |= {t.split("#")[0] for t in MARKDOWN_LINK.findall(text)
                    if is_local_link(t)}
    return [f"{doc}: link to {t}, which is not in the repo"
            for t in sorted(targets)
            if t and not os.path.exists(os.path.join(_ROOT, t.rstrip("/")))]


def shell_commands(text):
    plain = text.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
    joined = re.sub(r"\\\n\s*", " ", plain)
    return [line.strip() for line in joined.splitlines()]


def check_commands(doc, text):
    problems = []
    for line in shell_commands(text):
        if "git clone" in line and re.search(
                r"git clone[^&|;]*\.claude/skills", line):
            problems.append(f"{doc}: clones the whole repo into "
                            f".claude/skills: {line}")
        if OVERWRITING_REDIRECT.search(line):
            problems.append(f"{doc}: overwrites the user's file, "
                            f"use >> instead: {line}")
        for curl in re.findall(r"curl\s+[^|;&}]*https?://\S+", line):
            flags = re.findall(r"(?<!\S)-([A-Za-z]+)", curl)
            if not any("f" in f for f in flags):
                problems.append(f"{doc}: curl without -f saves an error "
                                f"page as the file: {curl}")
    return problems


def main():
    files = tracked_files()
    problems = check_skill_location(files) + check_installed_file_set(files)
    for doc in INSTALL_DOCS:
        with open(os.path.join(_ROOT, doc), encoding="utf-8") as fh:
            text = fh.read()
        problems += check_links(doc, text)
        problems += check_commands(doc, text)
    if problems:
        print("install surface check FAILED:")
        for p in problems:
            print(f"  {p}")
        return 1
    print("install surface OK — one SKILL.md, "
          f"{len(PLUGIN_MIRROR) + 1} installed files, links and commands clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
