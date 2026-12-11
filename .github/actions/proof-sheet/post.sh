#!/usr/bin/env bash
# Post or update the one proof-sheet comment on a PR.
#
# Spec §2 rule 1: one comment per PR, edited in place — the comment is a
# document, not a log. The marker is the first line of the body; the first
# comment carrying it is the one we rewrite.
#
# Usage: post.sh <pr-number|""> <commit> <report-file>
#   <pr-number> empty on a push to main; the merged PR is resolved from the
#   commit, and if there is none (a direct merge, a release commit) the report
#   goes to the job summary instead of nowhere.
set -euo pipefail

repo="${GITHUB_REPOSITORY:?}"
pr="${1:-}"
commit="${2:?commit is required}"
report="${3:?report file is required}"
summary="${GITHUB_STEP_SUMMARY:-/dev/null}"

if [ ! -s "$report" ]; then
  echo "proof-sheet: no report at $report — nothing to post" >&2
  exit 1
fi

if [ -z "$pr" ]; then
  # A merge commit's associated PRs; only a merged one is the right home for a
  # deploy report.
  pr="$(gh api "repos/$repo/commits/$commit/pulls" \
    --jq '[.[] | select(.merged_at != null)][0].number // empty' 2>/dev/null || true)"
fi

if [ -z "$pr" ]; then
  echo "proof-sheet: no merged PR for $commit — writing the report to the job summary" >&2
  {
    echo "## Deploy proof"
    echo
    cat "$report"
  } >> "$summary"
  exit 0
fi

# First marker comment only. A re-run rewrites it; it never adds a second.
existing="$(gh api --paginate "repos/$repo/issues/$pr/comments?per_page=100" \
  --jq '.[] | select(.body | startswith("<!-- proof-sheet -->")) | .id' 2>/dev/null | head -n 1 || true)"

if [ -n "$existing" ]; then
  # -F (uppercase) reads the file; -f would post the literal "@path".
  gh api -X PATCH "repos/$repo/issues/comments/$existing" -F body=@"$report" >/dev/null
  echo "proof-sheet: updated comment $existing on #$pr"
else
  gh api -X POST "repos/$repo/issues/$pr/comments" -F body=@"$report" >/dev/null
  echo "proof-sheet: posted a comment on #$pr"
fi
