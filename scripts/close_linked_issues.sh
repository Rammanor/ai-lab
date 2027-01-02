#!/usr/bin/env bash
# Close the issues a PR says it closes, once it has merged. A merge made with a
# workflow's token leaves them open and starts no workflow, so this waits for it.
# Usage: close_linked_issues.sh <pr number>
set -euo pipefail
pr=$1
repo=$GITHUB_REPOSITORY

for _ in $(seq "${TRIES:-60}"); do
  state=$(gh pr view "$pr" --repo "$repo" --json state --jq .state)
  [ "$state" = OPEN ] || break
  # A person can take days. Their approval starts another run.
  if [ "$(gh api "repos/$repo/pulls/$pr/requested_reviewers" --jq '.users | length')" != 0 ]; then
    echo "#$pr is waiting for a review."
    exit 0
  fi
  sleep "${DELAY:-10}"
done
[ "$state" = MERGED ] || exit 0

issues=$(gh api graphql -F owner="${repo%/*}" -F name="${repo#*/}" -F pr="$pr" \
  -f query='query($owner: String!, $name: String!, $pr: Int!) {
    repository(owner: $owner, name: $name) { pullRequest(number: $pr) {
      closingIssuesReferences(first: 10) { nodes { number state repository { nameWithOwner } } } } } }' \
  --jq '.data.repository.pullRequest.closingIssuesReferences.nodes[]
    | select(.state == "OPEN" and .repository.nameWithOwner == env.GITHUB_REPOSITORY) | .number')
for issue in $issues; do
  gh issue close "$issue" --repo "$repo" --comment "Closed by #$pr."
  # This close starts no workflow, so tidy up and release what it blocked here.
  python3 -I scripts/waiting.py clear "$issue"
  python3 -I scripts/blocked.py release "$issue"
done
