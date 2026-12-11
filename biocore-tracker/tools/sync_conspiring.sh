#!/bin/bash
# Sync the folder biocore-tracker/ of bwebsite (committed state, HEAD) into the mirror repository
# Eds-Tetris-Server/conspiring (branch main, tracker content at its root).
# Stops when the mirror has commits that the local clone does not have: a person commits there directly.
# Then copy their changes into biocore-tracker/ first, commit, and run: git -C <mirror> merge --ff-only FETCH_HEAD
# Usage: SYNC_TRAILER="<attribution lines>" bash sync_conspiring.sh "<commit message>"
#   BWEBSITE (default /home/user/bwebsite) and MIRROR (default /home/user/conspiring) give the 2 clones.
set -e
MSG="$1"; [ -n "$MSG" ] || { echo "need a commit message"; exit 2; }
[ -n "$SYNC_TRAILER" ] || { echo "need SYNC_TRAILER (the attribution lines of the commit)"; exit 2; }
BWEBSITE="${BWEBSITE:-/home/user/bwebsite}"; MIRROR="${MIRROR:-/home/user/conspiring}"
cd "$MIRROR"
git fetch -q origin main
if [ -n "$(git log --oneline HEAD..FETCH_HEAD)" ]; then
  echo "STOP: new remote commits. Copy their changes into bwebsite first, then merge with: git merge --ff-only FETCH_HEAD"
  git log --format='%h %an %s' HEAD..FETCH_HEAD
  exit 3
fi
git ls-files -z | xargs -0 rm -f
(cd "$BWEBSITE" && git archive HEAD:biocore-tracker) | tar -x -C "$MIRROR"
git add -A .
git diff --cached --quiet && { echo "no change"; exit 0; }
git commit -q -m "$MSG

$SYNC_TRAILER"
git push -q -u origin main
git log --oneline -1
