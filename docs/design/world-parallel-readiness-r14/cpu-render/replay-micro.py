#!/usr/bin/env python3
"""Extract exact r14 SIMD function and test raw RGB/depth bits independently."""
import argparse,subprocess,tempfile,hashlib,json
from pathlib import Path
R=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('r13_contract',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
C=a.r13_contract.resolve();h=(R/'src/r14_render.hpp').read_text()
start=h.index('#if defined(__x86_64__) && defined(__GNUC__)',h.index('// SIMD path'))
end=h.index('inline void drawFast',start);source=h[start:end]
with tempfile.TemporaryDirectory() as td:
 T=Path(td);(T/'simd-extracted.inc').write_text(source)
 cmd=['g++','-std=c++17','-O3','-I'+str(T),'-I'+str(C/'w142-r13/src'),'-I'+str(C/'w142-r13/prior/engine/src'),str(R/'src/simd_micro.cpp'),'-o',str(T/'micro')]
 subprocess.run(cmd,check=True)
 proc=subprocess.run([T/'micro'],text=True,capture_output=True)
 res=json.loads(proc.stdout)
 res['extracted_source_sha256']=hashlib.sha256(source.encode()).hexdigest();res['source_header_sha256']=hashlib.sha256(h.encode()).hexdigest()
 a.out.write_text(json.dumps(res,indent=2)+'\n')
 print(res)
 if proc.returncode not in (0,77):raise SystemExit(proc.returncode)
