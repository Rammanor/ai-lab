"""Run scripts/close_linked_issues.sh with a fake gh."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "close_linked_issues.sh"

FAKE_GH = """#!/usr/bin/env bash
case "$*" in
  "pr view"*) echo "$STATE" ;;
  "api graphql"*) echo "$ISSUES" ;;
  "api -X DELETE "*/labels/*) ;;
  *dependencies/blocking*) echo "[]" ;;
  *requested_reviewers*) echo "$REVIEWERS" ;;
  "issue close"*) echo "$3" >> "$CLOSED" ;;
  *) exit 1 ;;
esac
"""


@pytest.fixture
def run(tmp_path):
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    closed = tmp_path / "closed"

    def run(state, reviewers=0, issues="7\n8"):
        env = os.environ | {
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "GITHUB_REPOSITORY": "owner/repo",
            "STATE": state,
            "REVIEWERS": str(reviewers),
            "ISSUES": issues,
            "CLOSED": str(closed),
            "TRIES": "2",
            "DELAY": "0",
        }
        result = subprocess.run(
            [SCRIPT, "5"], env=env, capture_output=True, text=True, check=False
        )
        assert result.returncode == 0, result.stderr
        return result.stdout, closed.read_text().split() if closed.exists() else []

    return run


def test_closes_the_linked_issues_of_a_merged_pr(run):
    assert run("MERGED")[1] == ["7", "8"]


@pytest.mark.parametrize("state", ["CLOSED", "OPEN"])
def test_closes_nothing_unless_merged(run, state):
    assert run(state)[1] == []


def test_does_not_wait_for_a_requested_review(run):
    output, closed = run("OPEN", reviewers=1)

    assert "waiting for a review" in output
    assert closed == []
