from pathlib import Path
import json,csv,hashlib,math,os
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r08/supply'
if os.environ.get('R09_OUTPUT'):D=Path(os.environ['R09_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
m=T(D/'monthly.tsv');a=T(D/'annual.tsv');c=T(D/'cell-annual.tsv');r=T(D/'route-monthly.tsv');inst=T(D/'instantaneous-checks.tsv');old=T(P/'monthly.tsv');terrain=J(D/'TERRAIN-AUDIT.json')
groups=list(dict.fromkeys(x['group'] for x in m))
def ar(group,case,year,key,data=m,dt=None):
 x=sorted([x for x in data if x['group']==group and x['case']==case and int(x['year'])==year and (dt is None or float(x['dt_h'])==dt)],key=lambda q:int(q['month']))
 return np.array([float(q[key]) for q in x])
def annual(g,case,y):return next(x for x in a if x['group']==g and x['case']==case and int(x['year'])==y)
diag=[]
for g in groups:
 # Compare identical R08 and R09 cases, all ten years; refine candidate separately.
 exact=max(float(abs(ar(g,'R08-3h',y,'runoff_mm')-ar(g,'coupled-3h',y,'runoff_mm',old)).max()) for y in range(1,11))
 old3=ar(g,'coupled-3h',2,'runoff_mm',old);old15=ar(g,'coupled-1.5h',2,'runoff_mm',old)
 s3=ar(g,'symmetric-3h',2,'runoff_mm');s15=ar(g,'symmetric-1.5h',2,'runoff_mm');s075=ar(g,'symmetric-.75h',2,'runoff_mm')
 differ=lambda x,y:float(abs(x-y).sum())
 L0=differ(old3,old15);L1=differ(s3,s15);L2=differ(s15,s075)
 x0=annual(g,'R08-3h',10);x1=annual(g,'symmetric-3h',10)
 cells=[x for x in c if x['case']=='symmetric-3h' and x['group']==g]
 worst=max(cells,key=lambda x:abs(float(x['snow_drift_mm'])+float(x['soil_drift_mm'])))
 diag.append(dict(group=g,R08_match_max_month_mm=exact,old_step_L1_mm=L0,symmetric_3h_1p5h_L1_mm=L1,symmetric_1p5h_0p75h_L1_mm=L2,nontrivial_refinement=bool(L1>1e-8 and L2<L1),improved_vs_R08=bool(L0>1e-8 and L1<L0),R08_year10_periodic=x0['periodic']=='True',symmetric_year10_periodic=x1['periodic']=='True',R08_year10_max_storage_drift_mm=float(x0['max_cell_storage_drift_mm']),symmetric_year10_max_storage_drift_mm=float(x1['max_cell_storage_drift_mm']),worst_cell=dict(coarse_id=int(worst['coarse_id']),snow_drift_mm=float(worst['snow_drift_mm']),soil_drift_mm=float(worst['soil_drift_mm']),energy_drift_Jm2=float(worst['energy_drift_Jm2']),P_mm=float(worst['annual_P_mm']),melt_mm=float(worst['annual_melt_mm']),sublimation_mm=float(worst['annual_sublimation_mm']),runoff_mm=float(worst['annual_runoff_mm']),snow_final_mm=float(worst['snow_final_mm'])),actual_eligible_m3=0))
dump('SURFACE-COMPARISON.json',diag)
rd=[];cap=[];packets=[]
# Fixed demand source, unchanged. Compare only 10-year diagnostic outlet accounting.
need=sorted([x for x in T(R/'parallel-r04/supply/periodic-country-monthly.tsv') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);assert len(dem)==12
for g in groups:
 for case in ('R08-coupled','R09-symmetric'):
  get=lambda dt,k:ar(g,case,2,k,r,dt)
  irr=get(3,'input_m3');out=get(3,'boundary_m3');blocked=get(3,'blocked_m3')
  a24=get(24,'boundary_m3');a12=get(12,'boundary_m3');a6=get(6,'boundary_m3')
  d1=float(abs(a24-a12).sum());d2=float(abs(a12-a6).sum());d3=float(abs(a6-out).sum())
  rs=[x for x in r if x['group']==g and x['case']==case and float(x['dt_h'])==3 and int(x['year'])==2]
  # source routing periodic response only; monthly load repeated to stress transport, no source assertion.
  state0=float(rs[0]['storage_begin_m3']);state1=float(rs[-1]['storage_end_m3'])
  rd.append(dict(group=g,case=case,year=2,total_input_m3=float(irr.sum()),total_candidate_boundary_m3=float(out.sum()),total_unresolved_blocked_m3=float(blocked.sum()),blocked_fraction=float(blocked.sum()/max(1,irr.sum())),storage_year_drift_m3=state1-state0,storage_year_drift_relative=abs(state1-state0)/max(1,float(irr.sum())),L1_24_12_m3=d1,L1_12_6_m3=d2,L1_6_3_m3=d3,nontrivial_refinement=bool(d1>1e-8 and d2<d1 and d3<d2),actual_eligible_m3=0))
  if case=='R09-symmetric':
   for month,x in enumerate(out,1):packets.append(dict(source_id='R09-B:'+g,month=month,boundary_candidate_m3=float(x),unresolved_blocked_m3=float(blocked[month-1]),actual_eligible_m3=0,qualified_source=False,actual_supply=False,missing_evidence=['qualified climate','validated surface','validated slopes/spill paths and channel geometry','routing calibration','groundwater/storage','rights','environmental reserve','treatment','delivery']))
  if g=='N03-LOCAL-UNION':
   for f in (.3,.75,1.):
    net=dem-out*f;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
    cap.append(dict(case=case,capture_fraction=f,boundary_candidate_m3=float(out.sum()*f),unresolved_m3=float(blocked.sum()),annual_demand_m3=float(dem.sum()),annual_shortage_lower_m3=gap,min_cyclic_capacity_m3=cyc,actual_eligible_m3=0))
dump('ROUTE-CONVERGENCE.json',rd);dump('N03-CAPACITY-SENSITIVITY.json',cap);dump('SOURCE-TO-SUPPLY.json',packets)
# Annual seasonal capacity needed under a candidate boundary flow is feasible only as arithmetic
# if supply>=demand and cyclic source is known. Here the existence of geometric block disqualifies all.
bc=J(D/'BASEFLOW-CONTROLS.json');rc=J(D/'ROUTE-CONTROLS.json');sc=J(D/'STORAGE-CONTROLS.json');st=T(D/'seasonal-storage.tsv');ss=J(D/'SEASONAL-STORAGE-SUMMARY.json')
summary=dict(track='B',status='diagnostic only; terrain-blocked ledger; climate/source not qualified',prior='65f1fec3749ca6f80ac9a771ffe32e1067ccf9dc',months=len(m),annual_rows=len(a),cell_annual_rows=len(c),matched_R08_groups=sum(x['R08_match_max_month_mm']<1e-9 for x in diag),surface_refinement_nontrivial=sum(x['nontrivial_refinement'] for x in diag),surface_improved_vs_R08=sum(x['improved_vs_R08'] for x in diag),surface_periodic10=sum(x['symmetric_year10_periodic'] for x in diag),baseflow_controls_passed=sum(x['pass_'] for x in bc),baseflow_controls=len(bc),fine_cells=sum(x['fine_cells'] for x in terrain),positive_edges=sum(x['internal_positive'] for x in terrain),uphill_edges=sum(x['uphill'] for x in terrain),flat_edges=sum(x['flat'] for x in terrain),nonlocal_edges=sum(x['nonlocal_edges'] for x in terrain),route_months=len(r),instantaneous_checks=len(inst),route_controls_passed=sum(x['passed'] for x in rc),route_controls=len(rc),max_step_route_relative_residual=max(float(x['max_step_relative_residual']) for x in r),max_route_relative_residual=max(abs(float(x['residual_m3']))/max(1,float(x['input_m3'])+float(x['storage_begin_m3'])) for x in r),instantaneous_independent_max_relative=max(float(x['independent_solver_relative_diff']) for x in inst),route_refinement_nontrivial=sum(x['nontrivial_refinement'] for x in rd),max_surface_water_mm=max(abs(float(x['monthly_water_mm'])) for x in m),max_surface_energy_Jm2=max(abs(float(x['monthly_energy_Jm2'])) for x in m),storage_rows=len(st),storage_controls_passed=sum(x['passed'] for x in sc),storage_controls=len(sc),storage_summary_rows=len(ss),max_storage_annual_absolute_residual=max(abs(x['independent_annual_mass_residual_m3']) for x in ss),spill_head_diagnostic_rows=len(T(D/'spill-head-diagnostic.tsv')),source_packets=len(packets),qualified_sources=0,actual_eligible_m3=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',summary)
fig,axes=plt.subplots(2,3,figsize=(13,7),layout='constrained')
for g,ax in zip(groups,axes.flat):
 dt=3;case='R09-symmetric';q=ar(g,case,2,'boundary_m3',r,dt)/1e6;b=ar(g,case,2,'blocked_m3',r,dt)/1e6
 ax.bar(range(1,13),q,label='Candidate boundary');ax.bar(range(1,13),b,bottom=q,label='Unresolved blocked')
 ax.set(title=g,xlabel='Month',ylabel='million m³');ax.grid(alpha=.15)
axes.flat[-1].axis('off');axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(),loc='center')
fig.suptitle('R09-B terrain route accounting; unqualified climate, no actual supply')
fig.savefig(D/'r09-water.png',dpi=140)
