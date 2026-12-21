# shellcheck shell=bash
# The merge gate's shared part (written by the done-to-merged skill's install.sh): the values the project sets, and
# gate_status, which marks a commit. It posts nothing unless HEAD is still that commit, the checkout has no change
# (untracked files included) and GitHub knows the commit, so no green can land on code that did not run.
# gh works on the repository of the current folder, as the account gh is logged in with.
GATE_TEST_CMD=cd\ android\ \&\&\ ./gradlew\ --quiet\ testDebugUnitTest\ \&\&\ cd\ ..\ \&\&\ for\ t\ in\ blender/tests/test_\*.py\;\ do\ blender\ --background\ --factory-startup\ --python-exit-code\ 1\ --python\ \"\$t\"\ \>\ /dev/null\ \|\|\ exit\ 1\;\ done
GATE_STATUS_CONTEXT=gate/suite  # the commit status scripts/suite.sh posts and scripts/merge.sh demands
STATUS_SUCCESS=success          # a commit status's passing state

gate_status() {  # <full sha> <pending|success|failure>: posts the status on that commit, or nothing and 1
  local sha="$1" state="$2" head changes known
  head="$(git rev-parse HEAD 2>/dev/null)" || head=
  [ "$head" = "$sha" ] || { echo "[status] HEAD is ${head:-unreadable}, not $sha: nothing posted" >&2; return 1; }
  changes="$(git status --porcelain --untracked-files=normal 2>/dev/null)" \
    || { echo "[status] git status failed: nothing posted" >&2; return 1; }
  [ -z "$changes" ] || { echo "[status] the checkout has changes: nothing posted" >&2; return 1; }
  known="$(gh api "repos/{owner}/{repo}/commits/$sha" --jq .sha)" || known=
  [ "$known" = "$sha" ] || { echo "[status] GitHub does not know $sha (push it first): nothing posted" >&2; return 1; }
  gh api -X POST "repos/{owner}/{repo}/statuses/$sha" -f state="$state" -f context="$GATE_STATUS_CONTEXT" \
    -f description="scripts/suite.sh: $state" >/dev/null \
    || { echo "[status] GitHub refused the $state status on $sha" >&2; return 1; }
}
