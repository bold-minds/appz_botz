#!/usr/bin/env bash
# design-app's tests: the unit tests first (no model), then each case as TRIALS trials per arm, everything at once.
# Arms: `new`, design-app as it is now, run every time; `baseline`, design-app as frozen in baseline/, run when the
# tests change: it must fail, or the suite can't catch a regression. Both arms use settle-question as it is now.
# Every trial reads only frozen files from its case folder, runs a pinned model in a session with no user settings,
# plugins, hooks or MCP servers, and is graded by grade.py on what it returned, ran and left; time is reported, not
# graded. A session past its case's timeout_s is killed as hung. A case passes only when every trial passes.
# A session has every tool, as a caller's agent does, inside a jail (bwrap) where only its trial folder can be
# written. Its tool calls are kept in transcript.jsonl.
#
# Usage: run.sh <results folder> [trials, default 3] [arm: new|baseline|both, default new] [case ...]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTLE="$(cd "$HERE/../../../../skillz/skills/settle-question" && pwd)"
WREQ="$(cd "$HERE/../../write-requirements" && pwd)"
MODEL="${MODEL:-claude-sonnet-5-5}"   # build-app runs design-app on Sonnet

OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; TRIALS="${2:-3}"; ARM="${3:-new}"
shift; shift || true; shift || true
CASES=("$@"); [[ ${#CASES[@]} == 0 ]] && CASES=($(ls "$HERE/cases"))
ARMS=(new baseline); [[ "$ARM" != both ]] && ARMS=("$ARM")

unit="$(cd "$HERE" && python3 -m unittest discover -s . -p 'test_*.py' 2>&1 | tail -1)"
echo "unit: $unit"; [[ "$unit" == "OK" ]] || exit 1

trial() { # <arm> <case> <trial folder>
  local arm="$1" cdir="$HERE/cases/$2" dir="$3"
  local limit; limit="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["timeout_s"])' "$cdir/expect.json")"
  rm -rf "$dir"; mkdir -p "$dir/design-app" "$dir/settle-question" "$dir/write-requirements"
  cp -r "$cdir/case" "$dir/"
  cp "$SETTLE/SKILL.md" "$dir/settle-question/"; cp -r "$SETTLE/scripts" "$dir/settle-question/"
  # check-design.py and the decision page use write-requirements' decisions.py and its page template, beside design-app
  cp -r "$WREQ/scripts" "$WREQ/templates" "$dir/write-requirements/"; rm -rf "$dir/write-requirements/scripts/__pycache__"
  local src="$HERE/.."; [[ "$arm" == baseline ]] && src="$HERE/baseline"
  cp "$src/SKILL.md" "$dir/design-app/"; cp -r "$src/scripts" "$dir/design-app/"
  rm -rf "$dir/design-app/scripts/__pycache__"
  local prompt="Do this by following the skill in \`design-app/SKILL.md\`, as the agent of the work that calls it. The \`skillz:settle-question\` skill is in \`settle-question/SKILL.md\`. Nobody can answer questions during the run: return each one with your pick.

$(cat "$cdir/prompt.md")"
  local start; start=$(date +%s.%N)
  timeout "$limit" bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --tmpfs "$HOME/.claude" \
     --ro-bind "$HOME/.claude/.credentials.json" "$HOME/.claude/.credentials.json" \
     --ro-bind "$HOME/.claude.json" "$HOME/.claude.json" --bind "$dir" "$dir" --chdir "$dir" --die-with-parent \
     claude -p "$prompt" --model "$MODEL" \
     --setting-sources project --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
     --permission-mode bypassPermissions --output-format stream-json --verbose --no-session-persistence \
     > "$dir/transcript.jsonl" 2> "$dir/reply.err"
  python3 "$HERE/transcript.py" result "$dir/transcript.jsonl" > "$dir/reply.json"
  local took; took=$(echo "$(date +%s.%N) - $start" | bc)
  python3 "$HERE/grade.py" "$cdir" "$dir" "$took" > "$dir/result.txt" 2>&1
  printf '%-9s %-22s %-8s %5.0fs  %s\n' "$arm" "$2" "$(basename "$dir")" "$took" "$(tail -1 "$dir/result.txt")"
}
export -f trial; export HERE MODEL SETTLE WREQ

for a in "${ARMS[@]}"; do for c in "${CASES[@]}"; do for n in $(seq 1 "$TRIALS"); do
  echo "$a $c $OUT/$a/$c/trial-$n"; done; done; done \
  | xargs -P 24 -L 1 bash -c 'trial "$0" "$1" "$2"' | sort

echo
for a in "${ARMS[@]}"; do for c in "${CASES[@]}"; do
  bad=$(grep -L '^FAILS: 0$' "$OUT/$a/$c"/trial-*/result.txt 2>/dev/null | wc -l)
  printf '%-9s %-22s %s\n' "$a" "$c" "$([[ $bad == 0 ]] && echo PASS || echo "FAIL ($bad of $TRIALS trials)")"
  [[ $a == baseline && $bad == 0 && $c != chaos-* ]] && echo "          the suite can't tell the old design-app from the new on $c"
done; done
