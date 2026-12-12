#!/usr/bin/env bash
# Replay of a real review round (cases/owner-round/): address-review's judgement, steps 1 to 5 and review.md, run
# TRIALS times at once on a pinned model, each graded by grade.py. Every trial starts from replay.py's frozen case, runs
# `claude -p` in a jail (bwrap): only its trial folder can be written, no user settings, plugins, hooks or MCP servers,
# a fake `gh` standing in for GitHub (also over the real gh's path), the gh config hidden, no token. The model's own API
# is the only network. Its tool calls are kept in transcript.jsonl, its cost and turns in reply.json.
#
# Usage: run.sh <results folder> [trials, default 1] [model id, default claude-sonnet-5-5]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TRANSCRIPT="$HERE/../../write-requirements/tests/transcript.py"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; TRIALS="${2:-1}"; MODEL="${3:-claude-sonnet-5-5}"
LIMIT="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["timeout_s"])' "$HERE/cases/owner-round/expect.json")"

trial() { # <trial folder>
  local dir="$1"
  rm -rf "$dir"; python3 "$HERE/replay.py" "$dir" > /dev/null || { echo "setup failed"; return 1; }
  local prompt; prompt="$(cat "$HERE/cases/owner-round/prompt.md")"
  local hide=() real
  for real in /usr/bin/gh /usr/local/bin/gh; do [[ -e $real ]] && hide+=(--ro-bind "$dir/bin/gh" "$real"); done
  local start; start=$(date +%s.%N)
  env -u GH_TOKEN -u GITHUB_TOKEN PATH="$dir/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 \
      FAKE_GH_STATE="$dir/state.json" FAKE_GH_LOG="$dir/gh.log" FAKE_GH_APP=acme/feedling \
      FAKE_GH_ORIGIN="$dir/feedling.origin.git" FAKE_GH_ORIGINS="{\"acme/skills\":\"$dir/skills.origin.git\"}" \
      APPZ_APP="$dir/no-app.json" GIT_AUTHOR_NAME=Trial GIT_AUTHOR_EMAIL=trial@example.com \
      GIT_COMMITTER_NAME=Trial GIT_COMMITTER_EMAIL=trial@example.com \
    timeout "$LIMIT" bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --tmpfs "$HOME/.claude" \
     --tmpfs "$HOME/.config" --tmpfs "$HOME/.ssh" "${hide[@]}" \
     --ro-bind "$HOME/.claude/.credentials.json" "$HOME/.claude/.credentials.json" \
     --ro-bind "$HOME/.claude.json" "$HOME/.claude.json" --bind "$dir" "$dir" --chdir "$dir" --die-with-parent \
     claude -p "$prompt" --model "$MODEL" --effort high \
     --setting-sources project --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
     --permission-mode bypassPermissions --output-format stream-json --verbose --no-session-persistence \
     > "$dir/transcript.jsonl" 2> "$dir/reply.err"
  local code=$?
  python3 "$TRANSCRIPT" result "$dir/transcript.jsonl" > "$dir/reply.json"
  local took; took=$(echo "$(date +%s.%N) - $start" | bc)
  echo "$took" > "$dir/seconds.txt"
  python3 "$HERE/grade.py" "$dir" > "$dir/result.txt" 2>&1
  printf '%-10s %6.0fs  exit %s  $%s  %s\n' "$(basename "$dir")" "$took" "$code" \
    "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("total_cost_usd","?"))' "$dir/reply.json")" \
    "$(tail -1 "$dir/result.txt")"
}
export -f trial; export HERE TRANSCRIPT MODEL LIMIT

for n in $(seq 1 "$TRIALS"); do echo "$OUT/trial-$n"; done | xargs -P 3 -L 1 bash -c 'trial "$0"' | sort
