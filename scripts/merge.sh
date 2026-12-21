#!/usr/bin/env bash
# Merges a pull request (from the done-to-merged skill): `scripts/merge.sh <pr number>`. It refuses, naming the
# reason, unless the PR's head has the suite status green (as scripts/suite.sh posts it) and the PR has no unresolved
# review thread; then it squash-merges, pinned to the head it checked, so a push in between cannot merge unchecked
# code. A query that fails refuses: it never reads as "green" or "no threads".
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
# shellcheck source=lib/gate.sh
source scripts/lib/gate.sh || exit 1
NO_MORE_THREADS="false 0"  # hasNextPage, unresolved threads: one page that holds them all, none open
# shellcheck disable=SC2016  # GraphQL variables, not shell ones
THREADS_QUERY='query($owner: String!, $name: String!, $number: Int!) { repository(owner: $owner, name: $name) {
  pullRequest(number: $number) { reviewThreads(first: 100) { pageInfo { hasNextPage } nodes { isResolved } } } } }'
THREADS_JQ='.data.repository.pullRequest.reviewThreads
  | "\(.pageInfo.hasNextPage) \([.nodes[] | select(.isResolved | not)] | length)"'

refuse() { echo "[merge] refused: $*" >&2; exit 1; }

pr="${1:-}"
[[ "$pr" =~ ^[0-9]+$ ]] || { echo "usage: scripts/merge.sh <pr number>" >&2; exit 2; }
sha="$(gh pr view "$pr" --json headRefOid --jq .headRefOid)" && [ -n "$sha" ] || refuse "could not read PR #$pr's head"
state="$(gh api "repos/{owner}/{repo}/commits/$sha/status" \
  --jq ".statuses[] | select(.context == \"$GATE_STATUS_CONTEXT\") | .state")" \
  || refuse "could not read $GATE_STATUS_CONTEXT on $sha"
[ "$state" = "$STATUS_SUCCESS" ] || refuse "$GATE_STATUS_CONTEXT on $sha is ${state:-missing}, not $STATUS_SUCCESS:" \
  "run ./scripts/suite.sh on that head"
threads="$(gh api graphql -f query="$THREADS_QUERY" -F owner='{owner}' -F name='{repo}' -F number="$pr" \
  --jq "$THREADS_JQ")" || refuse "could not read PR #$pr's review threads"
case "$threads" in
  "$NO_MORE_THREADS") ;;
  true\ *) refuse "PR #$pr has more review threads than one page holds, so they cannot all be read here:" \
    "check on GitHub that none is open, then merge there" ;;
  *) refuse "PR #$pr has ${threads#* } unresolved review thread(s): fix or answer each, then resolve it" ;;
esac
gh pr merge "$pr" --squash --match-head-commit "$sha" || refuse "gh pr merge failed for PR #$pr at $sha"
echo "[merge] PR #$pr merged at $sha"
