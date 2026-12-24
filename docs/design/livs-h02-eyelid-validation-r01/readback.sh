#!/usr/bin/env bash
# Fetch the literal object in an empty repository. No reference repo, alternates, shared clone or branch update.
set -euo pipefail
umask 077
if test "$#" -lt 2 || ! [[ "$1" =~ ^[a-f0-9]{40}$ ]]; then
    echo 'bash readback.sh <40-hex-SHA> <absent-directory> [verify|regenerate|blink|full]' >&2
    exit 2
fi
sha=$1
out=$(realpath -m -- "$2")
mode=${3:-verify}
case "$mode" in verify|regenerate|blink|full) ;; *) exit 2;; esac
test ! -e "$out" && test ! -L "$out" || { echo 'An unused directory is required' >&2; exit 2; }
mkdir -p -- "$out"
cd "$out"
unset GIT_DIR GIT_WORK_TREE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_INDEX_FILE
git init --template= -q checkout
cd checkout
git remote add origin https://github.com/mereep11001zzz-sketch/livs.git
git config remote.origin.promisor true
git config remote.origin.partialclonefilter blob:none
git fetch -q --no-tags --filter=blob:none --depth=1 origin "$sha"
test "$(git rev-parse FETCH_HEAD)" = "$sha"
target=docs/design/livs-h02-eyelid-validation-r01
printf '%s\n' "/$target/" '/docs/design/human-liv-adult-reference-r02/original-concept.png' \
    '/tools/cloud/mcp/server.py' '/tools/cloud/mcp/blender_ops.py' | git sparse-checkout set --no-cone --stdin
git switch -q --detach "$sha"
test "$(git rev-parse HEAD)" = "$sha"
test ! -e .git/objects/info/alternates
printf 'FETCHED %s tree %s\n' "$sha" "$(git rev-parse HEAD:"$target")"
printf 'TRACKED %s\n' "$(git ls-files -- "$target" | wc -l)"
bash "$target/run.sh" "$out/output" "$mode"
test -z "$(git status --porcelain -- "$target")"
echo "READBACK OK $sha $mode"
