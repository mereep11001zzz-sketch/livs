from terrain import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=T(D/'route-monthly.tsv');fixed=T(D/'FIXED-VOLUME-SENSITIVITY.tsv');q=T(D/'QUADRATIC-REFERENCE.tsv');aud=J(D/'GEOMETRY-AUDIT.json');ctrl=T(D/'SYNTHETIC-KNOWN-TERRAIN.tsv');closed=J(D/'CLOSED-RESERVOIRS.json');ode=J(D/'RESERVOIR-ODE.json')
rows=[];demand=8475490306.54
for g in ('N06-SOUTH-30','N03-LOCAL-UNION'):
 for conn in ('D4','D8'):
  path=P/f'{g}-D4-mid-curve16-ns4-init0-monthly.tsv' if conn=='D4' else D/f'{g}-D8-legacy-6h.tsv'
  base=[x for x in T(path) if x['year']=='2'];assert len(base)==12
  for mode in ('legacy','center_hold','edge_hold'):
   rr=base if mode=='legacy' else [x for x in r if x['group']==g and x['connectivity']==conn and x['mode']==mode and x['year']=='2'];assert len(rr)==12
   f=lambda key:np.array([float(x[key]) for x in rr])
   boundary=f('boundary_m3').sum();initial=f('storage_begin_m3')[0];end=f('storage_end_m3')[-1];input_total=f('input_m3').sum()
   rows.append(dict(group=g,connectivity=conn,mode=mode,year2_boundary_m3=float(boundary),year2_input_m3=float(input_total),year2_initial_storage_m3=float(initial),year2_end_storage_m3=float(end),year2_drift_m3=float(end-initial),year2_drift_rel_input=float((end-initial)/max(1,input_total)),monthly_boundary_L1_vs_legacy_m3=float(abs(f('boundary_m3')-np.array([float(x['boundary_m3']) for x in base])).sum()),max_routed_depth_m=float(f('max_depth_m').max()),year2_mass_residual_m3=float(end-initial-input_total+boundary),max_step_relative_residual=float(f('max_step_relative_residual').max()),annual_gap_at_100pct_capture_m3=float(max(0,demand-boundary)) if g=='N03-LOCAL-UNION' else None,actual_eligible_m3=0,periodicity_qualified=False))
dump('MATCHED-ROUTING-COMPARISON.json',rows)
# Preserve prior evidence exactly, rerun denial logic.
source=J(P/'SOURCE-TO-SUPPLY.json');keys=source[0]['missing_evidence']
def eligible(e,amount):return amount if all(e.get(k,False) for k in keys) else 0.
pack=[]
for x in source:
 packet=dict(x);packet['prior_source_id']=x['source_id'];packet['source_id']=x['source_id'].replace('R13-B','R14-B')
 packet['actual_eligible_m3']=eligible({k:False for k in keys},packet['boundary_candidate_m3']);packet['prior_diagnostic_only']=True;packet['actual_qualification_changed']=False;pack.append(packet)
