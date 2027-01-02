"""Independent command-only control, not action authority or human anatomy."""
from pathlib import Path
from collections import defaultdict
import csv,json,math,hashlib
P=Path(__file__).resolve().parent
f=P/'results/controls.csv'; rows={}; counts=defaultdict(int); checks=[]
def ck(name,condition,detail=None):
 checks.append(dict(name=name,passed=bool(condition),detail=detail))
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
def d(n,b,t0=0,t1=None):return math.dist(pos(n,t0,b),pos(n,ends[n] if t1 is None else t1,b))
pairs=['ar','aa','ab','ra','rb','boxes']
def co(n,t,p):return int(rows[n,t,0][p+'_added'])+int(rows[n,t,0][p+'_persisted'])
def contacts(n,p):return sum(co(n,t,p) for t in range(1,ends[n]+1))
def drive(n,t,p):return float(rows[n,t,0][p+'_drive_N'])
def mingap(n):
 return min(math.hypot(pos(n,t,0)[0]-pos(n,t,1)[0],pos(n,t,0)[2]-pos(n,t,1)[2]) for t in range(ends[n]+1))
ck('six full traces',len(names)==6 and len(rows)==sum(4*(t+1) for t in ends.values()),len(rows))
ck('full replay exact',sum(z for (n,p),z in counts.items() if p=='replay')==len(rows))
cuts=[(n,int(p.split('-')[1]),z) for (n,p),z in counts.items() if p.startswith('restore-')]
ck('exact restored tails',len(cuts)==43 and all(z==4*(ends[n]-t) for n,t,z in cuts),len(cuts))
ck('all position velocities finite',all(math.isfinite(v) for n,t,b in rows for v in pos(n,t,b)+vel(n,t,b)))
ck('no observed pose teleport > 21mm/tick',all(math.dist(pos(n,t,b),pos(n,t-1,b))<21 for n,t,b in rows if t))
ck('applied drive in fixed 600N bound',all(0<=drive(n,t,p)<=600.001 for n,t,b in rows for p in ('aya','ren')))
ck('idle both actors and boxes unchanged within .02mm',max(d('idle',b) for b in range(4))<.02)
for n,active,still,pair in [('aya_only',2,3,'aa'),('ren_only',3,2,'rb')]:
 ck(n+' moves only contacted box',d(n,active)>900 and d(n,still)<.02 and contacts(n,pair)>0)
 ck(n+' no other pair contact',all(contacts(n,k)==0 for k in pairs if k!=pair))
ck('parallel separate bags physically move',d('parallel',2)>900 and d('parallel',3)>900)
ov=[t for t in range(1,ends['parallel']+1) if co('parallel',t,'aa') and co('parallel',t,'rb')]
ov_force=[t for t in ov if drive('parallel',t,'aya')>1 and drive('parallel',t,'ren')>1 and t<=240]
ck('overlapping actual contact and positive applied drive, commands active',len(ov_force)>0,len(ov_force))
ck('parallel no unintended cross contact',all(contacts('parallel',k)==0 for k in ('ar','ab','ra','boxes')))
for b,single in [(0,'aya_only'),(2,'aya_only'),(1,'ren_only'),(3,'ren_only')]:
 e=max(math.dist(pos('parallel',t,b),pos(single,t,b)) for t in range(ends['parallel']+1))
 ck(f'parallel independent motion matches single {b} within .02mm',e<.02,e)
ck('crossing unguarded actual contact',contacts('crossing_unguarded','ar')>0 and mingap('crossing_unguarded')<300.01,mingap('crossing_unguarded'))
ck('yield actual no contact',contacts('crossing_yield','ar')==0 and mingap('crossing_yield')>300,mingap('crossing_yield'))
ck('yield both finish traversals',min(d('crossing_yield',b) for b in (0,1))>1400)
# Independent analytical synchronous swept horizontal clearance; same height fixture.
# Endpoint-only check is inadequate even when paths cross at identical normalized time.
def swept(a0,a1,b0,b1):
 u=[a0[j]-b0[j] for j in range(2)];v=[a1[j]-a0[j]-b1[j]+b0[j] for j in range(2)]
 v2=sum(x*x for x in v);q=max(0.,min(1.,-sum(x*y for x,y in zip(u,v))/v2)) if v2 else 0
 return math.hypot(*(x+q*y for x,y in zip(u,v)))
a0=(-200,0);a1=(200,0);b0=(0,-300);b1=(0,300)
ck('endpoint safe but interior collides',min(math.dist(a0,b0),math.dist(a1,b1))>300 and swept(a0,a1,b0,b1)==0)
ck('disjoint shifted path safe',swept(a0,a1,(1000,-300),(1000,300))>300)
metrics={n:dict(final_poses=[pos(n,ends[n],b) for b in range(4)],displacements_mm=[d(n,b) for b in range(4)],pair_contacts={k:contacts(n,k) for k in pairs},min_actor_clearance_mm=mingap(n)) for n in names}
metrics['parallel'].update(overlap_contact_ticks=len(ov),overlap_contact_and_drive_ticks=len(ov_force),first_overlap=ov_force[0],last_overlap=ov_force[-1])
result=dict(scope='Actual CPU Jolt 4 rigid-body proxies; same dimensions not design identity, per-instance design and authorization/receipts only native lane D. Applied drive force, not contact impulse. Crossing fixed command control not autonomous planner.',checks_pass=sum(c['passed'] for c in checks),checks_fail=sum(not c['passed'] for c in checks),checks=checks,metrics=metrics,continuous_rows=len(rows),restore_cuts=len(cuts),restore_rows=sum(z for _,t,z in cuts),pose_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),production_authorization=False)
(P/'results/CONTROL-RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['checks_pass'],result['checks_fail'],len(rows),len(cuts),result['restore_rows'],metrics['parallel']['overlap_contact_and_drive_ticks'])
for c in checks:
 if not c['passed']:print('FAIL',c)
assert result['checks_fail']==0
