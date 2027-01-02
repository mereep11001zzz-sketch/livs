"""Native advancing command-only extraction and independent initial fixtures."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;B=P.parent
names=['A-handoff20','A-handoff-nodrive20','A-coop20','A-coop-one20','A-coop-no-consent20','A-auto-cross20','A-cross-control20','B-other20']
geometry={0:[-1000,1100,-1000,-1000,500,1100,500,-1000],1:[-1000,1100,1000,1100,2500,1100,2500,-1000],2:[-1000,920,-1000,1280,500,1100,2500,-1000]}
spec=[];lines=['# R20 actual native advancing inputs; independent fixture geometry']
for n in names:
 d=B/'contract/evidence'/n;f=d/'trace.jsonl'
 tr=[json.loads(x) for x in f.read_text().splitlines() if x.strip()]
 inputs={};last=0
 for r in tr:
  if not r.get('advanced'):continue
  t=r['tick'];assert t==last+1,(n,t,last);assert len(r['cmd'])==4
  inputs[t]=tuple(r['cmd']);last=t
 assert last>0
 scenario=1 if n in ('A-auto-cross20','A-cross-control20') else 2 if n.startswith('A-coop') else 0;start_coords=geometry[scenario]
 spec.append(dict(name=n,scenario=scenario,mode=0,start=start_coords,ticks=last,trace_sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
 lines.append(f"CASE {n} 0 {last} "+' '.join(map(str,start_coords)))
 start=1;cmd=inputs[1]
 for t in range(2,last+2):
  nxt=inputs.get(t)
  if nxt!=cmd:
   if cmd!=(0,0,0,0):lines.append(f"SPAN {n} {start} {t-1} "+' '.join(map(str,cmd)))
   start=t;cmd=nxt
 cuts={1,10,60,last//2,last-1}
 for r in tr:
  if r.get('action') in ('P','Q','A','V','C','R','I','K','B','D','U','L','X'):
   cuts.update(r['tick']+j for j in (-1,0,1))
 for t in sorted(cuts):
  if 0<t<last:lines.append(f"CUT {n} {t}")
(B/'cpu-physics/native-profiles.tsv').write_text('\n'.join(lines)+'\n')
(P/'NATIVE-INPUT-CASES.json').write_text(json.dumps(spec,indent=2)+'\n')
print('native input cases',names)
