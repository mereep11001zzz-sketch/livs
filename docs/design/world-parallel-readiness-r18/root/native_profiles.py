"""Native command input-only extraction; no native results supplied to independent physics."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;B=P.parent
names=[];spec=[]
lines=['# R18 actual native advancing inputs, fixed independently declared initial geometry']
for d in sorted((B/'contract/evidence').iterdir()):
 if not d.is_dir() or not (d/'trace.jsonl').exists():continue
 if d.name not in ('A-main','A-incidental','A-blocked-staging','B-other'):continue
 tr=[json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines() if x.strip()]
 if not tr or len(tr[-1].get('bodies',[]))!=5:continue
 n=d.name; names.append(n); inputs={};last=0
 for r in tr:
  t=r['tick']
  if t==last:continue
  assert t==last+1,(n,last,t)
  inputs[t]=(r['cmd_vx'],r['cmd_vz']);last=t
 assert last>0
 mode=0 # R18 three physical actors, native free box rotation. Verify against command manifest separately.
 spec.append(dict(name=n,mode=mode,start=[-1000,1100,500,1100,1050,1100],ticks=last,trace_sha256=hashlib.sha256((d/'trace.jsonl').read_bytes()).hexdigest()))
 lines.append(f"CASE {n} {mode} {last} -1000 1100 500 1100 1050 1100")
 start=1;cmd=inputs[1]
 for t in range(2,last+2):
  nxt=inputs.get(t)
  if nxt!=cmd:
   if cmd!=(0,0):lines.append(f"SPAN {n} {start} {t-1} {cmd[0]} {cmd[1]}")
   start=t;cmd=nxt
 cuts={1,10,60,last//2,last-1}
 for r in tr:
  if r.get('action') in ('begin','booking','commit','release','permission') or r.get('tick')==350:
   cuts.update(r['tick']+j for j in (-1,0,1))
 for t in sorted(cuts):
  if 0<t<last:lines.append(f"CUT {n} {t}")
assert set(names)=={'A-main','A-incidental','A-blocked-staging','B-other'},names
(B/'cpu-physics/native-profiles.tsv').write_text('\n'.join(lines)+'\n')
(P/'NATIVE-INPUT-CASES.json').write_text(json.dumps(spec,indent=2)+'\n')
print('native input cases',names)
