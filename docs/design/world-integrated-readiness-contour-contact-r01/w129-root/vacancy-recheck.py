"""Skill-specific conditional vacancy coverage. No applicant, worker, or tour invented."""
import gzip,json,hashlib,pathlib,collections,math
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import csc_matrix
P=pathlib.Path(__file__).resolve().parent; B=P.parent
R=B/'w129-daily/route-normal.json.gz'; S=B/'w127-staff/exact-only/staff-duty-plan.json';F=B/'w128-facility/audit.json'
raw=json.load(gzip.open(R,'rt'));roster=next(v for v in json.loads(S.read_text())['variants'] if v['scenario']=='exact_duration_matched_75pct')
T=12; N=1440*T;Q=30*T
targets={(x['hub'],x['facility']):x['wait'] for x in json.loads(F.read_text())['skill_gap'] if x['wait'] and x['facility'].startswith(('WORK','SCHOOL'))}
assert sum(targets.values())==188
def windows(a):
 x=np.r_[False,a,False];i=np.flatnonzero(x[1:]!=x[:-1]);return [[int(s),int(e)] for s,e in zip(i[::2],i[1::2])]
def slots(need):
 # 30-min grid schedule library. <=240 continuous; one 30 min break if >240 paid; <=480 paid. 
 lo,hi=np.flatnonzero(need)[[0,-1]]; hi+=1
 candidates=[];masks=[]
 for a in range(lo,hi):
  for b in range(a+1,min(hi,a+8)+1):
   mask=np.zeros(48,dtype=int);mask[a:b]=1
   candidates.append([[a*30,b*30]]);masks.append(mask)
  for b in range(a+3,min(a+17,hi)+1):
   for c in range(a+1,b-1):
    if c-a>8 or b-c-1>8 or b-a-1>16:continue
    mask=np.zeros(48,dtype=int);mask[a:b]=1;mask[c]=0
    candidates.append([[a*30,c*30],[(c+1)*30,b*30]]);masks.append(mask)
 A=np.array(masks,dtype=float).T;paid=A.sum(axis=0)*30
 # Lexicographic objective: min headcount first, then paid person-min.
 result=milp(100000+paid,integrality=np.ones(len(candidates)),bounds=Bounds(np.zeros(len(candidates)),np.full(len(candidates),max(need))),constraints=LinearConstraint(csc_matrix(A),need,np.inf),options={'time_limit':12})
 if result.x is None:raise RuntimeError(result.message)
 x=np.rint(result.x).astype(int);assert np.all(A@x>=need)
 chosen=[dict(vacancy_slot_id=f'V{i:04d}',paid_windows_min=win,paid_minutes=sum(b-a for a,b in win),multiplicity=int(k)) for i,(win,k) in enumerate(zip(candidates,x)) if k]
 return chosen,int(x.sum()),int(paid@x),int(result.status),float(result.mip_gap)
rows=[];scope=[]
for hub in roster['hubs']:
 h=hub['hub_id'];actual=next(x for x in raw['results'] if x['hub_id']==h)
 arr={e['worker_id']:e['tick'] for e in actual['staff_events'] if e['kind']=='arrive'}
 for fac in hub['facilities']:
  fid=fac['facility_id']; req=fac['staff_by_role']
  if not req:continue
  op=np.zeros(N,bool)
  for a,b in fac['nominal_opening_min']:op[a*T:b*T]=True
  skills={k:np.zeros(N,dtype=int) for k in req}
  workers=[w for w in hub['workers'] if w['facility_id']==fid]
  for w in workers:
   if w['worker_id'] not in arr:continue
   for a,b in w['work_min']:
    t=max(a*T,arr[w['worker_id']]);skills[w['skill']][t:b*T]+=1
  full=op.copy()
  for k,n in req.items():full &= skills[k]>=n
  assert full.sum()==actual['staff_gate_ticks'].get(fid,0),(h,fid,full.sum(),actual['staff_gate_ticks'].get(fid,0))
  scope.append({'hub':h,'facility':fid,'staff_gate_minutes':full.sum()/T,'nominal_minutes':op.sum()/T})
  if (h,fid) not in targets:continue
  for k,n in req.items():
   missing=np.where(op,np.maximum(n-skills[k],0),0)
   need=missing.reshape(48,Q).max(axis=1)
   if np.any(need):
    chosen,count,total,status,gap=slots(need)
   else:chosen,count,total,status,gap=[],0,0,0,0.
   # Vacancy slots never represent Liv IDs. Verify minute-grid conservatively covers all raw ticks.
   cov=np.zeros(N,int)
   for slot in chosen:
    for a,b in slot['paid_windows_min']:cov[a*T:b*T]+=slot['multiplicity']
   assert np.all(cov>=missing)
   rows.append(dict(hub=h,facility=fid,skill=k,required_simultaneous=n,wait_facility=targets[h,fid],target_gap_person_min=float(missing.sum()/T),grid_gap_person_min=int(need.sum()*30),absolute_lower_bound_heads=max(int(missing.max()),math.ceil(missing.sum()/T/480)),headcount_30min_grid=count,paid_person_minutes=total,solver_status=status,mip_gap=gap,gap_by_half_hour=need.tolist(),missing_by_count={str(i):windows(missing==i) for i in range(1,n+1) if np.any(missing==i)},vacancy_slots=chosen))
out={'source_sha256':{str(p.relative_to(B)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [R,S,F]},'source_case':'W129 route-normal, every worker/episode unchanged. Conditional vacancies only, no actual persons. No assignment or operational forecast.','assumed_policy':'30min lattice, paid duty <=480min, max continuous paid duty 240min, minimum 30min unpaid break for split shifts, each vacancy stays one facility and skill, no overtime or transfers. Candidate headcount optimized on this restricted library; lower bound unconstrained.', 'totals':dict(vacancies=sum(x['headcount_30min_grid'] for x in rows),paid_min=sum(x['paid_person_minutes'] for x in rows),gap_min=sum(x['target_gap_person_min'] for x in rows),lower_heads=sum(x['absolute_lower_bound_heads'] for x in rows),optimal_runs=sum(x['solver_status']==0 for x in rows),runs=len(rows)), 'strict':{'workforce':376,'new_confirmed_candidates':0,'additional_verified_skill_coverage':0,'additional_claimed_home_returns':0,'confirmed_recruitment':False,'normal_home_returns':7201,'waiting_facility':188,'no_path':25,'demand':7414},'scope':scope,'rows':rows}
(P/'vacancy-ledger-route-normal.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['totals'])
for h in roster['hubs']:
 print(h['hub_id'],[(x['facility'],x['skill'],x['target_gap_person_min'],x['headcount_30min_grid'],x['paid_person_minutes']) for x in rows if x['hub']==h['hub_id']])
