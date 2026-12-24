#!/usr/bin/env bash
# bash readback.sh <full review commit> <new directory> [verify|core|all]
set -euo pipefail
sha=$1
[[ "$sha" =~ ^[0-9a-f]{40}$ ]] || exit 2
mode=verify
if [[ $# -eq 3 ]]; then mode=$3; fi
dest=$(realpath -m "$2")
mkdir "$dest"
git init -q --template= "$dest/checkout"
cd "$dest/checkout"
git remote add origin https://github.com/mereep11001zzz-sketch/livs.git
git config remote.origin.promisor true
git config remote.origin.partialclonefilter blob:none
git fetch -q --no-tags --depth=1 --filter=blob:none origin "$sha"
test "$(git rev-parse FETCH_HEAD)" = "$sha"
path=docs/design/livs-garment-instance-validation-r01
{
    printf '/%s/\n' "$path"
    printf '/docs/design/%s\n' human-liv-social-ledger-r01/{schema.sql,fixture.py} \
        human-liv-market-currency-r01/{fixture.py,market-contract.csv} \
        human-liv-business-contract-r01/{fixture.py,business-contract.csv} \
        human-liv-action-contract-r01/{action-fixture.py,production-fields.csv} \
        human-liv-cloth-quant-r02/README.md livs-{store-service,brand-creator}-r01/README.md
    printf '/tools/cloud/mcp/%s\n' server.py blender_ops.py
} | git sparse-checkout set --no-cone --stdin
git switch -q --detach "$sha"
test "$(git rev-parse HEAD)" = "$sha"
echo "FETCHED $sha"
cd "$path"
sha256sum --quiet -c SHA256SUMS
test "$(git ls-files | wc -l)" -eq "$(($(wc -l < SHA256SUMS)+1))"
echo "TRACKED $(git ls-files | wc -l) including manifest"
bash run.sh "$mode" "$dest/checks"
test -z "$(git status --porcelain)"
echo "CLEAN $sha"
