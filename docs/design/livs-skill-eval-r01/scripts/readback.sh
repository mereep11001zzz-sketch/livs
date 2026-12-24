#!/usr/bin/env bash
# Read a fixed public commit into a new tree. Never push, run a game or alter an existing checkout.
set -euo pipefail
sha=$1
out=$(realpath -m "$2")
[[ "$sha" =~ ^[0-9a-f]{40}$ ]]
test ! -e "$out"
mkdir -p "$out/tmp"
export TMPDIR="$out/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export BLENDER_USER_CONFIG="$out/config" BLENDER_USER_EXTENSIONS="$out/extensions" XDG_CACHE_HOME="$out/cache"
git init -q --template= "$out/checkout"
cd "$out/checkout"
git remote add origin https://github.com/mereep11001zzz-sketch/livs.git
git fetch -q --no-tags --depth=1 --filter=blob:none origin "$sha"
printf '%s\n' '/.agents/skills/' '/docs/design/livs-skill-eval-r01/' \
  '/docs/design/livs-skill-architecture-r01/static-validation-12.json' \
  '/tools/cloud/mcp/server.py' '/tools/cloud/mcp/blender_ops.py' |
  git sparse-checkout set --no-cone --stdin
git switch -q --detach "$sha"
test "$(git rev-parse HEAD)" = "$sha"
printf 'Fetched %s\n' "$sha"
cd docs/design/livs-skill-eval-r01
sha256sum --quiet -c SHA256SUMS
printf 'SHA256SUMS verified %s files\n' "$(wc -l < SHA256SUMS)"
python3 -u scripts/verify.py --deep
blender -b --factory-startup --threads 4 --disable-autoexec --python-exit-code 1 judge/form/truth/s01.blend \
  --python scripts/fixture.py -- reopen "$out/open" > "$out/open.txt" 2>&1 || { tail -25 "$out/open.txt"; exit 1; }
grep '^READBACK' "$out/open.txt"
cmp judge/form/truth/mesh.json "$out/open/mesh.json"
cmp judge/form/truth/s01.glb "$out/open/s01.glb"
cp judge/form/truth/s01.blend "$out/open/s01.blend"
python3 scripts/check_exchange.py "$out/open"
test -z "$(git status --porcelain --untracked-files=no)"
echo 'PASS detached GitHub checkout, original mesh, GLB and MCP inspection'
