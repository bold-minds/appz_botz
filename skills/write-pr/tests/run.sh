#!/usr/bin/env bash
# write-pr's tests: the unit tests first (no model), then each case as TRIALS trials, everything at once.
# Every trial starts from write-code's own right trial of the case's task (setup.py: the chain, the repository with the
# task built and committed, write-code's report and validate.txt), runs a pinned model in a session with no user
# settings, plugins, hooks or MCP servers, and is graded by grade.py on what it returned, ran and left; time is
# reported, not graded. A session past its case's timeout_s is killed as hung. A session has every tool, as a caller's
# agent does, inside a jail (bwrap) where only its trial folder can be written; Go's caches are kept in the trial folder
# (write-code's check reruns the task's tests), and nothing is fetched (GOPROXY=off). Its tool calls are kept in
# transcript.jsonl. A case passes only when every trial passes.
#
# Usage: run.sh <results folder> [trials, default 3] [case ...]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS="$(cd "$HERE/../.." && pwd)"
TRANSCRIPT="$SKILLS/write-requirements/tests/transcript.py"
MODEL="${MODEL:-claude-sonnet-5-5}"   # build-app runs write-pr on Sonnet

OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; TRIALS="${2:-3}"
shift; shift || true
CASES=("$@"); [[ ${#CASES[@]} == 0 ]] && CASES=($(ls "$HERE/cases"))

unit="$(cd "$HERE" && python3 -m unittest discover -s . -p 'test_*.py' 2>&1 | tail -1)"
echo "unit: $unit"; [[ "$unit" == "OK" ]] || exit 1

trial() { # <case> <trial folder>
  local cdir="$HERE/cases/$1" dir="$2"
  local limit; limit="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["timeout_s"])' "$cdir/expect.json")"
  rm -rf "$dir"; mkdir -p "$dir/skills/write-pr" "$dir/.cache"
  python3 "$HERE/setup.py" case "$cdir" "$dir"
  # the scripts check-pr.py reads the chain with, beside it as in the plugin
  for s in write-code plan-tasks design-app design-system design-api plan-milestones write-stories; do
    mkdir -p "$dir/skills/$s"; cp -r "$SKILLS/$s/scripts" "$dir/skills/$s/"
  done
  cp -r "$SKILLS/write-code/standard" "$dir/skills/write-code/"
  mkdir -p "$dir/skills/write-requirements"
  cp -r "$SKILLS/write-requirements/scripts" "$SKILLS/write-requirements/templates" "$dir/skills/write-requirements/"
  mkdir -p "$dir/scripts"; cp "$SKILLS/../scripts/trace.py" "$dir/scripts/"
  cp "$SKILLS/write-pr/SKILL.md" "$dir/skills/write-pr/"; cp -r "$SKILLS/write-pr/scripts" "$dir/skills/write-pr/"
  find "$dir/skills" -name __pycache__ -prune -exec rm -rf {} +
  local prompt="Do this by following the skill in \`skills/write-pr/SKILL.md\`, as the agent of the work that calls it. Nobody can answer questions during the run: return each one with your pick.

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
  printf '%-26s %-8s %5.0fs  %s\n' "$1" "$(basename "$dir")" "$took" "$(tail -1 "$dir/result.txt")"
}
export -f trial; export HERE SKILLS MODEL TRANSCRIPT

for c in "${CASES[@]}"; do for n in $(seq 1 "$TRIALS"); do echo "$c $OUT/$c/trial-$n"; done; done \
  | xargs -P 12 -L 1 bash -c 'trial "$0" "$1"' | sort

echo
for c in "${CASES[@]}"; do
  bad=$(grep -L '^FAILS: 0$' "$OUT/$c"/trial-*/result.txt 2>/dev/null | wc -l)
  printf '%-26s %s\n' "$c" "$([[ $bad == 0 ]] && echo PASS || echo "FAIL ($bad of $TRIALS trials)")"
done
