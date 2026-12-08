"""Tests for the assistant-attribution guard.

The guard must fail a commit when its message, author/committer identity or
tree carries the assistant watermark, while ignoring commits outside the
requested range so an old watermark cannot be reintroduced by a clean commit.
"""
import os
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "_tools" / "check_attribution.py"


def _env(repo, **overrides):
    env = os.environ.copy()
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(repo.parent),
        "GIT_AUTHOR_NAME": "Test Author",
        "GIT_AUTHOR_EMAIL": "author@example.com",
        "GIT_COMMITTER_NAME": "Test Committer",
        "GIT_COMMITTER_EMAIL": "committer@example.com",
    })
    env.update(overrides)
    return env


def git(repo, *args, **overrides):
    proc = subprocess.run(
        ["git", "-C", str(repo)] + list(args),
        capture_output=True,
        text=True,
        env=_env(repo, **overrides),
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def init_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / "README.md").write_text("clean\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-q", "-m", "initial")
    return repo


def guard(repo, *args):
    return subprocess.run(
        [sys.executable, str(TOOL)] + list(args),
        cwd=str(repo),
        capture_output=True,
        text=True,
        env=_env(repo),
    )


def commit_empty(repo, message, **overrides):
    git(repo, "commit", "-q", "--allow-empty", "-m", message, **overrides)


def test_clean_history_passes(tmp_path):
    repo = init_repo(tmp_path)
    result = guard(repo, "--rev", "HEAD")
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout


def test_generated_with_trailer_fails(tmp_path):
    repo = init_repo(tmp_path)
    commit_empty(
        repo,
        "add feature\n\nGenerated with Codebuff\n"
        "Co-Authored-By: Codebuff <noreply@codebuff.com>",
    )
    result = guard(repo, "--range", "HEAD^..HEAD")
    assert result.returncode == 1
    assert "commit message" in result.stderr


def test_coauthor_trailer_alone_fails(tmp_path):
    repo = init_repo(tmp_path)
    commit_empty(
        repo,
        "add feature\n\nCo-Authored-By: Codebuff <noreply@codebuff.com>",
    )
    result = guard(repo, "--range", "HEAD^..HEAD")
    assert result.returncode == 1
    assert "commit message" in result.stderr


def test_author_identity_fails(tmp_path):
    repo = init_repo(tmp_path)
    commit_empty(
        repo,
        "clean message",
        GIT_AUTHOR_NAME="Codebuff",
        GIT_AUTHOR_EMAIL="bot@example.com",
    )
    result = guard(repo, "--range", "HEAD^..HEAD")
    assert result.returncode == 1
    assert "author name" in result.stderr


def test_committer_identity_fails(tmp_path):
    repo = init_repo(tmp_path)
    commit_empty(
        repo,
        "clean message",
        GIT_COMMITTER_NAME="CodeBath",
        GIT_COMMITTER_EMAIL="bot@example.com",
    )
    result = guard(repo, "--range", "HEAD^..HEAD")
    assert result.returncode == 1
    assert "committer name" in result.stderr


def test_file_content_fails(tmp_path):
    repo = init_repo(tmp_path)
    (repo / "NOTES.md").write_text("Generated with CodeBuff\n", encoding="utf-8")
    git(repo, "add", "NOTES.md")
    git(repo, "commit", "-q", "-m", "add notes")
    result = guard(repo, "--range", "HEAD^..HEAD")
    assert result.returncode == 1
    assert "NOTES.md" in result.stderr


def test_range_excludes_older_watermark(tmp_path):
    repo = init_repo(tmp_path)
    commit_empty(repo, "Generated with Codebuff")
    commit_empty(repo, "clean follow-up")
    assert guard(repo, "--range", "HEAD^..HEAD").returncode == 0
    assert guard(repo, "--rev", "HEAD").returncode == 1


def test_guard_fixture_path_is_exempt(tmp_path):
    repo = init_repo(tmp_path)
    fixture = repo / "tests" / "test_attribution_guard.py"
    fixture.parent.mkdir()
    fixture.write_text("# Codebuff fixture\n", encoding="utf-8")
    git(repo, "add", "tests/test_attribution_guard.py")
    git(repo, "commit", "-q", "-m", "add guard tests")
    assert guard(repo, "--range", "HEAD^..HEAD").returncode == 0
