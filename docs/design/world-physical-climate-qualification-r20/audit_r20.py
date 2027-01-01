import pathlib,json,numpy as np,collections
p=pathlib.Path('.');checks=[];comparisons=[];diagnostics=[]
def check(name,ok,value=None,limit=None):checks.append(dict(name=name,pass_=bool(ok),value=value,limit=limit))
local=json.load(open('local-controls.json'));box=json.load(open('mixed-box-results.json'));order=json.load(open('order-controls.json'))
for i,r in enumerate(local):
 k=f'local-{i:04}';e=r['six_moment_relative'];primary=r['primary']
 check(k+'_physical',r['valid'])
 check(k+'_extensive',r['extensive_max']<=1e-10,r['extensive_max'],1e-10)
 # raw second moment, not variance relative to an arbitrarily tiny variance
 j=0 if primary==0 or primary==3 else 3 if primary==1 else 4
 check(k+'_primary_raw_moment',e[j]<=1e-10,e[j],1e-10)
 # Mass-primary raw correlations. Exact covariance is not guaranteed on
 # constrained projection; record a failed exact criterion honestly.
 if primary==0:
  for j,n in ((1,'MR'),(2,'MV')):check(k+'_'+n,e[j]<=1e-10,e[j],1e-10)
 if primary==1:check(k+'_RV',e[5]<=1e-10,e[5],1e-10)
 if primary==2:check(k+'_RV',e[5]<=1e-10,e[5],1e-10)
 check(k+'_no_covariance_reduction',r['alpha']>=1-1e-10,r['alpha'],1.)
diagnostics.append(dict(kind='local_conditional_independent_moments',max_R2=max(r['six_moment_relative'][3] for r in local),max_V2=max(r['six_moment_relative'][4] for r in local),max_RV=max(r['six_moment_relative'][5] for r in local),note='not retained independently; not a conservation-law pass'))
for r in box:
 k=r['key'];e=r['errors']
 check(k+'_mass',r['mass_ledger']<=1e-10,r['mass_ledger'],1e-10)
 check(k+'_number_ledger',r['number_ledger']<=1e-10,r['number_ledger'],1e-10)
 check(k+'_N',e[0]<=.03,e[0],.03)
 for j,n in ((4,'M2'),(5,'MR'),(6,'MV'),(7,'R2'),(8,'V2'),(9,'RV')):
  if r['reference'][j]!=0:check(k+'_'+n,e[j]<=.03,e[j],.03)
for i,r in enumerate(order):
 k=f'order-{i:03}';e=r['error']
 check(k+'_extensive',max(e[:4])<=1e-10,max(e[:4]),1e-10)
 if r['representation']:
  for j,n in ((4,'M2'),(5,'MR'),(6,'MV')):check(k+'_'+n,e[j]<=1e-10,e[j],1e-10)
  if r['family']=='same_mass':check(k+'_same_mass_R2',e[7]<=1e-10,e[7],1e-10)
  check(k+'_no_fallback',r['fallback']==0,r['fallback'],0)
