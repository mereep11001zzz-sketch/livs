"""Independently compare continuous, replay and restoration rows, controls, and R13 prefixes."""
import sys,csv,json,pathlib,hashlib,math
from collections import defaultdict
root=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path(__file__).parent/'results'
prior=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else pathlib.Path(__file__).parents[2]/'parallel-r13/cpu-physics/results/native-pose.csv'
f=root/'pose.csv';rows={};same=defaultdict(int);checks=[];mismatch=[]
def ck(n,b,d=None):
 checks.append(dict(name=n,pass_=bool(b),detail=d))
 if not b:mismatch.append(n)
for r in csv.DictReader(f.open()):
 k=(r['case'],int(r['tick']),int(r['body']));q={x:y for x,y in r.items() if x!='phase'}
 if r['phase']=='continuous':
  if k in rows:mismatch.append('duplicate '+str(k))
  rows[k]=q
 else:
  if rows.get(k)!=q:mismatch.append('row mismatch '+str(k)+' '+r['phase'])
  same[(r['case'],r['phase'])]+=1
names=sorted({n for n,t,b in rows});maxima={n:max(t for a,t,b in rows if a==n) for n in names}
ck('10 cases all 1000 ticks',len(names)==10 and all(t==1000 for t in maxima.values()),maxima)
ck('continuous samples 20020',len(rows)==20020,len(rows))
ck('full replay samples exact',sum(v for (n,phase),v in same.items() if phase=='replay')==len(rows) and not mismatch)
cuts=[(n,phase,v) for (n,phase),v in same.items() if phase.startswith('restore-')]
ck('84 restore phase rows exact',len(cuts)==84 and all(v==2*(1000-int(phase.split('-')[1])) for n,phase,v in cuts) and not mismatch,sum(v for n,phase,v in cuts))
cols=['x_mm','y_mm','z_mm','qx','qy','qz','qw','vx_mm_s','vy_mm_s','vz_mm_s','wx','wy','wz','added','persisted']
def val(n,t,b,k):return float(rows[n,t,b][k])
def pos(n,t,b):return [val(n,t,b,k) for k in ('x_mm','y_mm','z_mm')]
def equal(n,m,t):
 return all(rows[n,t,b][k]==rows[m,t,b][k] for b in (0,1) for k in cols)
def dist(a,b):return math.dist(a,b)
ck('all finite',all(math.isfinite(float(r[k])) for r in rows.values() for k in cols))
ck('floor/support heights',max(abs(val(n,t,b,'y_mm')-(700 if b==0 else 400)) for n,t,b in rows)<.1)
ck('orientation norm',max(abs(sum(val(n,t,b,k)**2 for k in ('qx','qy','qz','qw'))-1) for n,t,b in rows)<2e-5)
ck('bounded velocity',max(math.hypot(val(n,t,b,'vx_mm_s'),val(n,t,b,'vz_mm_s')) for n,t,b in rows)<1200.)
ck('bounded actual per-tick translation',max(dist(pos(n,t,b),pos(n,t-1,b)) for n,t,b in rows if t>0)<20.)
ck('D common physical prefix to240',all(equal('D-paused','D-resumed',t) for t in range(241)))
ck('longer pause common prefix to320',all(equal('paused','resumed',t) and equal('paused','reverse',t) for t in range(321)))
ck('D-first120 physical matches uninterrupted',all(equal('D-paused','uninterrupted',t) for t in range(121)))
ck('stationary furniture remains blocked',abs(val('D-paused',1000,1,'z_mm')-1400)<425.1)
ck('resumed body and box clear conservative goal',abs(val('D-resumed',1000,0,'z_mm')-1400)>325.1 and abs(val('D-resumed',1000,1,'z_mm')-1400)>425.1)
ck('fixed box exact stationary',all(pos('static',t,1)==pos('static',0,1) for t in range(1001)))
ck('reverse releases contact and box stays',pos('reverse',1000,1)==pos('paused',1000,1) and val('reverse',1000,0,'z_mm')<val('paused',1000,0,'z_mm')-500)
ck('goal clearing differs from continuous equal total duration',abs(val('resumed',1000,1,'z_mm')-val('uninterrupted',1000,1,'z_mm'))>20)
# Direct independent comparison to prior R13 originals; exact except string column labels.
lookup={0:'D-noinput',120:'D-paused',260:'D-single260',270:'D-single270'}
count=0;diff=0
for r in csv.DictReader(prior.open()):
 if r['phase']!='continuous':continue
 name=lookup[int(r['duration'])];t=int(r['tick']);b=int(r['body'])
 q=rows[name,t,b]
 if any(r[k]!=q[k] for k in cols):diff+=1
 count+=1
ck('R13 all four schedules 600-tick exact',count==4*601*2 and diff==0,{'rows':count,'mismatch':diff})
metrics={}
for n in names:
 d={'first_pair_contact_tick':next((t for t in range(1001) if val(n,t,0,'added')+val(n,t,0,'persisted')>0),None),'end_proxy_z':val(n,1000,0,'z_mm'),'end_box_z':val(n,1000,1,'z_mm'),'box_displacement_mm':dist(pos(n,1000,1),pos(n,0,1))}
 d['max_speed_mm_s']=max(math.hypot(val(n,t,b,'vx_mm_s'),val(n,t,b,'vz_mm_s')) for b in (0,1) for t in range(1001));metrics[n]=d
 residual=max(abs(val(n,1000,b,k)) for b in (0,1) for k in ('vx_mm_s','vz_mm_s'))
 ck(n+' end position stable + residual<1e-3 mm/s',residual<.001 and all(pos(n,750,b)==pos(n,1000,b) for b in (0,1)),residual)
out={'scope':'finite force proxy/household contact, not articulated human or task permission authority','checks_pass':sum(x['pass_'] for x in checks),'checks_fail':sum(not x['pass_'] for x in checks),'checks':checks,'row_mismatches':mismatch[:20],'continuous_rows':len(rows),'replay_rows':sum(v for (n,p),v in same.items() if p=='replay'),'restore_rows':sum(v for n,p,v in cuts),'restore_cuts':len(cuts),'prior_R13_exact_rows':count,'metrics':metrics,'pose_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'production_authorization':False}
(root/'RESULT.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(out['checks_pass'],out['checks_fail'],len(rows),out['replay_rows'],out['restore_rows'],len(cuts))
for x in checks:
 if not x['pass_']:print('FAIL',x)
assert not mismatch