assert len(pack)==60 and all(x['actual_eligible_m3']==0 and not x['qualified_source'] for x in pack)
negative=[dict(missing=k,eligible_m3=eligible({s:s!=k for s in keys},1),passed=eligible({s:s!=k for s in keys},1)==0) for k in keys]
assert all(x['passed'] for x in negative)
dump('SOURCE-TO-SUPPLY.json',pack);dump('SOURCE-DENIAL-CONTROLS.json',dict(actual_denied=len(pack),missing_field_negative=negative,actual_eligible_m3=0))
# independent synthetic known plane, and known-bowl quality: do not promote any uncertainty alternate.
regen=J(D/'REPLAY-CHECK.json')
def maxf(rows,key):return max(float(x[key]) for x in rows)
wet=[x for x in fixed if int(x['wet_cells'])>0]
s=dict(track='B',prior='4db3db25dd81520fabeb301fe23d060ddcfd0858',fine_cells=sum(x['cells'] for x in aud if x['mode']=='center_hold'),center_preservation_checks=sum(x['center_checks'] for x in aud),shared_corner_checks=sum(x['shared_corner_checks'] for x in aud),shared_corner_mismatch=sum(x['mismatch'] for x in aud),fixed_volume_rows=len(fixed),fixed_nonzero_rows=len(wet),max_geometry_stage_delta_m=maxf(wet,'max_geometry_stage_delta_m'),max_legacy_numerical_stage_delta_m=maxf(wet,'max_numeric_legacy_delta_m'),max_fixed_inverse_relative_residual=maxf(wet,'inversion_max_scaled_residual'),max_geometry_capacity_difference_relative=maxf(wet,'capacity_difference_L1_relative'),synthetic_geometry_tests=len(ctrl),synthetic_geometry_pass=sum(x['volume_test_pass']=='True' for x in ctrl),quadratic_reference_tests=len(q),quadratic_improved=sum(float(x['reconstructed_capacity_error_m3'])<float(x['legacy_capacity_error_m3'])-1e-12 for x in q),shared_edge_integral_controls=len(J(D/'SHARED-EDGE-ANALYTIC.json')),closed_months=sum(x['monthly_checks'] for x in closed),closed_positive_months=sum(x['positive_volume_checks'] for x in closed),max_closed_relative=max(x['max_relative_residual'] for x in closed),reservoir_ode_cases=len(ode),route_months=len(r),route_cases=len(r)//24,max_route_mass_relative=max(abs(float(x['residual_m3']))/max(1,float(x['input_m3'])+float(x['storage_begin_m3'])) for x in r),max_step_mass_relative=maxf(r,'max_step_relative_residual'),replay_files=len(regen),replay_exact=all(x['exact'] for x in regen),full_replay_completed=False,source_packets=60,qualified_sources=0,actual_eligible_m3=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
ref=J(D/'MATCHED-NUMERICAL-ROUTE.json');lin=J(D/'LINEAR-SUBDIVISION-REGRESSION.json');extra=[x for p in D.glob('*-legacy-6h.tsv') for x in T(p)]+T(D/'N03-LOCAL-UNION-D4-edge_hold-curve16-6h.tsv');s.update(all_native_new_months=len(r)+len(extra),all_native_new_cases=(len(r)+len(extra))//24,all_native_max_mass_relative=max(abs(float(x['residual_m3']))/max(1,float(x['input_m3'])+float(x['storage_begin_m3'])) for x in r+extra),all_native_max_step_relative=max(float(x['max_step_relative_residual']) for x in r+extra),route_refinement_cases=1,matched_route_numerical_monthly_L1_m3=ref['monthly_L1_numerical_change_m3'],matched_route_geometry_monthly_L1_m3=ref['monthly_L1_matched16_geometry_change_m3'],linear_regression_samples=sum(x['samples'] for x in lin),linear_regression_max_volume_error=max(x['max_scaled_volume_error'] for x in lin),legacy_D8_baseline_cases=2)
dump('TRACK-SUMMARY.json',s)
N=[x for x in rows if x['group']=='N03-LOCAL-UNION']
fig,ax=plt.subplots(1,2,figsize=(11,4));labels=[x['connectivity']+'\n'+x['mode'].replace('_',' ') for x in N];a=np.arange(len(N));ax[0].bar(a,[x['year2_boundary_m3']/1e9 for x in N],label='boundary flow');ax[0].bar(a,[x['year2_drift_m3']/1e9 for x in N],bottom=[x['year2_boundary_m3']/1e9 for x in N],label='storage increase');ax[0].set_ylabel('billion m³, year 2');ax[0].set_xticks(a,labels,rotation=30,ha='right');ax[0].legend()
z=[x for x in fixed if x['group']=='N03-LOCAL-UNION' and x['month']=='12'];ax[1].bar(np.arange(len(z)),[float(x['max_depth_m']) for x in z]);ax[1].set_xticks(np.arange(len(z)),[x['connectivity']+'\n'+x['mode'].replace('_',' ') for x in z],rotation=30,ha='right');ax[1].set_ylabel('m, inferred depth at frozen R13 volumes');fig.suptitle('R14: geometry uncertainty only — no qualified water');fig.tight_layout();fig.savefig(D/'r14-geometry.png',dpi=145)
