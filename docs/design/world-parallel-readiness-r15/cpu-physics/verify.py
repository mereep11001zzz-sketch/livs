"""Independent geometry/force proxy evidence. Permission and receipt authority live in the native caller."""
import csv,json,hashlib,sys,math
from pathlib import Path
from collections import defaultdict
p=Path(sys.argv[1]); profiles=Path(sys.argv[2]); r14=Path(sys.argv[3])
cols="x_mm y_mm z_mm qx qy qz qw vx_mm_s vy_mm_s vz_mm_s wx wy wz added persisted".split()
rows={}; counts=defaultdict(int); checks=[]
def ck(n,test,detail=None):
    checks.append(dict(name=n,passed=bool(test),detail=detail))
    if not test: print("FAIL",n,detail)
cases={}; spans=defaultdict(list)
for l in profiles.read_text().splitlines():
    if not l or l.startswith('#'):continue
    s=l.split()
    if s[0]=='CASE':cases[s[1]]=int(s[3])
    else:spans[s[1]].append(tuple(map(float,s[2:])))
with (p/'pose.csv').open() as f:
    for r in csv.DictReader(f):
        key=(r['case'],int(r['tick']),int(r['body']))
        phase=r.pop('phase')
        if phase=='continuous':
            assert key not in rows;rows[key]=r
        else:
            assert rows[key]==r,(key,phase)
            counts[(key[0],phase)]+=1
ck('all scheduled cases and full replay',len(rows)==sum(2*(n+1) for n in cases.values()) and all(counts[n,'replay']==2*(mx+1) for n,mx in cases.items()))
cuts=[(n,int(ph.split('-')[1]),v) for (n,ph),v in counts.items() if ph.startswith('restore-')]
ck('all restore rows exact',all(v==2*(cases[n]-t) for n,t,v in cuts),len(cuts))
def v(n,t,b,k):return float(rows[n,t,b][k])
def pos(n,t,b):return tuple(v(n,t,b,k) for k in ('x_mm','y_mm','z_mm'))
def d(n,t,b=1):return math.dist(pos(n,t,b),pos(n,0,b))
def same(a,b,t):return all(rows[a,t,i][k]==rows[b,t,i][k] for i in (0,1) for k in cols)
def ep(n):return cases[n]
ck('all physical values finite',all(math.isfinite(float(r[k])) for r in rows.values() for k in cols))
ck('step displacement <=20mm',max(math.dist(pos(n,t,b),pos(n,t-1,b)) for n,t,b in rows if t)>0 and max(math.dist(pos(n,t,b),pos(n,t-1,b)) for n,t,b in rows if t)<20)
ck('support heights',max(abs(v(n,t,b,'y_mm')-(700 if b==0 else 400)) for n,t,b in rows)<.1)
ck('orientation norm',max(abs(sum(v(n,t,b,k)**2 for k in ('qx','qy','qz','qw'))-1) for n,t,b in rows)<2e-5)
ck('input schedule exact',all((v(n,t,b,'cmd_vx'),v(n,t,b,'cmd_vz'))==next(((vx,vz) for lo,hi,vx,vz in spans[n] if lo<=t<=hi),(0.,0.)) for n,t,b in rows))
ck('no requested input at rest/revoked',all(same('denied','regrant',t) for t in range(241)))
ck('routine positive moves object >100mm',d('allowed',ep('allowed'))>100,d('allowed',ep('allowed')))
ck('denied control physical displacement <0.1mm',d('denied',ep('denied'))<.1,d('denied',ep('denied')))
ck('static box unchanged under actuation',all(pos('stationary',t,1)==pos('stationary',0,1) for t in range(ep('stationary')+1)))
ck('regrant delayed actuation same end geometry',abs(d('regrant',ep('regrant'))-d('allowed',ep('allowed')))<.1)
ck('interruption common state exact until renewed input',all(same('interrupted','interrupted-no-regrant',t) for t in range(241)))
ck('revoke during already moving: coast not teleport',d('interrupted-no-regrant',180)>d('interrupted-no-regrant',90),[d('interrupted-no-regrant',90),d('interrupted-no-regrant',180)])
ck('interruption without regrant cannot meet 100mm',d('interrupted-no-regrant',ep('interrupted-no-regrant'))<100)
ck('interruption with new authorized input physically moves',d('interrupted',ep('interrupted'))>100)
ck('duplicate-input negative: second input causes extra motion if not deduped',d('duplicate-input-negative',ep('duplicate-input-negative'))-d('allowed',ep('allowed'))>100)
ck('native bridge source library retains R14 hash',hashlib.sha256((p.parent/'build/liblivs_physics_bridge.a').read_bytes()).hexdigest()==hashlib.sha256(r14.read_bytes()).hexdigest())
metrics={}
for n,mx in cases.items():
    metrics[n]=dict(ticks=mx,box_displacement_mm=d(n,mx),proxy_displacement_mm=d(n,mx,0),end_box_z=v(n,mx,1,'z_mm'),first_contact_tick=next((t for t in range(mx+1) if v(n,t,0,'added')+v(n,t,0,'persisted')>0),None),first_100mm_tick=next((t for t in range(mx+1) if d(n,t)>100),None))
    ck(n+' residual terminal horizontal speed <.01mm/s',max(math.hypot(v(n,mx,b,'vx_mm_s'),v(n,mx,b,'vz_mm_s')) for b in (0,1))<.01)
out=dict(scope='independent finite-force translation proxy, not articulated Liv or permission/receipt authority',checks_pass=sum(c['passed'] for c in checks),checks_fail=sum(not c['passed'] for c in checks),checks=checks,continuous_rows=len(rows),replay_rows=sum(v for (n,ph),v in counts.items() if ph=='replay'),restore_cuts=len(cuts),restore_rows=sum(v for n,t,v in cuts),metrics=metrics,pose_sha256=hashlib.sha256((p/'pose.csv').read_bytes()).hexdigest(),production_authorization=False)
(p/'RESULT.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(out['checks_pass'],out['checks_fail'],len(rows),out['replay_rows'],len(cuts),out['restore_rows'])
assert out['checks_fail']==0