jobs=json.load(open('matrix.json'));batchjobs=json.load(open('batch/batch-matrix.json'));rows={r['key']:r for r in [json.load(open(f)) for f in list(p.glob('parts/*.json'))+list(p.glob('batch/parts/*.json'))]}
refs={r['case']:r['WRF'] for r in json.load(open('R10-matched-ground.json')) if r['n']==80 and r['dtcap']==2.5}
for j in jobs+batchjobs:
 k=j['key']
 if k not in rows:check(k+'_available',False);continue
 r=rows[k]
 check(k+'_completed',r['completed'] and abs(r['time_s']-j['duration'])<1e-9,r['time_s'],j['duration'])
 for n in ('water','energy','number','rime','rime_volume'):check(k+'_'+n,r[n+'_relative']<=1e-10,r[n+'_relative'],1e-10)
 check(k+'_overflow',r['overflow_kg']<=1e-9*r['initial_water'],r['overflow_kg'],1e-9*r['initial_water'])
 path=(p/('batch/parts' if k.startswith('batch-') else 'parts')/f'{k}.npz')
 with np.load(path) as z:
  x=z[k+'-state'];mask=x[:,:,:,0]>0
  m=x[:,:,:,1][mask];rr=x[:,:,:,2][mask];v=x[:,:,:,3][mask]
  # Mass-weighted inequality residual, with no hidden threshold mask;
  # exact intermediate compressed states checked by representative.py.
  residual=float((np.maximum(0.,rr-m)+np.maximum(0.,rr-917*v)+np.maximum(0.,100*v-rr)).sum()/r['initial_water'])
  check(k+'_final_density_envelope',residual<=1e-10,residual,1e-10)

 if r['representation']:
  d=np.array(r['closure_diagnostics']);aux=np.array(r['closure_aux'])
  for col,n in [(4,'M2'),(6,'MR'),(8,'MV')]:
   # ratios of accumulated absolute errors to cumulative input moments
   x=d[col]/max(d[col+1],1e-300)
   check(k+'_closure_'+n,x<=1e-10,float(x),1e-10)
  for n,i in [('physical',2),('first_moments',1)]:
   lim=0. if n=='physical' else 1e-10;check(k+'_closure_'+n,aux[i]<=lim,float(aux[i]),lim)
  check(k+'_no_fallback',d[16]==0,float(d[16]),0) # distinguish exact from fallback
  diagnostics.append(dict(kind='closure',key=k,compressions=d[0],limited=d[1],processed_mass=d[2],limited_mass=d[3],fallback=d[16],fallback_mass=d[17],fallback_mass_fraction=d[17]/max(d[2],1e-300),M2=d[4]/max(d[5],1e-300),MR=d[6]/max(d[7],1e-300),MV=d[8]/max(d[9],1e-300),R2=d[10]/max(d[11],1e-300),V2=d[12]/max(d[13],1e-300),RV=d[14]/max(d[15],1e-300)))
 if r['time_s']==1800 and r['case'] in refs and r['collision_mode']!=3:
  d=abs(r['ground_total']-refs[r['case']]);check(k+'_WSM6_model_comparison',r['completed'] and d<=.05,d,.05)
def pair(a,b,kind,gate=True):
 if a not in rows or b not in rows:return
 x,y=rows[a],rows[b];d=abs(x['ground_total']-y['ground_total']);lim=max(.03,.1*abs(y['ground_total']));ok=x['completed'] and y['completed'] and d<=lim
 if gate:check(kind+'_'+a+'_'+b,ok,d,lim)
 comparisons.append(dict(kind=kind,a=a,b=b,ground_a=x['ground_total'],ground_b=y['ground_total'],difference=d,limit=lim,within_threshold=bool(ok),gate=gate))
pair('case-000','case-001','fixed_inner_convergence')
pair('batch-001','batch-002','batch_fixed_inner_convergence')
pair('case-003','batch-000','stream_vs_batch_600',False)
pair('case-000','batch-001','stream_vs_batch_full_625',False)
pair('case-001','batch-002','stream_vs_batch_full_3125',False)
for i in range(2,12,2):pair(f'case-{i:03}',f'case-{i+1:03}','matched_rep_sensitivity',False)
if 'case-000' in rows:
 old=next(x for x in json.load(open('R19-summary.json')) if x['key']=='case-010');new=rows['case-000'];a=old['ground_total'];b=new['ground_total'];d=abs(a-b);lim=max(.03,.1*b);comparisons.append(dict(kind='R19_two_cohort_vs_R20_matched',a='R19-case-010',b='case-000',ground_a=a,ground_b=b,difference=d,limit=lim,within_threshold=bool(new['completed'] and d<=lim),gate=False))
for k in ('independent_rime_variance','physical_collection_kernel','actual_ice_habit_and_kinetics','unbounded_spectrum','full_coupled_global_climate'):check(k,False,None,'not qualified')
out=dict(local_cases=len(local),box_cases=len(box),order_cases=len(order),columns_available=sum(k.startswith('case-') for k in rows),columns_completed=sum(r['completed'] for k,r in rows.items() if k.startswith('case-')),columns_planned=len(jobs),batch_available=sum(k.startswith('batch-') for k in rows),batch_completed=sum(r['completed'] for k,r in rows.items() if k.startswith('batch-')),batch_planned=len(batchjobs),passed=sum(c['pass_'] for c in checks),failed=sum(not c['pass_'] for c in checks),comparisons=comparisons,diagnostics=diagnostics,checks=checks)
p.joinpath('audit-results.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if not isinstance(v,list)});print('failure classes',collections.Counter(c['name'].split('_')[-1] for c in checks if not c['pass_']))
for c in comparisons:print(c)
