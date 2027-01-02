"""Independent command-only controls: one shared prop and sequential fresh action."""
from pathlib import Path
from collections import defaultdict
import csv,json,math,hashlib
P=Path(__file__).resolve().parent;f=P/'results/controls.csv'
rows={};counts=defaultdict(int);checks=[]
def ck(n,c,d=None):checks.append(dict(name=n,passed=bool(c),detail=d))
for r in csv.DictReader(f.open()):
 key=(r['case'],int(r['tick']),int(r['body']));ph=r.pop('phase')
 if ph=='continuous':assert key not in rows;rows[key]=r
 else:assert rows[key]==r,(key,ph);counts[key[0],ph]+=1
names=sorted({n for n,t,b in rows});ends={n:max(t for a,t,b in rows if a==n)for n in names}
pos=lambda n,t,b:tuple(float(rows[n,t,b][k])for k in ('x_mm','y_mm','z_mm'))
vel=lambda n,t,b:tuple(float(rows[n,t,b][k])for k in ('vx_mm_s','vy_mm_s','vz_mm_s'))
def d(n,b,t0=0,t1=None):return math.dist(pos(n,t0,b),pos(n,ends[n]if t1 is None else t1,b))
pairs=['ar','aa','ab','ra','rb','boxes']
def co(n,t,p):return int(rows[n,t,0][p+'_added'])+int(rows[n,t,0][p+'_persisted'])
def con(n,p,lo=1,hi=None):return sum(co(n,t,p)for t in range(lo,(ends[n]if hi is None else hi)+1))
def drive(n,t,p):return float(rows[n,t,0][p+'_drive_N'])
def gap(n,t,a,b):return math.hypot(pos(n,t,a)[0]-pos(n,t,b)[0],pos(n,t,a)[2]-pos(n,t,b)[2])
ck('six complete controls',len(names)==6 and len(rows)==sum(4*(t+1)for t in ends.values()),len(rows))
ck('full replay exact',sum(z for(n,p),z in counts.items()if p=='replay')==len(rows))
cuts=[(n,int(p.split('-')[1]),z)for(n,p),z in counts.items()if p.startswith('restore-')]
ck('all 68 restoration tails exact',len(cuts)==68 and all(z==4*(ends[n]-t)for n,t,z in cuts),len(cuts))
ck('all finite',all(math.isfinite(v)for n,t,b in rows for v in pos(n,t,b)+vel(n,t,b)))
ck('finite displacement <=21mm/tick',all(math.dist(pos(n,t,b),pos(n,t-1,b))<21 for n,t,b in rows if t))
ck('drive within 600N bound',all(0<=drive(n,t,p)<=600.001 for n,t,b in rows for p in ('aya','ren')))
ck('idle all unchanged .02mm',max(d('co_none',b)for b in range(4))<.02)
for n,pair in [('co_aya_only','aa'),('co_ren_only','ra')]:
 ck(n+' own target only',con(n,pair)>0 and d(n,2)>900 and all(con(n,k)==0 for k in pairs if k!=pair))
ck('cooperation one object direct dual contact',con('co_both','aa')>0 and con('co_both','ra')>0 and all(con('co_both',k)==0 for k in ('ar','ab','rb','boxes')))
ov=[t for t in range(1,ends['co_both']+1)if co('co_both',t,'aa')and co('co_both',t,'ra')and min(drive('co_both',t,'aya'),drive('co_both',t,'ren'))>1 and t<=240]
ck('actual driving overlap >0',len(ov)>0,len(ov))
ck('shared object moves more than either single control, not sum',max(d('co_aya_only',2),d('co_ren_only',2))<d('co_both',2)<d('co_aya_only',2)+d('co_ren_only',2))
ck('remote B stays fixed all controls',all(d(n,3)<.02 for n in names))
ck('no capsule pair collisions across all six',all(con(n,'ar')==0 for n in names))
handoff=['handoff_drive','handoff_no_drive'];baseline=851
ck('exact same pose and velocity up to fresh baseline',all(pos(handoff[0],t,b)==pos(handoff[1],t,b)and vel(handoff[0],t,b)==vel(handoff[1],t,b)for t in range(baseline+1)for b in range(4)),4*(baseline+1))
ck('Aya moves A before Ren independent action',d(handoff[0],2,0,baseline)>900 and con(handoff[0],'aa',1,baseline)>0)
ck('Ren approach within 600mm but separate noncontact',400<gap(handoff[0],baseline,1,2)<=600 and con(handoff[0],'ra',1,baseline)==0,gap(handoff[0],baseline,1,2))
ck('A stationary post-Aya work at baseline',math.hypot(vel(handoff[0],baseline,2)[0],vel(handoff[0],baseline,2)[2])<.01)
ck('Ren actual direct drive new displacement',d(handoff[0],2,baseline)>100 and con(handoff[0],'ra',baseline+1)>0 and any(co(handoff[0],t,'ra')and drive(handoff[0],t,'ren')>1 for t in range(baseline+1,ends[handoff[0]]+1)),d(handoff[0],2,baseline))
ck('approach-only/no-drive yields no movement',d(handoff[1],2,baseline)==0 and con(handoff[1],'ra',baseline+1)==0,d(handoff[1],2,baseline))
ck('no old-Aya contact after baseline',all(con(n,'aa',baseline+1)==0 for n in handoff))
metrics={n:dict(ticks=ends[n],final_poses=[pos(n,ends[n],b)for b in range(4)],displacements_mm=[d(n,b)for b in range(4)],pair_contacts={p:con(n,p)for p in pairs})for n in names}
metrics['co_both'].update(overlap_contact_drive_ticks=len(ov),overlap_first_last=[ov[0],ov[-1]])
for n in handoff:metrics[n].update(fresh_baseline_tick=baseline,fresh_A_baseline=pos(n,baseline,2),Ren_baseline=pos(n,baseline,1),baseline_horizontal_gap_mm=gap(n,baseline,1,2),fresh_A_delta_mm=d(n,2,baseline),Ren_new_direct_contact_callbacks=con(n,'ra',baseline+1))
out=dict(scope='actual CPU Jolt command-only control: consent and authority separate native tests; fixed approach not autonomous',checks=checks,checks_pass=sum(x['passed']for x in checks),checks_fail=sum(not x['passed']for x in checks),continuous_rows=len(rows),restore_cuts=len(cuts),restore_rows=sum(z for _,t,z in cuts),metrics=metrics,pose_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),production_authorization=False)
(P/'results/CONTROL-RESULT.json').write_text(json.dumps(out,indent=2)+'\n');print(out['checks_pass'],out['checks_fail'],len(rows),len(cuts),out['restore_rows'],len(ov))
for c in checks:
 if not c['passed']:print('FAIL',c)
assert out['checks_fail']==0
