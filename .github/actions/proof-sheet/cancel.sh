#!/usr/bin/env bash
# Clean up after a cancelled run (spec §4.1: a cancelled run is deleted, not
# updated).
#
# Guarded on purpose: a comment is deleted only when its scope line names the
# commit *this* run was checking. A previous run's report belongs to a run that
# really happened, and §4.3 says that evidence stands — hiding a failure because
# a newer commit exists is how a green build gets merged on top of a red one.
# In practice a cancelled run has posted nothing of its own, so this is a no-op;
# it exists so that a half-written state can never survive a cancel.
#
# Usage: cancel.sh <pr-number|""> <commit>
set -euo pipefail

repo="${GITHUB_REPOSITORY:?}"
pr="${1:-}"
commit="${2:?commit is required}"
short="${commit:0:7}"

[ -z "$pr" ] && exit 0

# id<TAB>scope-line, one per marker comment.
gh api --paginate "repos/$repo/issues/$pr/comments?per_page=100" \
  --jq '.[] | select(.body | startswith("<!-- proof-sheet -->")) | "\(.id)\t\(.body | split("\n")[1] // "")"' \
  2>/dev/null |
while IFS=$'\t' read -r id scope; do
  case "$scope" in
    *"\`$short\`"*)
      gh api -X DELETE "repos/$repo/issues/comments/$id" >/dev/null
      echo "proof-sheet: cancelled run removed its comment $id on #$pr"
      ;;
  esac
done

exit 0
