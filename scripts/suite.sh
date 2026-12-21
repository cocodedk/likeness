#!/usr/bin/env bash
# The suite, the merge gate (from the done-to-merged skill): `./scripts/suite.sh`. It marks the head as pending, runs
# the project's test command (GATE_TEST_CMD in scripts/lib/gate.sh), then marks the same head success or failure.
# The head must be committed, with no other change in the checkout, and pushed: otherwise no test runs. A run that
# changes the checkout or moves HEAD is no pass, so a test's own output files belong in .gitignore.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
# shellcheck source=lib/gate.sh
source scripts/lib/gate.sh || exit 1
SIGNAL_EXIT=129  # the exit when a signal ends the run

G="$(git rev-parse HEAD)" || exit 1  # the head this run checks: every status goes on it
gate_status "$G" pending || { echo "[suite] BLOCKED: no test ran (the line above says why)"; exit 1; }
trap 'gate_status "$G" failure; exit "$SIGNAL_EXIT"' HUP INT TERM
bash -c "$GATE_TEST_CMD"; rc=$?
if [ "$rc" != 0 ]; then
  gate_status "$G" failure
  echo "[suite] red: the test command ended with $rc"
  exit "$rc"
fi
gate_status "$G" success || { echo "[suite] NOT A PASS: the tests passed, but $G could not be marked"; exit 1; }
echo "[suite] green: $GATE_STATUS_CONTEXT is $STATUS_SUCCESS on $G"
