"""Check the staged tree or outgoing commits, including deletion-only commits."""

from __future__ import annotations

import os
import subprocess
import sys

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


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])  # noqa: S607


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
    return not missing and not proc.stdout


def main() -> int:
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
