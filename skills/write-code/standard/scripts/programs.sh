#!/usr/bin/env bash
# programs.sh <command>...: bring the app's programs up with Docker Compose (built from their Dockerfiles, waited on until
# healthy), run the command from the repo's root against them, take them down, and exit with the command's code. One
# test run alone, for example:
#   scripts/programs.sh go test -tags behavior -count=1 -run 'TestFeatures/^01-1$' -v ./features
#   scripts/programs.sh sh -c 'cd web && npx bddgen && npx playwright test --project behavior --grep "home counts"'
# `task behavior` and `task e2e` do the same around every test of their kind.
set -u
cd "$(dirname "$0")/.." || exit 2
# The project name as checks.sh sets it: a folder name like "app_" would give an image name Docker refuses.
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-$(basename "$PWD" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-*//; s/-*$//')}"
trap 'docker compose down --volumes --remove-orphans >/dev/null 2>&1' EXIT
docker compose up --build --wait --quiet-pull --detach || exit 1
"$@"
