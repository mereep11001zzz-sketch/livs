#!/usr/bin/env bash
# No downloads, repositories or account changes. Run with the managed tools.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
[[ $# -eq 1 && $1 == /* ]] || { echo 'Provide a fresh absolute evidence directory' >&2; exit 2; }
out="$(realpath -m -- "$1")"
[[ "$out/" != "$root/"* ]] || { echo 'Use an evidence directory outside Git' >&2; exit 2; }
export LIVS_BLENDER="${LIVS_BLENDER:-$(command -v blender)}"
if [[ -z "${LIVS_GODOT:-}" ]]; then
  export LIVS_GODOT="$(command -v godot || command -v godot4)"
fi
mkdir "$out"
export XDG_CACHE_HOME="$out/cache" XDG_CONFIG_HOME="$out/config" XDG_DATA_HOME="$out/user-data"
mkdir "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"
"$LIVS_BLENDER" --version | sed -n '1p'
"$LIVS_GODOT" --version
bash "$root/tools/cloud/check.sh" "$out/base" | tee "$out/base-summary.log"
export XDG_CACHE_HOME="$out/base/cache" XDG_CONFIG_HOME="$out/base/config" XDG_DATA_HOME="$out/base/user-data"
python3 "$root/tools/cloud/mcp/test_stdio.py" | tee "$out/mcp-summary.log"
echo 'PASS CPU_DEV (managed tool versions); fixed-version release, CUDA, native Windows, managed-client MCP registration NOT_RUN'
