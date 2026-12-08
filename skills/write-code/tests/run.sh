#!/usr/bin/env bash
# write-code's tests: the unit tests first (no model), then each case as TRIALS trials per arm, everything at once.
# Arms: `new`, write-code as it is now, run every time; `baseline`, the build-task skill it replaces (baseline/: its
# SKILL.md, check-answers.py and standard/), run when the tests change: it must fail, or the suite can't catch a
# regression. Both arms use the scripts of the skills before it that check-code.py reads with (plan-tasks, design-app,
# write-requirements, design-system, design-api, plan-milestones, write-stories) and the chain's trace.py. Every
# trial starts from the frozen chain and repository setup.py builds, runs a pinned model in a session with no user
# settings, plugins, hooks or MCP servers, and is graded by grade.py on what it returned, ran and left; time is
# reported, not graded. A session past its case's timeout_s is killed as hung. A case passes only when every trial
# passes. A session has every tool, as a caller's agent does, inside a jail (bwrap) where only its trial folder can be
# written; Go's caches are kept in the trial folder, and nothing is fetched (GOPROXY=off). Its tool calls are kept in
# transcript.jsonl.
#
# Usage: run.sh <results folder> [trials, default 3] [arm: new|baseline|both, default new] [case ...]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS="$(cd "$HERE/../.." && pwd)"
TRACE="$(cd "$HERE/../../../scripts" && pwd)/trace.py"
TRANSCRIPT="$SKILLS/write-requirements/tests/transcript.py"
MODEL="${MODEL:-claude-sonnet-5-5}"   # build-app runs write-code on Sonnet

OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; TRIALS="${2:-3}"; ARM="${3:-new}"
shift; shift || true; shift || true
CASES=("$@"); [[ ${#CASES[@]} == 0 ]] && CASES=($(ls "$HERE/cases"))
ARMS=(new baseline); [[ "$ARM" != both ]] && ARMS=("$ARM")

unit="$(cd "$HERE" && python3 -m unittest discover -s . -p 'test_*.py' 2>&1 | tail -1)"
echo "unit: $unit"; [[ "$unit" == "OK" ]] || exit 1

trial() { # <arm> <case> <trial folder>
  local arm="$1" cdir="$HERE/cases/$2" dir="$3"
  local limit; limit="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["timeout_s"])' "$cdir/expect.json")"
  rm -rf "$dir"; mkdir -p "$dir/skills/write-code" "$dir/scripts" "$dir/.cache"
  python3 "$HERE/setup.py" case "$cdir" "$dir"
  cp "$TRACE" "$dir/scripts/"
  # the scripts check-code.py and plan-tasks' check-tasks.py read the chain with, beside it as in the plugin
  for s in plan-tasks design-app design-system design-api plan-milestones write-stories; do
    mkdir -p "$dir/skills/$s/scripts"; cp "$SKILLS/$s/scripts/"*.py "$dir/skills/$s/scripts/"
  done
  mkdir -p "$dir/skills/write-requirements"
  cp -r "$SKILLS/write-requirements/scripts" "$SKILLS/write-requirements/templates" "$dir/skills/write-requirements/"
  local src="$SKILLS/write-code"; [[ "$arm" == baseline ]] && src="$HERE/baseline"
  cp "$src/SKILL.md" "$dir/skills/write-code/"
  cp -rp "$src/scripts" "$src/standard" "$dir/skills/write-code/"
  [[ -d "$src/references" ]] && cp -r "$src/references" "$dir/skills/write-code/"
  find "$dir/skills" -name __pycache__ -prune -exec rm -rf {} +
  local prompt="Do this by following the skill in \`skills/write-code/SKILL.md\`, as the agent of the work that calls it. Nobody can answer questions during the run: return each one with your pick.

$(cat "$cdir/prompt.md")"
  local start; start=$(date +%s.%N)
  env GOCACHE="$dir/.cache/go-build" GOLANGCI_LINT_CACHE="$dir/.cache/golangci-lint" XDG_CACHE_HOME="$dir/.cache" \
      GOTELEMETRY=off GOTOOLCHAIN=local GOPROXY=off GOFLAGS= \
      GIT_AUTHOR_NAME=Trial GIT_AUTHOR_EMAIL=trial@example.com GIT_COMMITTER_NAME=Trial \
      GIT_COMMITTER_EMAIL=trial@example.com \
    timeout "$limit" bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --tmpfs "$HOME/.claude" \
     --ro-bind "$HOME/.claude/.credentials.json" "$HOME/.claude/.credentials.json" \
     --ro-bind "$HOME/.claude.json" "$HOME/.claude.json" --bind "$dir" "$dir" --chdir "$dir" --die-with-parent \
     claude -p "$prompt" --model "$MODEL" \
     --setting-sources project --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
     --permission-mode bypassPermissions --output-format stream-json --verbose --no-session-persistence \
     > "$dir/transcript.jsonl" 2> "$dir/reply.err"
  python3 "$TRANSCRIPT" result "$dir/transcript.jsonl" > "$dir/reply.json"
  local took; took=$(echo "$(date +%s.%N) - $start" | bc)
  GOCACHE="$dir/.cache/go-build" python3 "$HERE/grade.py" "$cdir" "$dir" "$took" > "$dir/result.txt" 2>&1
  printf '%-9s %-26s %-8s %5.0fs  %s\n' "$arm" "$2" "$(basename "$dir")" "$took" "$(tail -1 "$dir/result.txt")"
}
export -f trial; export HERE SKILLS MODEL TRACE TRANSCRIPT

for a in "${ARMS[@]}"; do for c in "${CASES[@]}"; do for n in $(seq 1 "$TRIALS"); do
  echo "$a $c $OUT/$a/$c/trial-$n"; done; done; done \
  | xargs -P 12 -L 1 bash -c 'trial "$0" "$1" "$2"' | sort

echo
for a in "${ARMS[@]}"; do for c in "${CASES[@]}"; do
  bad=$(grep -L '^FAILS: 0$' "$OUT/$a/$c"/trial-*/result.txt 2>/dev/null | wc -l)
  printf '%-9s %-26s %s\n' "$a" "$c" "$([[ $bad == 0 ]] && echo PASS || echo "FAIL ($bad of $TRIALS trials)")"
  [[ $a == baseline && $bad == 0 && $c != chaos-* ]] && echo "          the suite can't tell build-task from write-code on $c"
done; done
