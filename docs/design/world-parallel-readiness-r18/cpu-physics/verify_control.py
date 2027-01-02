"""Check actual rigid-body observations, separate from admission/receipt logic."""
from pathlib import Path
from collections import defaultdict
import csv,json,math,hashlib
P=Path(__file__).resolve().parent
f=P/'results/controls.csv'; rows={}; counts=defaultdict(int); checks=[]
def ck(name,condition,detail=None):
 checks.append(dict(name=name,passed=bool(condition),detail=detail))
 assert condition,(name,detail)
for r in csv.DictReader(f.open()):
 key=(r['case'],int(r['tick']),int(r['body'])); ph=r.pop('phase')
 if ph=='continuous':
  assert key not in rows; rows[key]=r
 else:
  assert rows[key]==r,(key,ph); counts[key[0],ph]+=1
names=sorted({n for n,t,b in rows})
ends={n:max(t for a,t,b in rows if a==n) for n in names}
pos=lambda n,t,b:tuple(float(rows[n,t,b][k]) for k in ('x_mm','y_mm','z_mm'))
vel=lambda n,t,b:tuple(float(rows[n,t,b][k]) for k in ('vx_mm_s','vy_mm_s','vz_mm_s'))
def d(n,b,t0=0,t1=None):
 return math.dist(pos(n,t0,b),pos(n,ends[n] if t1 is None else t1,b))
def contacts(n,p,lo=1,hi=None):
 return sum(int(rows[n,t,0][p+'_added'])+int(rows[n,t,0][p+'_persisted']) for t in range(lo,(ends[n] if hi is None else hi)+1))
ck('5 complete controlled traces',len(names)==5 and len(rows)==sum(3*(t+1) for t in ends.values()),len(rows))
ck('full replay exact',sum(z for (n,p),z in counts.items() if p=='replay')==len(rows))
cuts=[(n,int(p.split('-')[1]),z) for (n,p),z in counts.items() if p.startswith('restore-')]
ck('exact all restored tails',len(cuts)==42 and all(z==3*(ends[n]-t) for n,t,z in cuts),len(cuts))
ck('no pose teleport > 21mm per 1/60s',all(math.dist(pos(n,t,b),pos(n,t-1,b))<21 for n,t,b in rows if t))
ck('all finite',all(math.isfinite(v) for n,t,b in rows for v in pos(n,t,b)+vel(n,t,b)))
ck('all boxes remain on common floor',all(-1250<pos(n,t,b)[0]<4750 and -1750<pos(n,t,b)[2]<2250 for n,t,b in rows if b))
ck('idle both boxes unchanged',max(d('idle',b) for b in [1,2])<.02)
ck('separated B unchanged despite A moving',d('isolated_b',1)>900 and d('isolated_b',2)<.02 and contacts('isolated_b','ab')==0)
for n in ['push_chain','constrained_chain']:
 ck(n+' A contact and chain transfer, no direct B contact',contacts(n,'pa')>0 and contacts(n,'ab')>0 and contacts(n,'pb')==0 and d(n,2)>700)
ck('two-actions and push exact through first settled pose',all(pos('two_actions',t,b)==pos('push_chain',t,b) and vel('two_actions',t,b)==vel('push_chain',t,b) for t in range(271) for b in range(3)))
ck('B indirect displacement from A prior to separate action',contacts('two_actions','pb',1,450)==0 and d('two_actions',2,0,450)>700)
ck('A not pushed during B route/action',contacts('two_actions','pa',341,700)==0 and d('two_actions',1,270,700)<.02)
ck('B directly contacted in second action',contacts('two_actions','pb',451,700)>0 and d('two_actions',2,450,700)>800)
ck('post-second-action B physical position persists',d('two_actions',2,570,700)>0 and d('two_actions',2,450,700)>d('two_actions',2,450,570))
ck('all final capsule settled',all(math.sqrt(sum(x*x for x in vel(n,ends[n],0)))<.01 for n in names))
metrics={n:dict(final_poses=[pos(n,ends[n],b) for b in range(3)],displacements_mm=[d(n,b) for b in [1,2]],pair_contacts={p:contacts(n,p) for p in ['pa','pb','ab']}) for n in names}
metrics['two_actions'].update(B_actual_start=pos('two_actions',450,2),B_action_delta_mm=d('two_actions',2,450,700),B_indirect_delta_mm=d('two_actions',2,0,450))
result=dict(scope='Actual CPU Jolt three rigid bodies, external command profiles only; no authority, lease or receipt tested here.',checks_pass=len(checks),checks_fail=0,checks=checks,metrics=metrics,continuous_rows=len(rows),restore_cuts=len(cuts),restore_rows=sum(z for _,t,z in cuts),pose_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),production_authorization=False)
(P/'results/CONTROL-RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
print(len(checks),len(rows),len(cuts),result['restore_rows'])
