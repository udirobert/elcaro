"""Exercise publication checks in disposable Git repositories."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.check_publication import REQUIRED

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PRE_COMMIT_"))}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, env=env)

    def check(*args, **extra):
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts/check_publication.py"), *args],
            cwd=tmp_path,
            env={**env, **extra},
            capture_output=True,
            check=False,
        )

    git("init", "-q")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.invalid")
    (tmp_path / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
    for name in REQUIRED:
        path = tmp_path / os.fsdecode(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("source")
    git("add", "-A")
    git("commit", "-qm", "base")
    return git, check


def test_bulk_add_keeps_private_work_local(repo, tmp_path):
    git, check = repo
    for name in [
        "videos/loose.mp4",
        "videos/elcaro-openserv-social/draft.mp4",
        "videos/draft/index.html",
        "videos/elcaro-openserv-social/research/source.json",
        "docs/client.private.md",
        "submission/evidence.txt",
    ]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("not public")
    (tmp_path / "public.md").write_text("okay")
    git("add", "-A")
    assert git("diff", "--cached", "--name-only") == b"public.md\n"
    assert check().returncode == 0


def test_deletion_only_checks_index_not_disk(repo, tmp_path):
    git, check = repo
    name = "videos/elcaro-openserv-social/clip2.html"
    git("rm", "--cached", name)
    assert (tmp_path / name).exists()
    result = check()
    assert result.returncode == 1 and b"clip2.html" in result.stderr


def test_force_add_and_outgoing_history(repo, tmp_path):
    git, check = repo
    (tmp_path / ".git/info/exclude").write_text("/local-only/\n")
    path = tmp_path / "local-only" / "sensitive name.txt"
    path.parent.mkdir()
    path.write_text("private")
    git("add", "-f", str(path))
    blocked = check()
    assert blocked.returncode == 1 and b"ignored paths" in blocked.stderr
    assert b"sensitive name" not in blocked.stderr
    git("commit", "-qm", "bad intermediate")
    git("rm", "--cached", str(path))
    git("commit", "-qm", "clean tip")
    assert check().returncode == 0
    pushed = check(PRE_COMMIT_FROM_REF="HEAD~2", PRE_COMMIT_TO_REF="HEAD")
    assert pushed.returncode == 1 and b"Blocked outgoing commit" in pushed.stderr


@pytest.mark.parametrize(
    ("content", "label"),
    [
        ("Contact: person@corp.invalid.com", "non-example email"),
        ("/Users/fixture/work/", "local home path"),
        (r"C:\Users\fixture\work", "local home path"),
        ("Organization ID: `abcd-9876`", "operational ID"),
        ("[details](../docs/notes.private.md)", "private document reference"),
        ("[later](../submission/proof.zip)", "private document reference"),
        ("[DO NOT PUBLISH] pending review", "private marker"),
    ],
)
def test_staged_doc_not_worktree(repo, tmp_path, content, label):
    git, check = repo
    doc = tmp_path / "Team Notes.MD"
    doc.write_text(content + "\n")
    git("add", "--", doc.name)
    doc.write_text("contact: person@example.invalid\n")
    result = check()
    assert result.returncode == 1 and label.encode() in result.stderr
    assert content.encode() not in result.stderr and doc.name.encode() not in result.stderr
    git("add", "--", doc.name)
    doc.write_text(content)
    assert check().returncode == 0


def test_private_term_in_intermediate_commit(repo, tmp_path):
    git, check = repo
    (tmp_path / ".git/info/elcaro-private-terms").write_text("\nInternal.Project\n")
    doc = tmp_path / "release.txt"
    doc.write_text("INTERNAL.project\n")
    git("add", doc.name)
    git("commit", "-qm", "private line")
    result = check("--head")
    assert result.returncode == 1 and b"checkout-only term" in result.stderr
    assert b"internal.project" not in result.stderr.lower()
    doc.write_text("internalXproject: contact help@example.com\n")
    git("commit", "-qam", "clean tip")
    assert check("--head").returncode == 0
    assert check(PRE_COMMIT_FROM_REF="HEAD~2", PRE_COMMIT_TO_REF="HEAD").returncode == 1


def test_no_retroactive_block_and_rename_into_docs(repo, tmp_path):
    git, check = repo
    for name in ("legacy.md", "draft.bin"):
        (tmp_path / name).write_text("owner@corp.invalid.com\n")
    git("add", "-A")
    git("commit", "-qm", "historical")
    (tmp_path / "legacy.md").write_text("owner@corp.invalid.com\nnew text\n")
    git("add", "legacy.md")
    assert check().returncode == 0
    git("mv", "draft.bin", "published.rst")
    assert check().returncode == 1


def test_documented_glob_not_concrete_private_reference(repo, tmp_path):
    git, check = repo
    docs = tmp_path / "docs"
    docs.mkdir()
    note = docs / "guide.md"
    note.write_text("Keep local notes in `docs/*.private.md`.\n")
    git("add", "docs/guide.md")
    assert check().returncode == 0
    note.write_text("See docs/plan.private.md\n")
    git("add", "docs/guide.md")
    assert check().returncode == 1
