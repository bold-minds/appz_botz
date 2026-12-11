#!/usr/bin/env bash
# install.sh <repo> [--compose]: put the standard checks into a repo that has none; --compose (the app has a Go program
# that keeps running) adds its Dockerfile and compose.yaml, and a site always gets its own Dockerfile and compose.yaml;
# install.sh --pins: print the site's packages;
# install.sh --go: print the standard's Go modules.
# Copies each standard file the repo lacks and keeps each it has (a LICENSE too, dated this year); for a site ($WEB_DIR/package.json), adds each of the
# site's packages its package.json lacks, at the version below, and writes its lockfile; gitignores what the checks
# and the tools write; and lists the FILL-ME spots left to fill. Run it again after adding a stack.
set -eu
std="$(cd "$(dirname "$0")" && pwd)"
web="${WEB_DIR:-web}"

# The site's packages: what its program needs where it runs, then what builds, lints and tests it.
# @astrojs/vite-plugin-astro is astro's own dependency, pinned here: its 0.1.5 (December 10th, 2026) breaks astro 7.4.14's
# build (the server cannot resolve a client:load component: "Unable to resolve [/src/components/Counter.svelte]").
# Drop the pin when astro is bumped to a version that goes with a newer plugin.
RUNTIME="astro@7.4.14 @astrojs/node@11.1.15 @astrojs/svelte@9.1.6 @astrojs/vite-plugin-astro@0.1.4 svelte@5.60.2
tailwindcss@4.3.5 @tailwindcss/vite@4.3.5"
DEV="@astrojs/check@0.9.12 @eslint/js@10.0.1 @playwright/test@1.65.2 @testing-library/dom@10.4.2
@testing-library/svelte@5.4.2 @types/jsdom@30.0.0 @types/node@26.6.11 @vitest/coverage-v8@5.1.2 eslint@10.16.0 eslint-plugin-astro@3.2.3 eslint-plugin-svelte@3.24.1
globals@17.15.0 jsdom@31.0.1 playwright-bdd@9.2.1 prettier@3.10.2 prettier-plugin-astro@1.1.2 prettier-plugin-svelte@4.2.0
typescript@6.0.3 typescript-eslint@8.75.0 vitest@5.1.2"
if [ "${1:-}" = --pins ]; then
  for p in $RUNTIME; do echo "dependencies $p"; done
  for p in $DEV; do echo "devDependencies $p"; done
  exit 0
fi
# The standard's own Go modules (the repo's go.mod holds them at the versions it resolves): the web framework (the
# lint's depguard allows no other), the behavior-test runner and the test library (assertions and fakes of a dependency).
# The check lets a commit add them without the design naming them or the report listing them.
GO_MODULES="github.com/gofiber/fiber/v3 github.com/cucumber/godog github.com/stretchr/testify"
if [ "${1:-}" = --go ]; then
  for m in $GO_MODULES; do echo "$m"; done
  exit 0
fi
repo="$(cd "${1:?usage: install.sh <repo> [--compose] | --pins | --go}" && pwd)"
compose=0
[ "${2:-}" != --compose ] || compose=1

put() { # put <path> [<to>]: copy the standard's file to the repo, unless the repo has one
  local to="${2:-$1}"
  if [ -e "$repo/$to" ]; then echo "kept   $to (the repo has its own)"; else
    mkdir -p "$(dirname "$repo/$to")" && cp -p "$std/$1" "$repo/$to" && echo "added  $to"
  fi
}

# The owner's open-source default: MIT, held by Bold Minds, dated the year it is added.
if [ -e "$repo/LICENSE" ]; then echo "kept   LICENSE (the repo has its own)"; else
  license="$(cat "$std/LICENSE")"
  printf '%s\n' "${license/<year>/$(date +%Y)}" >"$repo/LICENSE" && echo "added  LICENSE (MIT, Bold Minds)"
fi
put Taskfile.yml
put scripts/checks.sh
put .github/workflows/checks.yml
put .github/workflows/close-issues.yml
[ -f "$repo/go.mod" ] && put .golangci.yml
[ "$compose" = 1 ] && [ -f "$repo/go.mod" ] && { put Dockerfile; put .dockerignore; }
if [ "$compose" = 1 ] || [ -f "$repo/$web/package.json" ]; then put compose.yaml; put scripts/programs.sh; fi

if [ -f "$repo/$web/package.json" ]; then
  for f in "$std"/web/* "$std"/web/.[!.]*; do put "web/${f##*/}" "$web/${f##*/}"; done
  if [ -f "$repo/go.mod" ] && [ ! -e "$repo/$web/go.mod" ]; then
    # node_modules can hold .go files; a module of its own keeps Go's ./... out of the site's folder.
    printf '%s\nmodule %s/%s\n\ngo %s\n' "// Not Go code. This file keeps the Go tools out of this folder and its node_modules." \
      "$(awk '/^module /{print $2; exit}' "$repo/go.mod")" "$web" "$(awk '/^go /{print $2; exit}' "$repo/go.mod")" >"$repo/$web/go.mod"
    echo "added  $web/go.mod (keeps Go's ./... out of $web/)"
  fi
  added=0
  while read -r kind pin; do
    name="${pin%@*}" version="${pin##*@}"
    if ! node -e 'const p = require(process.argv[1]), n = process.argv[2];
      process.exit((p.dependencies || {})[n] || (p.devDependencies || {})[n] ? 0 : 1)' "$repo/$web/package.json" "$name"; then
      (cd "$repo/$web" && npm pkg set "$kind.$name=$version") && echo "added  $web/package.json $kind $name $version"
      added=1
    fi
  done < <(bash "$0" --pins)
  if [ "$added" = 1 ] || [ ! -f "$repo/$web/package-lock.json" ]; then
    # npm 10 fails writing a fresh lockfile for these packages (its resolver trips on vitest's optional peers);
    # it installs from the lockfile fine, so only this write uses npm 11.
    (cd "$repo/$web" && npx -y npm@11.21.3 install --no-audit --no-fund) && echo "wrote  $web/package-lock.json"
  fi
fi

touch "$repo/.gitignore"
for ignore in /.checks/ "/$web/node_modules/" "/$web/.astro/" "/$web/dist/" "/$web/.features-gen/" \
  "/$web/test-results/" "/$web/playwright-report/"; do
  case "$ignore" in "/$web/"*) [ -f "$repo/$web/package.json" ] || continue ;; esac
  grep -qxF "$ignore" "$repo/.gitignore" || { echo "$ignore" >>"$repo/.gitignore" && echo "ignore $ignore"; }
done

[ "$web" = web ] || echo "note   WEB_DIR is $web: set it in Taskfile.yml and the web/ paths in .github/workflows/checks.yml"
echo
echo "Fill each FILL-ME:"
(cd "$repo" && grep -n 'FILL-ME' Taskfile.yml compose.yaml 2>/dev/null || true)
