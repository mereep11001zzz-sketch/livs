#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/input" "$here/verify_combined.py" "$here/verify_r07.py" "$here/third-party" .
mkdir -p w142-combined build evidence
cp -r "$here/w142-combined/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-combined
m=third-party/meshoptimizer
g++ -std=c++17 -O2 -I w142-combined/prior/engine/src -I "$m" w142-combined/src/main.cpp w142-combined/prior/engine/src/{asset.cpp,renderer.cpp} "$m"/{vcacheoptimizer.cpp,indexanalyzer.cpp,indexgenerator.cpp,allocator.cpp} -lcrypto -o build/livs_w142_r08
mkdir -p w142-combined/build
cp build/livs_w142_r08 w142-combined/build/livs_block
python w142-combined/test.py
# Existing R07 64 gate audit, unchanged script.
mkdir -p r07/{build,evidence}
cp -r input r07/
cp verify_r07.py r07/verify.py
cp build/livs_w142_r08 r07/build/livs_w142_r07
for n in A-alt78 B-full-test-room; do
  for kind in probes walk; do
    r07/build/livs_w142_r07 --fixture-registry "r07/input/$n.glb" "r07/input/$n-fixture.tsv" "r07/input/$n-contact-$kind.txt" - "r07/evidence/$n-$kind" >/dev/null
  done
  build/livs_w142_r08 --combined w142-combined/FX01-original.glb "input/$n.glb" "input/$n-fixture.tsv" "input/$n-combined.txt" - "evidence/$n" 0 >/dev/null
done
python r07/verify.py
cp r07/evidence/candidate-results.json evidence/r07-regression.json
python verify_combined.py
if [[ -f "$here/replay-evidence.sha256" ]]; then sha256sum -c "$here/replay-evidence.sha256"; fi
if [[ "${LIVS_COPY_REPLAY_RESULT:-0}" == 1 ]]; then
  cp evidence/r07-regression.json "$here/evidence/"
fi
