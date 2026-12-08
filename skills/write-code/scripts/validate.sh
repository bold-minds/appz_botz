#!/usr/bin/env bash
# validate.sh <worktree> <out file>: run the standard checks once on a task's commit, and keep what they print.
# Writes `HEAD: <sha>`, `Clean: yes|no`, what `task validate` prints, one `Covered: <path> <covered> <statements>` line
# for each source file the standard's coverage run counted, `Took: <n>s` and `Exit: <code>` to the out file, prints its
# last lines, and exits with task validate's code. check-code.py reads the file.
set -u
wt="${1:?usage: validate.sh <worktree> <out file>}"
out="${2:?usage: validate.sh <worktree> <out file>}"
mkdir -p "$(dirname "$out")"
{
  echo "HEAD: $(git -C "$wt" rev-parse HEAD)"
  if [ -z "$(git -C "$wt" status --porcelain)" ]; then
    echo "Clean: yes"
  else
    echo "Clean: no"
    git -C "$wt" status --short
  fi
  start="$(date +%s)"
  (cd "$wt" && task validate)
  rc=$?
  # what the standard's own coverage run counted, per source file: `Covered: <path> <covered> <statements>`
  go_counted="$wt/.checks/go-cover.counted"
  if [ -f "$go_counted" ] && [ -f "$wt/go.mod" ]; then
    awk -v m="$(awk '/^module /{print $2; exit}' "$wt/go.mod")/" '
      /^mode:/ { next }
      { split($1, a, ":"); f = a[1]; if (index(f, m) == 1) f = substr(f, length(m) + 1)
        total[f] += $2; if ($3 > 0) hit[f] += $2 }
      END { for (f in total) printf "Covered: %s %d %d\n", f, hit[f], total[f] }' "$go_counted" | sort
  fi
  web_summary="$wt/.checks/web-coverage/coverage-summary.json"
  if [ -f "$web_summary" ] && command -v node >/dev/null 2>&1; then
    node -e '
      const s = require(process.argv[1]), root = process.argv[2] + "/";
      for (const [f, v] of Object.entries(s).sort()) {
        if (f !== "total") console.log(`Covered: ${f.replace(root, "")} ${v.lines.covered} ${v.lines.total}`);
      }' "$web_summary" "$wt"
  fi
  echo "Took: $(($(date +%s) - start))s"
  echo "Exit: $rc"
} >"$out" 2>&1
tail -n 14 "$out"
exit "$(tail -n 1 "$out" | sed -n 's/^Exit: //p')"
