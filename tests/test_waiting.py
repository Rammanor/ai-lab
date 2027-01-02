"""Run scripts/waiting.py with a fake gh."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "waiting.py"

# Records label changes and answers the two reads from fixtures.
FAKE_GH = f"""#!{sys.executable}
import os, sys
args = sys.argv[1:]
if args[:2] == ["api", "graphql"]:
    print(os.environ["PR"])
elif args[:2] == ["api", "-X"]:
    with open(os.environ["CALLS"], "a") as calls:
        calls.write(f"{{args[2]}} {{args[3]}}\\n")
    if args[2] == "DELETE" and os.environ["DELETE_ERROR"]:
        sys.exit(os.environ["DELETE_ERROR"])
else:
    print(os.environ["PULLS"])
"""

ADD = "POST repos/owner/repo/issues/{}/labels"
CLEAR = "DELETE repos/owner/repo/issues/{}/labels/Waiting%20approval"


def pr(state="OPEN", reviews=0, resolved=(), repo="owner/repo"):
    return {
        "state": state,
        "reviewRequests": {"totalCount": reviews},
        "reviewThreads": {"nodes": [{"isResolved": value} for value in resolved]},
        "closingIssuesReferences": {
            "nodes": [{"number": 7, "repository": {"nameWithOwner": repo}}]
        },
    }


@pytest.fixture
def run(tmp_path):
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    calls = tmp_path / "calls"

    def run(command, number, pull=None, branches=(), delete_error="", code=0):
        env = os.environ | {
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "GITHUB_REPOSITORY": "owner/repo",
            "CALLS": str(calls),
            "PR": json.dumps({"data": {"repository": {"pullRequest": pull}}}),
            "PULLS": json.dumps([{"head": {"ref": name}} for name in branches]),
            "DELETE_ERROR": delete_error,
        }
        result = subprocess.run(
            [sys.executable, str(SCRIPT), command, str(number)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == code, result.stderr
        return calls.read_text().splitlines() if calls.exists() else []

    return run


def test_add_and_clear(run):
    run("add", 5)

    assert run("clear", 5) == [ADD.format(5), CLEAR.format(5)]


def test_clearing_an_absent_label_is_fine(run):
    run("clear", 5, delete_error="gh: Label does not exist (HTTP 404)")


def test_other_errors_are_not_hidden(run):
    run("clear", 5, delete_error="gh: Forbidden (HTTP 403)", code=1)


@pytest.mark.parametrize("branches", [[], ["claude/issue-55-other"], ["5-mine"]])
def test_coder_without_a_pr_is_waiting(run, branches):
    assert run("coder", 5, branches=branches) == [ADD.format(5)]


def test_coder_with_a_pr_is_not_waiting(run):
    assert run("coder", 5, branches=["claude/issue-5-due-dates"]) == []


@pytest.mark.parametrize("pull", [pr(reviews=1), pr(resolved=[True, False])])
def test_pr_that_needs_the_owner_is_waiting(run, pull):
    assert run("pr", 9, pull) == [ADD.format(7)]


@pytest.mark.parametrize("pull", [pr(), pr(resolved=[True]), pr("MERGED", reviews=1)])
def test_other_prs_are_not_waiting(run, pull):
    assert run("pr", 9, pull) == [CLEAR.format(7)]


def test_failed_review_is_waiting(run):
    assert run("pr-failed", 9, pr()) == [ADD.format(7)]


def test_issues_in_other_repositories_are_left_alone(run):
    assert run("pr", 9, pr(reviews=1, repo="other/repo")) == []
