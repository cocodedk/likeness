# Contributing to Likeness

## Local setup
1. Android: the Android SDK and JDK 17 or newer; the Gradle project is in `android/`.
2. Blender: Blender 5.3 with the MPFB2 extension (see README, "Blender side").

## Install the git hooks
Run this once after cloning:

    ./scripts/install-hooks.sh

- `commit-msg` requires Conventional Commits (`feat: …`, `fix: …`, `chore: …`).
- `pre-push` refuses a push to any remote outside github.com/cocodedk, and a force-push or deletion of `main`.
- `core.hooksPath` is per checkout, so a fresh clone has no hooks until you run the installer. `git push --no-verify`
  skips them: they stop accidents, not intent. Pushes from CI or the GitHub web interface do not run them.

## Local git setup
    git config pull.rebase true
    git config core.autocrlf input       # Windows: true
    git config push.autoSetupRemote true

## Build and test
    (cd android && ./gradlew buildSmoke)  # debug APK, unit tests, lint (what CI runs)
    ./scripts/suite.sh                   # the merge gate: Android unit tests and every Blender test

## Branches and pull requests
Every change starts as an issue and goes through a pull request; never commit to `main`. The branch prefix matches
the commit type, in kebab-case: `feature/`, `fix/`, `chore/`, `docs/`, `refactor/`, `ci/`.
A PR merges with `scripts/merge.sh <pr>` once `./scripts/suite.sh` is green on its head.

## Style
- Keep code files under 200 lines; split at a natural seam.
- A number or string that means something is a named constant, defined once.
- Real face photos, scans and renders never go in this repository.
