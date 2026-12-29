#!/usr/bin/env python3
import os
import re
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))

from build_adapters import PLUGIN_MIRROR  # noqa: E402

SKILL_DIR = "skills/de-slop"
ONLY_SKILL_MD = SKILL_DIR + "/SKILL.md"
README = "README.md"
SITE = "docs/index.html"
SITE_ROOT = "docs"

REF = r"(?:main|v\d+\.\d+\.\d+)"
REPO_URL = re.compile(
    r"https://(?:github\.com/isatimur/de-slop/(?:blob|tree|raw)/" + REF +
    r"|raw\.githubusercontent\.com/isatimur/de-slop/" + REF +
    r")/([^\s\"'<>)#?;]+)")
FETCHED_REF = re.compile(
    r"raw\.githubusercontent\.com/isatimur/de-slop/([^/\s]+)/"
    r"|git clone\b[^&|;]*?--branch\s+(\S+)"
    r"|(git clone\b(?![^&|;]*--branch)[^&|;]*github\.com/isatimur/de-slop)")
UNPINNED_PACKAGE = re.compile(r"git\+https?://")
MARKDOWN_LINK = re.compile(r"\]\(([^)\s]+)")
MARKDOWN_REFERENCE = re.compile(r"^\[[^\]]+\]:\s*(\S+)", re.M)
HTML_LINK = re.compile(r"(?:href|src)=[\"']([^\"']+)[\"']")
HTML_TAG = re.compile(r"<[^>]+>")

USER_FILE = r"[\"']?[^\s\"'|;&]*(?:AGENTS|GEMINI)\.md[\"']?"
OVERWRITES = [
    re.compile(r"(?<!>)>(?!>)\|?\s*" + USER_FILE),
    re.compile(r"(?:\s-[A-Za-z]*o|--output)[\s=]+" + USER_FILE),
    re.compile(r"\btee\s+(?!-a\b|--append\b)" + USER_FILE),
    re.compile(r"\b(?:cp|mv)\s[^|;&#]*" + USER_FILE),
    re.compile(r"\bcurl\b[^|;&]*(?:\s-[A-Za-z]*O|--remote-name)[^|;&]*"
               r"(?:AGENTS|GEMINI)\.md"),
]
WHOLE_REPO_CLONES = [
    re.compile(r"\bclone\b[^&|;]*\.claude/skills"),
    re.compile(r"-C\s+\S*\.claude/skills\S*\s+clone\b"),
    re.compile(r"\bcd\s[^&|;]*\.claude/skills[^&|;]*(?:&&|;)[^&|;]*\bclone\b"),
]
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
CURL_CALL = re.compile(r"\bcurl\s(?:\"[^\"]*\"|'[^']*'|[^|&;}\n])*")
CURL_FETCHES = re.compile(r"https?://|\$|(?<!\S)-")
CURL_FAILS_ON_ERROR = re.compile(
    r"(?<!\S)(?:-[A-Za-z]*f[A-Za-z]*|--fail(?:-with-body)?)(?!\S)")


def tracked_files():
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=_ROOT, check=True, capture_output=True, text=True).stdout
    return [p for p in listing.splitlines()
            if os.path.exists(os.path.join(_ROOT, p))]


def check_skill_location(files):
    found = sorted(p for p in files if os.path.basename(p) == "SKILL.md")
    if found == [ONLY_SKILL_MD]:
        return []
    return [f"SKILL.md must exist only at {ONLY_SKILL_MD}; found {found}"]


def check_installed_file_set(files):
    prefix = SKILL_DIR + "/"
    expected = {"SKILL.md"} | set(PLUGIN_MIRROR)
    actual = {p[len(prefix):] for p in files if p.startswith(prefix)}
    problems = [f"{SKILL_DIR}/{p}: not part of the install, remove it"
                for p in sorted(actual - expected)]
    problems += [f"{SKILL_DIR}/{p}: missing"
                 for p in sorted(expected - actual)]
    return problems


def is_local_link(target):
    return not re.match(r"[a-z][a-z0-9+.-]*:|#|//", target, re.I)


def local_path(target):
    return target.split("#")[0].split("?")[0]


def exists_in_repo(path):
    return os.path.exists(os.path.join(_ROOT, path.rstrip("/")))


def exists_on_site(path):
    base = os.path.normpath(os.path.join(SITE_ROOT, path.lstrip("/")))
    if not (base + os.sep).startswith(SITE_ROOT + os.sep):
        return False
    return any(os.path.exists(os.path.join(_ROOT, candidate))
               for candidate in (base, base + ".html",
                                 os.path.join(base, "index.html")))


def check_links(doc, text):
    missing = {t for t in REPO_URL.findall(text) if not exists_in_repo(t)}
    local = {local_path(t) for t in HTML_LINK.findall(text) if is_local_link(t)}
    if doc == SITE:
        missing |= {t for t in local if t and not exists_on_site(t)}
    else:
        local |= {local_path(t)
                  for t in MARKDOWN_LINK.findall(text)
                  + MARKDOWN_REFERENCE.findall(text) if is_local_link(t)}
        missing |= {t for t in local if t and not exists_in_repo(t)}
    return [f"{doc}: link to {t}, which is not in the repo"
            for t in sorted(missing)]


def shell_commands(doc, text):
    if doc == SITE:
        text = HTML_TAG.sub("", text)
    plain = text.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
    joined = re.sub(r"\\\n\s*", " ", plain)
    return [line.strip() for line in joined.splitlines()]


def curl_calls_without_fail(line):
    return [call for call in CURL_CALL.findall(line)
            if CURL_FETCHES.search(call)
            and not CURL_FAILS_ON_ERROR.search(QUOTED.sub('""', call))]


def release_tag():
    with open(os.path.join(_ROOT, "pyproject.toml"), encoding="utf-8") as fh:
        return "v" + re.search(r'^version\s*=\s*"([^"]+)"', fh.read(), re.M).group(1)


def unpinned_fetches(line, tag):
    found = []
    for raw_ref, clone_ref, bare_clone in FETCHED_REF.findall(line):
        ref = raw_ref or clone_ref
        if bare_clone or ref != tag:
            found.append(ref or "the default branch")
    return found


def check_commands(doc, text):
    problems = []
    tag = release_tag()
    for line in shell_commands(doc, text):
        problems += [f"{doc}: fetches {ref}, pin it to the release tag {tag}: "
                     f"{line}" for ref in unpinned_fetches(line, tag)]
        if UNPINNED_PACKAGE.search(line):
            problems.append(f"{doc}: installs a package from a git URL, "
                            f"use the PyPI release: {line}")
        if any(p.search(line) for p in WHOLE_REPO_CLONES):
            problems.append(f"{doc}: clones the whole repo into "
                            f".claude/skills: {line}")
        if any(p.search(line) for p in OVERWRITES):
            problems.append(f"{doc}: overwrites the user's AGENTS.md or "
                            f"GEMINI.md, append instead: {line}")
        problems += [f"{doc}: curl without -f saves an error page as the "
                     f"file: {call}" for call in curl_calls_without_fail(line)]
    return problems


def main():
    files = tracked_files()
    problems = check_skill_location(files) + check_installed_file_set(files)
    for doc in (README, SITE):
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
