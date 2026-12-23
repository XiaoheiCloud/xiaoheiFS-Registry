#!/usr/bin/env bash
set -euo pipefail
umask 077
: "${CNB_TOKEN:?missing CNB_TOKEN}" "${GH_TOKEN:?missing GH_TOKEN}"
export GIT_TERMINAL_PROMPT=0
git config user.name 'Registry publisher'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
gh auth setup-git

# The event's SHA can be behind main even when Actions jobs are serialized.
# Rebuild from the new discussion bindings and watermarks, never replay old JSON.
publish_reviews() {
  if [[ -n $(git status --porcelain) ]]; then
    echo 'Review publication requires a clean checkout' >&2
    return 1
  fi
  local base latest attempt failed
  base=$(git rev-parse HEAD)
  git fetch --no-tags origin refs/heads/main
  latest=$(git rev-parse FETCH_HEAD)
  for attempt in 1 2 3 4; do
    git merge-base --is-ancestor "$base" "$latest" || return 1
    base=$latest
    git switch --quiet --detach "$base"
    env -u CNB_TOKEN python community.py reviews
    git add -- v1/reviews.json review-watermarks.json
    if [[ -d v1/reviews ]]; then git add -A -- v1/reviews; fi
    git diff --cached --quiet || git commit -m "Refresh reviewed v1"
    if git push origin HEAD:refs/heads/main; then
      return 0
    else
      failed=$?
    fi

    git fetch --no-tags origin refs/heads/main
    latest=$(git rev-parse FETCH_HEAD)
    if [[ "$base" = "$latest" || "$attempt" = 4 ]]; then return "$failed"; fi
    echo 'main advanced during review publication. Refreshing from the new tip.' >&2
  done
}

if [[ "$1" = reviews ]]; then
  publish_reviews
else
  git add "$1"
  if test -f review-watermarks.json && test "$1" = v1; then git add review-watermarks.json;fi
  git diff --cached --quiet || git commit -m "Refresh reviewed $1"
  git push origin HEAD:refs/heads/main
fi
export GIT_ASKPASS=$(mktemp)
trap 'rm -f "$GIT_ASKPASS"' EXIT
cat >"$GIT_ASKPASS" <<'ASK'
#!/bin/sh
case "$1" in
 *Username*) echo cnb ;;
 *cnb.cool*) printf '%s\n' "$CNB_TOKEN" ;;
 *) exit 1 ;;
esac
ASK
chmod 700 "$GIT_ASKPASS"
git -c credential.helper= push https://cnb.cool/XiaoheiCloud/Registry.git HEAD:refs/heads/main
files=(v1/revoke.json v1/index.json)
revision=$(git rev-parse HEAD)
ref=main
if [[ "$1" = reviews ]]; then
  # Another catalog push may already have moved main during the mirror upload.
  ref=$revision
  files+=(v1/reviews.json)
fi
for url in 'https://cnb.cool/XiaoheiCloud/Registry/-/git/raw' "https://raw.githubusercontent.com/$GITHUB_REPOSITORY"; do
  for f in "${files[@]}"; do
    curl --retry 5 -fsSL "$url/$ref/$f?revision=$revision" | cmp - "$f"
  done
done
