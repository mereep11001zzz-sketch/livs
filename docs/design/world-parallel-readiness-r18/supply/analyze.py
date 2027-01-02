from routing import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=J(D/'ENSEMBLE-ROUTING.json');refs=J(D/'CELLWISE-REFERENCE.json');disc=J(D/'DISCRETE-WITHDRAWAL.json');refinement=J(D/'CELLWISE-REFERENCE-REFINEMENT.json')
def T(n):return list(csv.DictReader((D/n).open(),delimiter='\t'))
summary=[];robust=[]
for name in fixtures():
 for scen in SCENARIOS:
  rr=[x for x in r if x['case']==name and x['scenario']==scen and x['partition']!='neutral'];nn=next(x for x in r if x['case']==name and x['scenario']==scen and x['partition']=='neutral');ref=next(x for x in refs if x['case']==name and x['scenario']==scen)
  low=min(rr,key=lambda x:x['served_m3']);high=max(rr,key=lambda x:x['served_m3']);lo=min(rr,key=lambda x:x['outlet_m3']);hi=max(rr,key=lambda x:x['outlet_m3'])
  extreme_tags=('00000','11111') if len(rr)>1 else (rr[0]['partition'],)
  ee=[x for x in rr if x['partition'] in extreme_tags];min2=min(x['served_m3'] for x in ee);max2=max(x['served_m3'] for x in ee);outlo2=min(x['outlet_m3'] for x in ee);outhi2=max(x['outlet_m3'] for x in ee)
  rrservice=np.array([np.asarray(x['states_m3'])[:,-1] for x in rr]);lowservice=rrservice.min(axis=0);refservice=np.asarray(ref['states_m3'])[:,-1]
  complete=(scen in ('limited_demand','high_stock') or len(rr)==1)
  summary.append(dict(case=name,scenario=scen,partitions_sampled=len(rr),complete_enumeration=complete,finite_demand_m3=nn['demand_m3'],minimum_partition_service_m3=low['served_m3'],minimum_partition_id=low['partition'],maximum_partition_service_m3=high['served_m3'],maximum_partition_id=high['partition'],two_extreme_min_service_m3=min2,two_extreme_max_service_m3=max2,interior_service_exceeds_extremes=(low['served_m3']<min2-1e-8 or high['served_m3']>max2+1e-8),minimum_partition_outlet_m3=lo['outlet_m3'],maximum_partition_outlet_m3=hi['outlet_m3'],two_extreme_min_outlet_m3=outlo2,two_extreme_max_outlet_m3=outhi2,interior_outlet_exceeds_extremes=(lo['outlet_m3']<outlo2-1e-8 or hi['outlet_m3']>outhi2+1e-8),neutral_service_m3=nn['served_m3'],neutral_outlet_m3=nn['outlet_m3'],cellwise_service_m3=ref['served_m3'],cellwise_outlet_m3=ref['outlet_m3'],cellwise_outside_partition_service_range=not(low['served_m3']-1e-8<=ref['served_m3']<=high['served_m3']+1e-8),partition_min_is_not_true_lower_bound=(ref['served_m3']<low['served_m3']-1e-8),actual_qualified=False))
  for fraction in (.25,.5,.65,1.):
   target=SCENARIOS[scen]['demand']*np.maximum(CP-demand_start,0.)*fraction
   # Strict diagnostic service trajectory at every checkpoint, not end-only.
   final_only=bool(lowservice[-1]>=target[-1]-1e-8);p_pass=complete and bool(np.all(lowservice>=target-1e-8));n_pass=bool(np.all(np.asarray(nn['states_m3'])[:,-1]>=target-1e-8));ref_pass=bool(np.all(refservice>=target-1e-8))
   robust.append(dict(case=name,scenario=scen,complete_partition_set=complete,target_fraction=fraction,target_final_m3=float(target[-1]),partition_end_only_pass=complete and final_only,partition_all_checkpoints_pass=p_pass,neutral_all_checkpoints_pass=n_pass,cellwise_all_checkpoints_pass=ref_pass,diagnostic_admission=p_pass and n_pass and ref_pass,actual_approval=False,actual_eligible_m3=0))
write('PARTITION-SERVICE-ENVELOPE.tsv',summary);write('ROBUST-DEMAND-CONTROLS.tsv',robust)
# Explicit counterexample to using only two extreme assignments or finite ensemble as guarantee.
dump('ROBUST-NEGATIVES.json',dict(interior_extreme_failures=[x for x in summary if x['interior_service_exceeds_extremes'] or x['interior_outlet_exceeds_extremes']],cellwise_below_partition_min=[x for x in summary if x['partition_min_is_not_true_lower_bound']],endpoint_only_false_admission=[x for x in robust if x['partition_end_only_pass'] and not x['partition_all_checkpoints_pass']],actual_qualified=False))
prior=J(P/'SOURCE-TO-SUPPLY.json');keys=prior[0]['missing_evidence']
def gate(e,amount):return amount if all(e.get(k,False) for k in keys) else 0.
pack=[]
for a in prior:
 b=dict(a);b['prior_source_id']=a['source_id'];b['source_id']=a['source_id'].replace('R17-B','R18-B');b['actual_eligible_m3']=gate({},a['boundary_candidate_m3']);b['synthetic_demand_does_not_qualify']=True;pack.append(b)
