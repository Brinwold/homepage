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
#
# Every API call says what failed instead of swallowing it: the first live run
# died on `Resource not accessible by integration` with no way to tell which of
# the three calls it was.
set -euo pipefail

repo="${GITHUB_REPOSITORY:?}"
pr="${1:-}"
commit="${2:?commit is required}"
report="${3:?report file is required}"
summary="${GITHUB_STEP_SUMMARY:-/dev/null}"

say() { echo "proof-sheet: $*" >&2; }

[ -s "$report" ] || { say "no report at $report — nothing to post"; exit 1; }

# Who are we, and can this token see the repo at all? `metadata: read` is always
# granted, so a failure here is a token problem, not a comment problem.
if ! repo_name="$(gh api "repos/$repo" --jq .full_name 2>&1)"; then
  say "the workflow token cannot read $repo: $repo_name"
  exit 1
fi

if [ -z "$pr" ]; then
  # A merge commit's associated PRs; only a merged one is the right home for a
  # deploy report. A failure here is worth a line but not a red run: the report
  # can still go to the job summary.
  if pr="$(gh api "repos/$repo/commits/$commit/pulls" \
      --jq '[.[] | select(.merged_at != null)][0].number // empty' 2>&1)"; then
    :
  else
    say "could not resolve the merged PR for $commit: $pr"
    pr=""
  fi
  case "$pr" in
    [0-9]*) ;;
    *) pr="" ;;
  esac
fi

if [ -z "$pr" ]; then
  say "no merged PR for $commit — writing the report to the job summary"
  {
    echo "## Deploy proof"
    echo
    cat "$report"
  } >> "$summary"
  exit 0
fi

# First marker comment only. A re-run rewrites it; it never adds a second.
if ! ids="$(gh api --paginate "repos/$repo/issues/$pr/comments?per_page=100" \
      --jq '.[] | select(.body | startswith("<!-- proof-sheet -->")) | .id' 2>&1)"; then
  say "could not read comments on #$pr: $ids"
  exit 1
fi
existing="$(printf '%s\n' "$ids" | head -n 1)"

if [ -n "$existing" ]; then
  # -F (uppercase) reads the file; -f would post the literal "@path".
  if ! out="$(gh api -X PATCH "repos/$repo/issues/comments/$existing" -F body=@"$report" 2>&1)"; then
    say "could not update comment $existing on #$pr: $out"
    exit 1
  fi
  say "updated comment $existing on #$pr"
else
  if ! out="$(gh api -X POST "repos/$repo/issues/$pr/comments" -F body=@"$report" 2>&1)"; then
    say "could not comment on #$pr: $out"
    exit 1
  fi
  say "posted a comment on #$pr"
fi
