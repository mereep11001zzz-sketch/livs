import json,numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent
load=lambda n:json.load(open(p/n))
g=load('GATES-FROZEN.json');rows=load('sectional-results.json');bounded=load('bounded-results.json');bi=load('bounded-init-controls.json');box=load('box-controls.json');py=load('pysdm-results.json');rain=load('rain-breakup-results.json');sort=load('sorting-controls.json');ice=load('ice-fragment-controls.json');R10=load('R10-matched-ground.json');R11=load('R11-matched-ground.json')
checks=[]
def rec(name,ok,value,limit):checks.append(dict(name=name,status='PASS' if ok else 'FAIL',value=value,criterion=limit))
def le(name,val,lim):rec(name,val<=lim,val,lim)
allr=rows+bounded
rec('planned baseline+bounded cases',len(rows)==64 and len(bounded)==9,[len(rows),len(bounded)],[64,9])
for k in ['water','energy','number']:le(k+' relative ledger',max(r[k+'_relative'] for r in allr),g[k+'_relative_max'])
rec('all original-spectrum columns full duration',all(x['completed'] for x in rows),sum(not x['completed'] for x in rows),0)
rec('all bounded-spectrum snow columns full duration',all(x['completed'] for x in bounded),sum(not x['completed'] for x in bounded),0)
A=np.load(p/'sectional-profiles.npz');B=np.load(p/'bounded-profiles.npz')
rec('all saved PSD arrays finite and nonnegative',all(np.isfinite(a[x['key']+'-prof']).all() and a[x['key']+'-prof'].min()>=0 for l,a in [(rows,A),(bounded,B)] for x in l),len(allr),'all')
rec('explicit overflow mass records valid',all(x['overflow_kg']>=0 and abs(a[x['key']+'-overflow'][:,:,0].sum()-x['overflow_kg'])<1e-12 for l,a in [(rows,A),(bounded,B)] for x in l),len(allr),'all')
le('bounded initial mass unchanged',max(x['relative_mass_difference'] for x in bi),1e-10)
le('bounded initial count difference (near-zero mass nucleus treatment)',max(x['relative_number_difference'] for x in bi),.001)
le('bounded initial unresolved mass',max(x['bounded_initial_overflow'] for x in bi),1e-12)
le('fixed-pivot mass exact',max(x['relative_mass_error'] for x in box['pivot']),1e-12)
le('fixed-pivot number exact including disappearance and overflow',max(x['relative_number_error'] for x in box['pivot']),1e-12)
le('constant-kernel aggregation and breakup number analytic',max(x['max_number_relative'] for x in box['boxes']),g['box_moment_relative_max'])
le('constant-kernel mass',max(x['max_mass_relative'] for x in box['boxes']),1e-10)
for bn in [32,48,64,96]:
 le(f'aggregation M2 analytic {bn} pivots',max(x['max_second_moment_relative'] for x in box['boxes'] if x['B']==bn and x['forced_fragment']==0),g['box_moment_relative_max'])
le('riming independent enthalpy temperature',max(x['error_T'] for x in box['riming']),1e-8)
le('riming mass closure',max(x['mass_abs'] for x in box['riming']),1e-12)
le('riming collector count unchanged',max(x['ice_count_error'] for x in box['riming']),1e-8)
le('ballistic FV 96 bins 160 cells',max(max(abs(x['N_FV']-x['N_ref']),abs(x['M_FV']-x['M_ref'])) for x in sort if x['B']==96 and x['n']==160),g['sorting_abs_max'])
le('ballistic mass closure',max(x['mass_relative'] for x in sort),1e-10)
le('ballistic count closure',max(x['number_relative'] for x in sort),1e-10)
rec('ice breakup positive and zero-control both',any(x['phase']==1 and x['break_events']>0 for x in ice) and all(x['break_events']==0. for x in ice if not x['breakup']),sum(x['phase']==1 and x['break_events']>0 for x in ice),'positive and disabled zero')
le('collision fragmentation mass conservation',max(x['mass_relative'] for x in ice),1e-10)
le('collision fragmentation number conservation',max(x['number_relative'] for x in ice),1e-10)
le('actual PySDM box mass closure',max(x['mass_rel'] for x in py),1e-10)
le('actual PySDM 4000 superdroplet count analytic',max(x['max_N_rel'] for x in py if x['n_sd']==4000),.03)
# Physical breakup candidate comparison is not a matched-kernel qualification;
# criterion explicitly exploratory: 20% final number difference.
phys=[x for x in rain if x['model']!='candidate' and x['n_sd']==4000]
target=np.mean([x['final_N'] for x in phys if x['breakup']])
cand=next(x for x in rain if x['key']=='candidate-96-True')
le('exploratory physical breakup final count versus Straub',abs(cand['final_N']-target)/target,.20)
# baseline same column as R10, R11, no shape/toggle selection or partial ground
compare=[]
for j,c in enumerate(['clear','warm_cloud','supercooled_unseeded','mixed_seeded','cold_snow','warm_nose_snow','dry_snow','homogeneous_cold']):
 r=next(x for x in rows if x['key']==f'case-{5*j+1:03}')
 ref=next(x for x in R10 if x['case']==c and x['n']==80 and x['dtcap']==2.5)
 r11=next(x for x in R11 if x['case']==c and x['method']=='mono')
 comp=dict(case=c,WRF=ref['WRF'],R10=ref['R10_moment'],R11=r11['R11'],R11_time=r11['time_s'],R12=r['ground_total'] if r['completed'] else None,R12_time=r['time_s'],R12_overflow=r['overflow_kg'],R12_riming=r['ledger'][4],R12_completed=r['completed'],pass_ref=r['completed'] and abs(r['ground_total']-ref['WRF'])<=g['ground_reference_abs_kg_m2'])
 compare.append(comp)
rec('all eight same-input precipitation references',all(x['pass_ref'] for x in compare),sum(not x['pass_ref'] for x in compare),0)
for field,offset in [('particle-grid',2),('vertical-grid',3),('timestep',4)]:
 details=[]
 for j,c in enumerate(compare):
  a=next(x for x in rows if x['key']==f'case-{5*j+1:03}');b=next(x for x in rows if x['key']==f'case-{5*j+offset:03}')
  tol=max(g['ground_grid_abs_floor_kg_m2'],g['ground_grid_relative_max']*abs(b['ground_total']))
  details.append(dict(case=c['case'],passed=a['completed'] and b['completed'] and abs(a['ground_total']-b['ground_total'])<=tol,delta=abs(a['ground_total']-b['ground_total']) if a['completed'] and b['completed'] else None,tol=tol))
 rec('all eight '+field+' convergence',all(x['passed'] for x in details),details,'all 8')
out=dict(checks=checks,passed=sum(x['status']=='PASS' for x in checks),failed=sum(x['status']=='FAIL' for x in checks),baseline_complete=sum(x['completed'] for x in rows),bounded_complete=sum(x['completed'] for x in bounded),compare=compare,physical_breakup=dict(PYSDM_4000_mean=float(target),candidate_96=float(cand['final_N']),relative_diff=float(abs(cand['final_N']-target)/target)),global_status='FAIL R06; no global run')
(p/'audit-results.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
