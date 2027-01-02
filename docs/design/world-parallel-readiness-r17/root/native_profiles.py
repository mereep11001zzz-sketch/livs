"""Pose outputs are not input. Consume only independently declared geometry and actual command stream."""
from pathlib import Path
import json
P=Path(__file__).resolve().parent;B=P.parent
names=('A-finish','A-strict','A-revoke','A-late-start','A-future','B-other')
lines=['# Actual R17 advancing command inputs only; physical geometry independently declared.']
spec=[]
for name in names:
 d=B/'contract/evidence'/name
 tr=[json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines() if x.strip()]
 inputs={};last=0
 for r in tr:
  t=r['tick']
  if t==last:continue
  assert t==last+1,(name,last,t)
  inputs[t]=(r['cmd_vx'],r['cmd_vz']);last=t
 assert last>0
 spec.append(dict(name=name,mode=0,start=[-1000,1100,500,1600],ticks=last,trace_sha256=__import__('hashlib').sha256((d/'trace.jsonl').read_bytes()).hexdigest()))
 lines.append(f"CASE {name} 0 {last} -1000 1100 500 1600")
 start=1;cmd=inputs[1]
 for t in range(2,last+2):
  nxt=inputs.get(t)
  if nxt!=cmd:
   if cmd!=(0,0):lines.append(f"SPAN {name} {start} {t-1} {cmd[0]} {cmd[1]}")
   start=t;cmd=nxt
(B/'cpu-physics/native-profiles.tsv').write_text('\n'.join(lines)+'\n')
(P/'NATIVE-INPUT-CASES.json').write_text(json.dumps(spec,indent=2)+'\n')
print('native input deck',len(spec),'cases')
