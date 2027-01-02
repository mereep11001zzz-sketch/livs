"""Independent finite-force same-capsule approach/contact/rest; not human kinematics."""
from pathlib import Path
import csv,json,math,hashlib,sys
from collections import defaultdict
p=Path(sys.argv[1]);f=p/'pose.csv';rows={};counts=defaultdict(int);checks=[]
def ck(n,b,d=None):
 checks.append(dict(name=n,passed=bool(b),detail=d))
 if not b:print('FAIL',n,d)
for r in csv.DictReader(f.open()):
 k=(r['case'],int(r['tick']),int(r['body']));ph=r.pop('phase')
 if ph=='continuous':assert k not in rows;rows[k]=r
 else:assert r==rows[k],(k,ph);counts[(k[0],ph)]+=1
cases=sorted({n for n,t,b in rows});cols="x_mm y_mm z_mm qx qy qz qw vx_mm_s vy_mm_s vz_mm_s wx wy wz added persisted".split()
def value(n,t,b,k):return float(rows[n,t,b][k])
def pos(n,t,b):return tuple(value(n,t,b,k) for k in ('x_mm','y_mm','z_mm'))
def v(n,t,b):return tuple(value(n,t,b,k) for k in ('vx_mm_s','vy_mm_s','vz_mm_s'))
def delta(n,t,b=1):return math.dist(pos(n,t,b),pos(n,0,b))
def same(n,m,t):return all(rows[n,t,b][k]==rows[m,t,b][k] for b in (0,1) for k in cols)
ck('seven cases all 480 ticks',len(cases)==7 and len(rows)==7*481*2)
ck('full replay rows exact',sum(z for (n,ph),z in counts.items() if ph=='replay')==len(rows))
cuts=[(n,int(ph.split('-')[1]),z) for (n,ph),z in counts.items() if ph.startswith('restore-')]
ck('all restore rows exact',all(z==2*(480-t) for n,t,z in cuts),len(cuts))
ck('all finite',all(math.isfinite(float(r[k])) for r in rows.values() for k in cols))
ck('bounded continuous per-tick displacement',max(math.dist(pos(n,t,b),pos(n,t-1,b)) for n,t,b in rows if t>0)<20)
ck('floor support',max(abs(value(n,t,b,'y_mm')-(700 if b==0 else 400)) for n,t,b in rows)<.1)
ck('all capsule orientation fixed',all(tuple(value(n,t,0,k) for k in ('qx','qy','qz','qw'))==(0.,0.,0.,1.) for n in cases for t in range(481)))
ck('stable actor start -1000,1100',all(math.dist(pos(n,0,0),(-1000,700,1100))<.01 for n in cases))
for n in ('allowed','denied','static','interrupted','interrupted-denied'):
 d=math.dist(pos(n,260,0),(500,700,1100));speed=math.sqrt(sum(x*x for x in v(n,260,0)));near=math.dist((pos(n,260,0)[0],pos(n,260,0)[2]),(pos(n,260,1)[0],pos(n,260,1)[2]))
 ck(n+' same capsule actually traveled and settled by arrival',d<25 and speed<.1 and near<600,[d,speed,near])
ck('positive and denied common precise prefix',all(same('allowed','denied',t) for t in range(261)))
ck('positive box transport and first real contact',delta('allowed',480)>100 and any(value('allowed',t,0,'added')+value('allowed',t,0,'persisted')>0 for t in range(261,381)),delta('allowed',480))
ck('static box exactly unchanged',all(pos('static',t,1)==pos('static',0,1) for t in range(481)))
ck('no-input denied box displacement <0.01 mm',delta('denied',480)<.01,delta('denied',480))
ck('wrong-location input fails physical effect and spatial gate',math.dist((pos('wrong-location',260,0)[0],pos('wrong-location',260,0)[2]),(pos('wrong-location',260,1)[0],pos('wrong-location',260,1)[2]))>600 and delta('wrong-location',480)<.01,delta('wrong-location',480))
ck('interrupted and no regrant share physical prefix',all(same('interrupted','interrupted-denied',t) for t in range(351)))
ck('interrupted agent retains physical inertia but under threshold',delta('interrupted-denied',480)<100 and delta('interrupted-denied',350)>=delta('interrupted-denied',290),[delta('interrupted-denied',290),delta('interrupted-denied',480)])
ck('re-authorized finite input actual displacement >100mm',delta('interrupted',480)>100,delta('interrupted',480))
metrics={}
for n in cases:
 metrics[n]=dict(final_capsule_position_mm=pos(n,480,0),final_box_position_mm=pos(n,480,1),box_displacement_mm=delta(n,480),approach_position_mm=pos(n,260,0),pre_action_speed_mm_s=math.sqrt(sum(x*x for x in v(n,260,0))),first_contact_tick=next((t for t in range(481) if value(n,t,0,'added')+value(n,t,0,'persisted')>0),None))
 ck(n+' settled final capsule',math.sqrt(sum(x*x for x in v(n,480,0)))<.01)
out=dict(scope='same reduced translational capsule and object through finite applied force; authority/time/native semantic integration independently tested',checks_pass=sum(x['passed'] for x in checks),checks_fail=sum(not x['passed'] for x in checks),checks=checks,continuous_rows=len(rows),replay_rows=sum(z for (n,ph),z in counts.items() if ph=='replay'),restore_cuts=len(cuts),restore_rows=sum(z for n,t,z in cuts),metrics=metrics,pose_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),production_authorization=False)
(p/'RESULT.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(out['checks_pass'],out['checks_fail'],out['continuous_rows'],out['restore_cuts'],out['restore_rows']);assert out['checks_fail']==0
