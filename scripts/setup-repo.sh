#!/bin/sh
# Applies the repository's merge settings and branch protection on main. Needs gh with admin rights on the repo.
# Run once, after the first CI run on main, so the "verify" check is registered.
set -eu
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
BRANCH=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name)

gh repo edit "$REPO" --delete-branch-on-merge --enable-squash-merge --enable-rebase-merge --enable-merge-commit=false
echo "Merge strategy: squash and rebase only, head branches deleted on merge"

# One maintainer: a PR is required (so CI runs first) with 0 approvals; no force-push, no deletion; admins may bypass.
printf '%s' '{
  "required_status_checks": {"strict": true, "contexts": ["verify"]},
  "enforce_admins": false,
  "required_pull_request_reviews": {"dismiss_stale_reviews": false, "require_code_owner_reviews": false,
                                    "required_approving_review_count": 0},
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}' | gh api --method PUT "/repos/$REPO/branches/$BRANCH/protection" --input - >/dev/null
echo "Branch protection on $BRANCH: CI 'verify' must pass, PR required, no force-push or deletion"