assert len(pack)==60 and all(x['actual_eligible_m3']==0 and not x['qualified_source'] for x in pack)
neg=[dict(missing=k,eligible_m3=gate({f:f!=k for f in keys},1.),passed=gate({f:f!=k for f in keys},1.)==0) for k in keys];assert all(x['passed'] for x in neg)
dump('SOURCE-TO-SUPPLY.json',pack);dump('SOURCE-DENIAL-CONTROLS.json',dict(denied_sources=60,actual_eligible_m3=0,negative=neg))
a=J(D/'PARTITION-AUDIT.json');ctrl=T('ANALYTIC-WITHDRAWAL-CONTROLS.tsv');topo=T('MEASURED-TOPOLOGY-AUDIT.tsv')
s=dict(track='B',status='synthetic exhaustive plateau assignment and neutral storage vs cellwise finite withdrawal; no actual qualification',prior_R17_data_commit='0a73f54dafc779a07ac76a67c834b57a9969e79c',prior_manifest=H(P/'TRACK-MANIFEST.json'),partition_combinations=sum(x['all_candidate_combinations'] for x in a),valid_partitions=sum(x['valid_partitions'] for x in a),neutral_cases=len(a),capacity_topology_cases=len(topo),max_common_stage_volume_error=max(float(x['capacity_error_m3']) for x in topo),ensemble_ode_cases=len(r),cellwise_surrogate_reference_cases=len(refs),cellwise_reference_refinement_cases=len(refinement),max_cellwise_refinement_L1_relative=max(x['checkpoint_L1_relative'] for x in refinement),discrete_withdrawal_cases=len(disc),analytic_withdrawal_controls=len(ctrl),max_discrete_mass_relative=max(x['max_mass_relative'] for x in disc),max_ensemble_mass_relative=max(x['mass_relative'] for x in r+refs),max_discrete_reserve_violation_m=max(x['reserve_violation_m'] for x in disc),discrete_worst_L1_by_dt={str(dt):max(x['max_checkpoint_L1_relative'] for x in disc if x['dt_s']==dt and x['policy']=='balanced') for dt in (1.,.5,.25)},zero_water_cases=sum(x['stock_m3']==0 and x['finite_input_m3']==0 for x in r+refs),zero_water_served_m3=max(x['served_m3'] for x in r+refs if x['stock_m3']==0 and x['finite_input_m3']==0),interior_assignment_extreme_failures=sum(x['interior_service_exceeds_extremes'] or x['interior_outlet_exceeds_extremes'] for x in summary),cellwise_outside_partition_range=sum(x['cellwise_outside_partition_service_range'] for x in summary),cellwise_below_ensemble_minimum=sum(x['partition_min_is_not_true_lower_bound'] for x in summary),robust_demand_controls=len(robust),diagnostic_admissions=sum(x['diagnostic_admission'] for x in robust),end_only_false_admissions=sum(x['partition_end_only_pass'] and not x['partition_all_checkpoints_pass'] for x in robust),source_packets=60,qualified_sources=0,actual_eligible_m3=0,measured_actual_inputs=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
fine=J(D/'DISCRETE-FINE-REFINEMENT.json');ordering=[]
for x in disc:
 if x['policy']!='withdraw_first':continue
 y=next(y for y in disc if y['case']==x['case'] and y['scenario']==x['scenario'] and y['partition']==x['partition'] and y['dt_s']==x['dt_s'] and y['policy']=='balanced')
 ordering.append(dict(case=x['case'],scenario=x['scenario'],partition=x['partition'],dt_s=x['dt_s'],served_balanced_m3=y['served_m3'],served_withdraw_first_m3=x['served_m3'],absolute_service_difference_m3=abs(x['served_m3']-y['served_m3']),actual_qualified=False))
write('WITHDRAWAL-ORDER-SENSITIVITY.tsv',ordering);s.update(fine_refinement_cases=len(fine),fine_refinement_worst_L1_by_dt={str(dt):max(x['max_checkpoint_L1_relative'] for x in fine if x['dt_s']==dt) for dt in (.125,.0625)},ordering_controls=len(ordering),max_ordering_service_difference_m3=max(x['absolute_service_difference_m3'] for x in ordering))
dump('TRACK-SUMMARY.json',s)
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,name,sc in zip(ax,('two_basin_flat_sill','drain_split'),('limited_demand','high_stock')):
 rr=[x for x in r if x['case']==name and x['scenario']==sc and x['partition']!='neutral'];n=next(x for x in r if x['case']==name and x['scenario']==sc and x['partition']=='neutral');ref=next(x for x in refs if x['case']==name and x['scenario']==sc)
 q=np.array([np.asarray(x['states_m3'])[:,-1] for x in rr]);a.fill_between(CP,q.min(axis=0),q.max(axis=0),alpha=.3,label='32 partition envelope')
 a.plot(CP,np.asarray(n['states_m3'])[:,-1],label='neutral plateau nodes');a.plot(CP,np.asarray(ref['states_m3'])[:,-1],label='cellwise surrogate');a.plot(CP,SCENARIOS[sc]['demand']*np.maximum(CP-demand_start,0),ls='--',label='requested demand');a.set_title(name+' / '+sc);a.set_xlabel('seconds');a.set_ylabel('cumulative served (m³)');a.legend(fontsize=8)
fig.suptitle('Finite synthetic demand: topology ensemble is not a guarantee');fig.tight_layout();fig.savefig(D/'r18-demand.png',dpi=145);plt.close(fig)
z=fixtures()['two_basin_flat_sill'];q=[x for x in J(D/'PARTITION-CANDIDATES.json') if x['case']=='two_basin_flat_sill']
tags=['00000','11111','neutral'];fig,ax=plt.subplots(1,3,figsize=(10,3))
for a,tag in zip(ax,tags):
 lab=np.array(next(x for x in q if x['partition']==tag)['labels']);im=a.imshow(lab,origin='lower',cmap='tab10',vmin=0,vmax=5);a.set_title(tag);a.set_xticks([]);a.set_yticks([])
fig.suptitle('Same measured synthetic cells: alternative ownership vs separate ambiguous stock');fig.tight_layout();fig.savefig(D/'r18-partitions.png',dpi=145)
