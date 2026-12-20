#!/usr/bin/env bash
# Optional Linux -> Win64 export with no production assets and no Windows execution.
set -euo pipefail
: "${LIVS_GODOT:?source env.sh}"
[[ "$("$LIVS_GODOT" --version)" == 4.5.1.stable.official.f62fdbde1 ]]
[[ $# == 1 && $1 == /* && -d $1/import ]] || { echo 'Pass an existing cloud check evidence directory' >&2; exit 2; }
out="$(cd "$1" && pwd)"
root="$(cd "$(dirname "$0")/../.." && pwd)"
[[ "$out/" != "$root/"* ]]
project="$out/import"
grep -q LIVS_FIXTURE_PASS "$out/verify_glb.log"
[[ ! -e "$project/export_presets.cfg" ]] || { echo 'Use a fresh check evidence directory' >&2; exit 3; }
cat > "$project/export_presets.cfg" <<'EOF'
[preset.0]
name="Windows Desktop"
platform="Windows Desktop"
runnable=true
export_filter="all_resources"
include_filter=""
exclude_filter=""
[preset.0.options]
binary_format/embed_pck=false
binary_format/architecture="x86_64"
application/modify_resources=false
EOF
"$LIVS_GODOT" --headless --path "$project" --export-release "Windows Desktop" "$out/LIVS-Fixture.exe" > "$out/export.log" 2>&1
[[ -s "$out/LIVS-Fixture.pck" ]]
echo "78ccc576e8f8bffd7ef6ad6f36ebd72a41e609a1052225a55b3407c96ea84065  $out/LIVS-Fixture.exe" | sha256sum -c
sha256sum "$out/LIVS-Fixture.exe" "$out/LIVS-Fixture.pck" > "$out/fixture-win64.sha256"
printf 'PASS synthetic Win64 export. Native launch NOT_RUN.\n'
