"""Independent actual Jolt states from synthetic authority-controlled force streams."""
from pathlib import Path
from collections import defaultdict
import csv,json,math,hashlib
P=Path(__file__).resolve().parent;f=P/'results/pose.csv';rows={};counts=defaultdict(int);checks=[]
def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d));assert b,(n,d)
for r in csv.DictReader(f.open()):
 key=r['case'],int(r['tick']),int(r['body']);phase=r.pop('phase')
 if phase=='continuous':assert key not in rows;rows[key]=r
 else:assert rows[key]==r,(key,phase);counts[key[0],phase]+=1
names=sorted({n for n,t,b in rows})
def pos(n,t,b):return tuple(float(rows[n,t,b][k]) for k in ('x_mm','y_mm','z_mm'))
def vel(n,t,b):return tuple(float(rows[n,t,b][k]) for k in ('vx_mm_s','vy_mm_s','vz_mm_s'))
def disp(n,t):return math.dist(pos(n,t,1),pos(n,0,1))
def same(a,b,t):
 keys=set(rows[a,t,0])-{'case','cmd_vx','cmd_vz'}
 return all(rows[a,t,i][k]==rows[b,t,i][k] for i in (0,1) for k in keys)
ck('five complete runs, 480 ticks',len(rows)==5*481*2)
ck('exact full replay',sum(z for (n,ph),z in counts.items() if ph=='replay')==len(rows))
cuts=[(n,int(ph.split('-')[1]),z) for (n,ph),z in counts.items() if ph.startswith('restore-')]
ck('exact restore all original rows',all(z==2*(480-t) for n,t,z in cuts),len(cuts))
ck('same initial rigid capsule and object',all(pos(n,0,0)==pos(names[0],0,0) and pos(n,0,1)==pos(names[0],0,1) for n in names))
ck('strict and finish exact pre-boundary physics',all(same('strict-expiry','existing-finish',t) for t in range(351)))
ck('no input post-expiry',all(float(rows['strict-expiry',t,0]['cmd_vz'])==0 for t in range(351,481)))
ck('explicit continuation input till408',all(float(rows['existing-finish',t,0]['cmd_vz'])==1000 for t in range(351,409)))
ck('never rollback physical state',all(math.dist(pos(n,t,b),pos(n,t-1,b))<20 for n,t,b in rows if t>0))
ck('strict expiry body momentum persists (not reset)',math.dist(pos('strict-expiry',351,0),pos('strict-expiry',350,0))>0)
ck('strict expiry object momentum persists (not reset)',disp('strict-expiry',351)>disp('strict-expiry',350))
ck('strict expiry physical effect smaller than finish-existing',0<disp('strict-expiry',480)<disp('existing-finish',480),[disp('strict-expiry',480),disp('existing-finish',480)])
ck('post-year new start refusal no displacement',disp('reject-post-year',480)<.01)
ck('static controls zero displacement',all(disp(n,480)<.01 for n in ('strict-static','finish-static')))
ck('all finite poses, velocity',all(math.isfinite(v) for n,t,b in rows for v in pos(n,t,b)+vel(n,t,b)))
ck('all final capsule settled',all(math.sqrt(sum(x*x for x in vel(n,480,0)))<.01 for n in names))
metrics={n:dict(capsule_at_boundary=pos(n,350,0),capsule_after_boundary=pos(n,351,0),box_at_boundary=pos(n,350,1),box_after_boundary=pos(n,351,1),box_drift_after_boundary_mm=disp(n,480)-disp(n,350),box_displacement_final_mm=disp(n,480),final_capsule=pos(n,480,0),final_box=pos(n,480,1)) for n in names}
out=dict(scope='Independent actual Jolt finite rigid body under externally declared synthetic command deck; semantic admission separately tested by D/E1.',checks_pass=len(checks),checks_fail=0,checks=checks,metrics=metrics,continuous_rows=len(rows),restore_cuts=len(cuts),restore_rows=sum(z for _,_,z in cuts),pose_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),production_authorization=False)
(P/'results/CONTROL-RESULT.json').write_text(json.dumps(out,indent=2)+'\n');print(out['checks_pass'],len(rows),len(cuts),metrics)
