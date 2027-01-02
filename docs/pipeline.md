# Pipeline

## Ground rules

- You approve specs, and any plan or PR that touches a file in
  [`.github/CODEOWNERS`](../.github/CODEOWNERS). Other changes can proceed and
  merge once checks pass.
- Every change starts from a spec or an issue.
- When the agent gets something wrong twice, fix the instructions, not just the code.

## From issue to merge

| Status | What happens |
|--------|--------------|
| Draft | Nothing. Write the issue here. |
| Backlog | A planning agent posts a plan. If it touches no protected file, the issue moves to Todo by itself. |
| Todo | A coding agent follows the plan and opens a pull request. |

If the plan touches a protected file, the issue stays in Backlog: move it to Todo
to approve, or to Draft and back to Backlog to plan again. GitHub puts new issues
in Backlog by default, so choose Draft if you are still writing.

Issues labelled `manual` are skipped by both agents. An explicit `@claude`
mention in a comment still works on them.

A review agent reads each pull request. One opened by an agent merges by itself
once `check` passes, every review thread is resolved and, for protected files,
you have approved. Its linked issue is then closed.

## What is waiting for you

The workflows label an issue `Waiting approval` when its plan needs approval or
has questions, the coder opened no pull request, the pull request needs your
review or has open review threads, or a run failed. The latest comment on the
issue or its pull request says what is needed. Moving or closing the issue
removes the label. Blocked issues are not labelled: they wait for other work.

## Blocked issues

Add a blocker in the issue's sidebar under Relationships. A blocked issue in
Backlog or Todo waits, and starts by itself when every blocker is closed as
completed. A blocker closed as not planned releases nothing: remove the link to
go ahead. Draft issues are never started. See
[decision 0015](decisions/0015-blocked-issues.md).

## Agents

| Job | Model | Workflow |
|-----|-------|----------|
| Plan | Opus 5.6 | `claude-agents.yml` |
| Code | Sonnet 5.6 | `claude-agents.yml` |
| Review | Opus 5.6 | `claude-code-review.yml` |
| `@claude` mentions | Sonnet 5.6 | `claude.yml` |

All run at medium effort. See decisions
[0010](decisions/0010-separate-planning-and-coding-agents.md) and
[0011](decisions/0011-models-for-review-and-mentions.md).
