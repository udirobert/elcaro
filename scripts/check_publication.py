"""Check the staged tree or outgoing commits, including deletion-only commits."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

SOURCE = b"videos/elcaro-openserv-social/"
REQUIRED = {
    SOURCE + name
    for name in (
        b"capture.js",
        b"clip.html",
        b"clip2.html",
        b"make_audio.py",
        b"assets/base-logo.svg",
        b"assets/openserv-icon.png",
        b"assets/satoshi-400.woff2",
        b"assets/satoshi-500.woff2",
        b"assets/satoshi-700.woff2",
        b"assets/satoshi-900.woff2",
    )
}


DOCS = tuple(f":(icase)*.{ext}" for ext in ("md", "mdx", "rst", "adoc", "txt", "html", "htm"))
ADDRESS = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@((?:[a-z0-9-]{1,63}\.)+[a-z]{2,63})\b", re.I)
EXAMPLES = ("example.com", "example.org", "example.net", "invalid", "test", "example", "localhost")
DOC_RULES = {
    "local home path": re.compile(r"(?:/(?:Users|home)/|[a-z]:[\\/]Users[\\/])[\w.-]+[\\/]", re.I),
    "operational ID": re.compile(
        r"\b(?:org(?:ani[sz]ation)?|tenant|workspace|account)[ _-]?id\b[\x60\x22\x27* ]*[:=]"
        r"[\x60\x22\x27* ]*[a-z0-9_-]{8,}",
        re.I,
    ),
    "private document reference": re.compile(
        r"(?<!\*)\.private\.md\b|\]\(<?(?:\.{1,2}/|/)*"
        r"(?:submission/|(?:docs/)?(?:ops|hackathon-tracker)\.md\b)",
        re.I,
    ),
    "private marker": re.compile(r"\[(?:private|internal only|do not publish)\]", re.I),
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])  # noqa: S607


def private_terms() -> tuple[str, ...]:
    # Checkout-only literals must never become part of the public policy.
    path = Path(
        os.fsdecode(git("rev-parse", "--git-path", "info/elcaro-private-terms").rstrip(b"\n"))
    )
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return ()
    return tuple(line.strip().casefold() for line in lines if line.strip())


def check_documents(revision: str | None = None) -> bool:
    args = (
        ("diff-tree", "--root", "--diff-merges=first-parent", "-p", "--no-commit-id", revision)
        if revision
        else ("diff", "--cached")
    )
    # A custom added-line prefix avoids confusing +++ file headers with user text.
    patch = git(
        *args,
        "--no-color",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--text",
        "--unified=0",
        "--output-indicator-new=>",
        "--",
        *DOCS,
    )
    terms = private_terms()
    findings: set[str] = set()
    for row in patch.split(b"\n"):
        if not row.startswith(b">"):
            continue
        line = row[1:].decode("utf-8", "replace").casefold()
        if any(term in line for term in terms):
            findings.add("checkout-only term")
        for label, rule in DOC_RULES.items():
            if rule.search(line):
                findings.add(label)
        for domain in ADDRESS.findall(line):
            if not any(domain == end or domain.endswith("." + end) for end in EXAMPLES):
                findings.add("non-example email")
    if findings:
        print(
            "Blocked: review added documentation locally (" + ", ".join(sorted(findings)) + ").",
            file=sys.stderr,
        )
    return not findings


def check_tree(revision: str | None = None) -> bool:
    rows = git("ls-tree", "-rz", revision) if revision else git("ls-files", "--stage", "-z")
    files = {}
    for row in rows.split(b"\0"):
        if row:
            meta, name = row.split(b"\t", 1)
            files[name] = meta.split()[0]
    missing = [p for p in REQUIRED if files.get(p) not in (b"100644", b"100755")]
    if missing:
        print(
            "Blocked: required OpenServ source missing or replaced. See README.",
            file=sys.stderr,
        )
        for path in sorted(missing):
            print("  " + path.decode("ascii"), file=sys.stderr)
    # Only repository and checkout exclusions matter; personal global ignores vary.
    proc = subprocess.run(
        [  # noqa: S607
            "git",
            "-c",
            f"core.excludesFile={os.devnull}",
            "check-ignore",
            "--no-index",
            "--stdin",
            "-z",
        ],
        input=b"".join(p + b"\0" for p in files),
        stdout=subprocess.PIPE,
        check=False,
    )
    if proc.returncode not in (0, 1):
        proc.check_returncode()
    if proc.stdout:
        print(
            "Blocked: ignored paths in publication. Inspect locally with "
            "git ls-files -ci --exclude-standard.",
            file=sys.stderr,
        )
    return not missing and not proc.stdout and check_documents(revision)


def main() -> int:
    if sys.argv[1:] == ["--head"]:
        return 0 if check_tree("HEAD") else 1
    start = os.environ.get("PRE_COMMIT_FROM_REF")
    end = os.environ.get("PRE_COMMIT_TO_REF")
    if start and end:
        # An intermediate commit can publish a private file even if a later one removes it.
        for rev in git("rev-list", f"{start}..{end}").decode("ascii").splitlines():
            if not check_tree(rev):
                print(f"Blocked outgoing commit {rev}.", file=sys.stderr)
                return 1
        return 0
    return 0 if check_tree() else 1


if __name__ == "__main__":
    raise SystemExit(main())
