#!/usr/bin/env bash
# validate.sh <worktree> <out file>: run the standard checks once on a task's commit, and keep what they print.
# Writes `HEAD: <sha>`, `Clean: yes|no`, what `task validate` prints, `Took: <n>s` and `Exit: <code>` to the out file,
# prints its last lines, and exits with task validate's code. check-code.py reads the file.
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
  echo "Took: $(($(date +%s) - start))s"
  echo "Exit: $rc"
} >"$out" 2>&1
tail -n 14 "$out"
exit "$(tail -n 1 "$out" | sed -n 's/^Exit: //p')"
