"""Audit saved computations. Does not imply physical validation or production."""
import pathlib,json,math,hashlib,numpy as np
P=pathlib.Path('.');load=lambda n:json.load(open(P/n))
jobs=load('matrix.json');rows={v['key']:v for v in [json.load(open(p)) for p in sorted((P/'parts').glob('*.json'))]}
old={v['key']:v['row'] for v in load('R20-MATCHED-CONTROLS.json')}
gates=load('GATES-FROZEN.json');checks=[]
def check(scope,key,passed,value=None,limit=None):checks.append(dict(scope=scope,key=key,pass_=bool(passed),value=value,limit=limit))
budget=load('budget-results.json')
for r in budget['rows']:
 check('parent_only','positive|conservative',r['min_N']>=-1e-12 and r['ledger_error']<=1e-10 and r['violation']<=1e-12,r['ledger_error'],1e-10)
for r in budget['thermal']:
 check('thermal','heat+count',r['residual']<=1e-12 and r['min_N']>=-1e-12 and r['violation']<=1e-12,r['residual'],1e-12)
sc=load('sweep-control-results.json')
for r in sc:
 check('continuous_local','analytic+heat+positive',r['positive'] and r['droplet_error']<1e-12 and r['heat_error']<1e-12 and r['event_error']<1e-10 and r['heat_used']<=r['heat']+1e-12,max(r['droplet_error'],r['heat_error'],r['event_error']),1e-10)
for j in jobs:
 k=j['key'];r=rows.get(k)
 if not r:
  check('completion',k,False,'MISSING');continue
 check('input',k,all(r[a]==j[a] for a in ['case','n','B','dtcap','mode','shape','collision_mode','vapor_mode','cohorts','collision_scheme','collision_dt','representation']),None)
 if k.startswith('control-dry_snow'):
  valid=(not r['completed'] and r['reason']=='initial unresolved mass' and r['time_s']==0)
  check('expected_refusal',k,valid,r['reason'])
  continue
 check('completion',k,r['completed'] and abs(r['time_s']-j['duration'])<1e-9,r['reason'])
 if not r['completed']:continue
 for field in ['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative']:
  check('conservation',k+'|'+field,r[field]<=1e-10,r[field],1e-10)
 check('overflow',k,r['overflow_kg']/r['initial_water']<=1e-9,r['overflow_kg']/r['initial_water'],1e-9)
 check('collision_budget',k,max(r['collision_viol'][:2])<=1e-12,max(r['collision_viol'][:2]),1e-12)
 check('closure_physical',k,r['closure_aux'][2]==0,r['closure_aux'][2],0)
 d=r['closure_diagnostics']
 for name,i in [('M2',4),('MR',6),('MV',8)]:
  if d[i+1]>0:check('closure_moment',k+'|'+name,d[i]/d[i+1]<=1e-10,d[i]/d[i+1],1e-10)
 # Fallback is not silent; retained as a separate unresolved criterion.
 check('closure_fallback',k,d[16]==0,d[16],0)
 z=np.load(P/'parts'/(k+'.npz'));X=z['state']
 check('state',k,np.isfinite(X).all() and X.min()>=-1e-10 and not np.any(X[:,:,:,2]>X[:,:,:,1]+1e-13),float(X.min()))
# Actual frozen matched short baseline scalar equality
check('replay','R20-B matched 600s ground',rows.get('short-2-0.625',{}).get('ground_total')==old['batch-000']['ground_total'],rows.get('short-2-0.625',{}).get('ground_total'),old['batch-000']['ground_total'])
replay=load('R20-EXACT-REPLAY.json')
for k,v in replay['results'].items():check('R20_exact_array_replay',k,v,v)
# Compare full case pairs at same outer steps, physical inputs, depth.
pairs=[]
def compare(name,a,b,full):
 if a is None or b is None or not(a['completed'] and b['completed']):return
 ga=a['ground_total'];gb=b['ground_total'];diff=abs(ga-gb);lim=max(.03,.1*abs(gb))
 pairs.append(dict(name=name,coarse=ga,fine=gb,abs_diff=diff,relative_diff=diff/max(abs(gb),1e-300),original_threshold=lim,full=full,pass_original=diff<=lim))
 # Near-zero short results can meet absolute acceptance vacuously;
 # report relative difference without elevating short pass to full gate.
 if full:check('full_time_convergence',name,diff<=lim,diff,lim)
compare('R20-B hard20 .625→.3125',old['batch-001'],old['batch-002'],True)
for k in [2,3,4,6,7]:
 compare(f'short {k} 1.25→.625',rows.get(f'short-{k}-1.25'),rows.get(f'short-{k}-0.625'),False)
compare('two-cohort SSPRK2 1.25→.625',rows.get('rk-8-1.25'),rows.get('rk-8-0.625'),False)
compare('pair-survival 1.25→.625',rows.get('full-6-1.25'),rows.get('full-6-0.625'),True)
compare('pair-survival .625→.3125',rows.get('full-6-0.625'),rows.get('full-6-0.3125'),True)
compare('continuous small riming 1.25→.625 short',rows.get('sweep-9-1.25'),rows.get('sweep-9-0.625'),False)
compare('continuous small riming .625→.3125 short',rows.get('sweep-9-0.625'),rows.get('sweep-9-0.3125'),False)
compare('continuous small riming 1.25→.625 full',rows.get('sweepfull-9-1.25'),rows.get('sweepfull-9-0.625'),True)
# reference model (not observations)
ref=.208965743855
for k,r in rows.items():
 if k.startswith(('full-','sweepfull-')) and r['completed']:
  check('WSM6_comparison',k,abs(r['ground_total']-ref)<=.05,abs(r['ground_total']-ref),.05)
nobase=P/'parts/nocollision-2.npz'
if nobase.exists():
 a=np.load(nobase)
 for k in [6,8,9]:
  b=P/f'parts/nocollision-{k}.npz'
  if b.exists():
   z=np.load(b);equal=all(np.array_equal(a[f],z[f]) for f in a.files)
   check('no_collision',str(k),equal,equal)
counts={}
for c in checks:
 q=counts.setdefault(c['scope'],[0,0]);q[0 if c['pass_'] else 1]+=1
out=dict(planned=len(jobs),available=len(rows),complete=sum(r['completed'] for r in rows.values()),expected_initial_refusals=sum(k.startswith('control-dry_snow') and not r['completed'] for k,r in rows.items()),unavailable=[j['key'] for j in jobs if j['key'] not in rows],unexpected_stops=[k for k,r in rows.items() if not r['completed'] and not k.startswith('control-dry_snow')],scopes=counts,checks=checks,pairs=pairs,reference_model=ref,model_adopted=False)
(P/'audit-results.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['checks','pairs']},indent=2))
for r in pairs:print(r)
