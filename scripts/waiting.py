"""Label the issues that are waiting for the owner.

Usage: waiting.py add <issue>     label it
       waiting.py clear <issue>   remove the label
       waiting.py coder <issue>   label it if the coder left no open PR
       waiting.py pr <pr>         label its issues if it needs the owner, or clear
       waiting.py pr-failed <pr>  label its issues
"""

import json
import os
import subprocess
import sys
from typing import Any

LABEL = "Waiting approval"
REPO = os.environ["GITHUB_REPOSITORY"]
PR_QUERY = """
query($owner: String!, $name: String!, $pr: Int!) {
  repository(owner: $owner, name: $name) { pullRequest(number: $pr) {
    state
    reviewRequests(first: 1) { totalCount }
    reviewThreads(first: 100) { nodes { isResolved } }
    closingIssuesReferences(first: 10) {
      nodes { number repository { nameWithOwner } } } } } }
"""


def gh(*args: str) -> str:
    return subprocess.run(
        ["gh", *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def add(issue: int) -> None:
    path = f"repos/{REPO}/issues/{issue}/labels"
    gh("api", "-X", "POST", path, "-f", f"labels[]={LABEL}", "--silent")


def clear(issue: int) -> None:
    path = f"repos/{REPO}/issues/{issue}/labels/{LABEL.replace(' ', '%20')}"
    try:
        gh("api", "-X", "DELETE", path, "--silent")
    except subprocess.CalledProcessError as error:
        if "HTTP 404" not in error.stderr:  # 404: it was not labelled
            raise


def coder(issue: int) -> None:
    pulls = json.loads(gh("api", f"repos/{REPO}/pulls?state=open&per_page=100"))
    if not any(p["head"]["ref"].startswith(f"claude/issue-{issue}-") for p in pulls):
        add(issue)


def read_pr(number: int) -> tuple[dict[str, Any], list[int]]:
    """Return the PR and the issues in this repository that it closes."""
    owner, name = REPO.split("/")
    answer = gh(
        "api", "graphql", "-f", f"query={PR_QUERY}",
        "-F", f"owner={owner}", "-F", f"name={name}", "-F", f"pr={number}",
    )  # fmt: skip
    pull = json.loads(answer)["data"]["repository"]["pullRequest"]
    issues = [
        issue["number"]
        for issue in pull["closingIssuesReferences"]["nodes"]
        if issue["repository"]["nameWithOwner"] == REPO
    ]
    return pull, issues


def pr(number: int) -> None:
    pull, issues = read_pr(number)
    waiting = pull["state"] == "OPEN" and (
        pull["reviewRequests"]["totalCount"] > 0
        or any(not thread["isResolved"] for thread in pull["reviewThreads"]["nodes"])
    )
    for issue in issues:
        (add if waiting else clear)(issue)


def pr_failed(number: int) -> None:
    for issue in read_pr(number)[1]:
        add(issue)


if __name__ == "__main__":
    commands = {
        "add": add, "clear": clear, "coder": coder, "pr": pr, "pr-failed": pr_failed,
    }  # fmt: skip
    try:
        commands[sys.argv[1]](int(sys.argv[2]))
    except subprocess.CalledProcessError as error:
        sys.exit(error.stderr)
