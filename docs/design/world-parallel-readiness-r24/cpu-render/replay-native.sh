#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R24 contract directory}")"; O="$(realpath -m "${2:?new output directory}")"; mkdir -p "$O"
cmp "$R/src/support_render24.hpp" "$C/w142-r24/src/support_render24.hpp"
# Compile exactly the verified D build ingredients independently, without writing D's build.
python - "$C" "$O" <<'PY'
import sys,shlex
from pathlib import Path
C,O=map(Path,sys.argv[1:]);s=(C/'build24.sh').read_text()
s=s.replace('cd "$(dirname "$0")"','cd '+shlex.quote(str(C)))
assert '-o build/livs_w142_r24' in s
s=s.replace('-o build/livs_w142_r24','-o '+shlex.quote(str(O/'native')))
(O/'build-independent.sh').write_text(s)
PY
bash "$O/build-independent.sh"
if [ "${BUILD_ONLY:-0}" = 1 ];then exit 0;fi
python "$R/replay_native.py" "$C" "$O"
