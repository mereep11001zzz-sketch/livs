#!/bin/bash
# Reproduce the actual verified 17-item R16 subset, not every declared or high-L5 case.
set -euo pipefail
src="$(realpath "$1")"; tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp "$src/"*.py "$src/"{PLAN.json,DYNAMIC-GATES.json,GATES-FROZEN.json,REF-wave_A.json,REF-wave_B.json,REF-wave_C.json,FINE-wave_A.json,FINE-wave_B.json,FINE-wave_C.json,replay-verified.sha256} "$tmp/"
cd "$tmp";export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python - <<'PY'
from pathlib import Path
import subprocess,re
for r in Path('replay-verified.sha256').read_text().splitlines():
 n=r.split()[1]
 m=re.fullmatch(r'NUM-(wave_[ABC])-(\d+)-(\d+)-(R16[A-Z])-(\d+)-([a-z_]+)\.json',n)
 if m:
  wave,level,radius,mode,step,case=m.groups();cmd=['python','assess_mean.py',radius,wave,level,step,case,mode]
 else:
  m=re.fullmatch(r'TENDENCY-(\d+)-(R16[A-Z])\.json',n);assert m,n
  cmd=['python','tendency_check.py',*m.groups()]
 subprocess.run(cmd,check=True)
PY
sha256sum -c replay-verified.sha256
