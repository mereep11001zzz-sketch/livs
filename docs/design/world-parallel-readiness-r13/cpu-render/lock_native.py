#!/usr/bin/env python3
import hashlib,json,sys,os
from pathlib import Path
C=Path(sys.argv[1]).resolve();R=Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
P=[C/'w142-r13/FX01-original.glb']
for x in ('w142-r13/src','w142-r13/prior/engine/src','third-party/meshoptimizer'):
 P.extend(p for p in (C/x).rglob('*') if p.is_file())
for x in ('third-party/r12-route','third-party/r11-route','third-party/r10-ai','third-party/jolt'):
 P.extend(p for p in (C/x).glob('*') if p.is_file())
for x in ('../cpu-ai/live_route_r13.h','../cpu-ai/liblivs_route_r13.a','../cpu-ai/live_route_r13.cpp','../cpu-physics/physics_bridge.h','../cpu-physics/physics_bridge.cpp','../cpu-physics/build/liblivs_physics_bridge.a'):
 P.append(C/x)
for x in ('A-alt78','B-full-test-room'):
 P += [C/'input'/(x+'.glb'),C/'input'/(x+'-fixture.tsv'),C/'input'/(x+'-r13.txt')]
spec=json.loads((R/'NATIVE-PROFILES.json').read_text())
for q in spec:
 P.append(C/'input'/q['commands'])
 for f in ('trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm','state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','route-stats.json','registry.tsv','geometry.json'):
  p=C/'evidence'/q['name']/f
  if p.is_file():P.append(p)
out={'scope':'final R13 native independently replayed inputs and reference outputs','files':[{'path':os.path.relpath(p.resolve(),C),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(set(P))]}
(R/'NATIVE-INPUT-LOCK.json').write_text(json.dumps(out,indent=2)+'\n')
print(len(out['files']))
