from matched import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def T(n):return list(csv.DictReader((D/n).open(),delimiter='\t'))
rr=J(D/'MATCHED-REFINEMENT.json');low=J(D/'LOW-REFINEMENT.json');u=J(D/'SAME-ANCHOR-FACE-ENSEMBLE.json');a=J(D/'ADAPTIVE-FINITE.json');alias=J(D/'NINE-ANCHOR-DYNAMICS.json');g=J(D/'GATES.json');obs=T('OBSERVATION-DETECTION.tsv')
def passes(x):
 return x['ignored_internal_lip_faces']<=g['critical_internal_faces_ignored_max'] and x['checkpoint_L1_relative']<=g['matched_checkpoint_L1_relative_max'] and x['service_checkpoint_max_error_m3']<=g['matched_service_checkpoint_abs_m3_max'] and x['mass_relative']<g['mass_relative_max']
rows=[]
for x in rr+low:
 rows.append(dict(case=x['case'],scenario=x['scenario'],baseline=x['baseline'],method=x['method'],mode=x['mode'],segments=x['segments'],stock_nodes=x['stock_nodes'],ignored_lip_faces=x['ignored_internal_lip_faces'],checkpoint_L1_relative=x['checkpoint_L1_relative'],service_checkpoint_abs_error_m3=x['service_checkpoint_max_error_m3'],service_abs_final_error_m3=x['service_absolute_error_m3'],diagnostic_pass=passes(x),fallback_full_cellwise=not passes(x),supplemental=x.get('supplemental',False),actual_qualified=False))
write('REFINEMENT-GATE-COMPARISON.tsv',rows)
metrics=[]
for m in ('baseline','source_boundary','protected','protected_equal','protected_equal_size2','protected_low_equal_size2'):
 v=[x for x in rows if x['method']==m and not x['supplemental']]
 metrics.append(dict(method=m,cases=len(v),minimum_nodes=min(x['stock_nodes'] for x in v),maximum_nodes=max(x['stock_nodes'] for x in v),maximum_checkpoint_L1_relative=max(x['checkpoint_L1_relative'] for x in v),maximum_service_checkpoint_error_m3=max(x['service_checkpoint_abs_error_m3'] for x in v),diagnostic_passes=sum(x['diagnostic_pass'] for x in v),fallbacks=sum(x['fallback_full_cellwise'] for x in v),actual_qualified=False))
write('REFINEMENT-SUMMARY.tsv',metrics)
# Complete grouped binary and finite mixed uncertainty; no claim exhaustive physical profiles.
ur=[];rob=[]
for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
 for mode,n in [('truth',0),('linear',2),('linear',8)]:
  r=[x for x in u if x['case']==name and x['mode']==mode and x['segments']==n and x['method']=='fine'];c=[x for x in u if x['case']==name and x['mode']==mode and x['segments']==n and x['method']=='protected_equal_size2']
  for kind in ('grouped_binary','finite_all'):
   rr2=[x for x in r if kind=='finite_all' or x['completion'].startswith('group_')];cc=[x for x in c if kind=='finite_all' or x['completion'].startswith('group_')]
   values=np.array([np.array(x['states_m3'])[:,-1] for x in rr2]);coarse=np.array([np.array(x['states_m3'])[:,-1] for x in cc]);lo=values.min(axis=0);hi=values.max(axis=0)
   ur.append(dict(case=name,scenario=sc,mode=mode,segments=n,ensemble=kind,completions=len(rr2),fine_min_final_m3=float(lo[-1]),fine_max_final_m3=float(hi[-1]),protected_min_final_m3=float(coarse[:,-1].min()),protected_max_final_m3=float(coarse[:,-1].max()),max_coarse_service_error_m3=max(x['service_error_m3'] for x in cc),max_coarse_checkpoint_L1_relative=max(x['checkpoint_L1_relative'] for x in cc),actual_qualified=False))
   for frac in (.1,.25,.35,.5,.6,.65,1.):
    demand=ref.SCENARIOS[sc]['demand']*np.maximum(ref.CP-ref.demand_start,0)*frac;truth=[x for x in u if x['case']==name and x['mode']=='truth' and x['method']=='fine' and (kind=='finite_all' or x['completion'].startswith('group_'))];true_lo=np.array([np.array(x['states_m3'])[:,-1] for x in truth]).min(axis=0)
    face_pass=bool(np.all(lo>=demand-1e-7));truth_pass=bool(np.all(true_lo>=demand-1e-7))
    coarse_pass=bool(np.all(coarse.min(axis=0)>=demand-1e-7))
    rob.append(dict(case=name,scenario=sc,mode=mode,segments=n,ensemble=kind,target_fraction=frac,target_m3=float(demand[-1]),fine_sampled_face_pass=face_pass,protected_sampled_face_pass=coarse_pass,known_family_truth_pass=truth_pass,diagnostic_pass=face_pass and coarse_pass and truth_pass,actual_approval=False,actual_eligible_m3=0))
write('SAME-ANCHOR-SERVICE-ENVELOPE.tsv',ur);write('ROBUST-DEMAND-CONTROLS.tsv',rob)
# Nine-observation higher-frequency alias remains physical negative.
ar=[]
for name in ('two_basin_flat_sill','drain_split'):
 t=next(x for x in alias if x['case']==name and x['mode']=='truth' and x['method']=='fine')
 for x in alias:
  if x['case']!=name or x['method']!='fine':continue
  ar.append(dict(case=name,mode=x['mode'],segments=x['segments'],served_m3=x['served_m3'],known_service_m3=t['served_m3'],face_alias_service_difference_m3=abs(x['served_m3']-t['served_m3']),actual_qualified=False))
write('NINE-ANCHOR-SERVICE.tsv',ar)
# Deny all actual source packets, independently exercise every missing evidence gate.
prior=J(P/'SOURCE-TO-SUPPLY.json');keys=prior[0]['missing_evidence']
def gate(e,amount):return amount if all(e.get(k,False) for k in keys) else 0.
pack=[]
for x in prior:
 y=dict(x);y['prior_source_id']=x['source_id'];y['source_id']=x['source_id'].replace('R19-B','R20-B');y['actual_eligible_m3']=gate({},x['boundary_candidate_m3']);y['synthetic_fine_matching_does_not_qualify']=True;pack.append(y)
assert len(pack)==60 and all(x['actual_eligible_m3']==0 and not x['qualified_source'] for x in pack)
neg=[dict(missing=k,eligible_m3=gate({f:f!=k for f in keys},1.),passed=gate({f:f!=k for f in keys},1.)==0) for k in keys];assert all(x['passed'] for x in neg)
dump('SOURCE-TO-SUPPLY.json',pack);dump('SOURCE-DENIAL-CONTROLS.json',dict(denied_sources=60,actual_eligible_m3=0,negative=neg))
s=dict(track='B',status='matched synthetic fine-cell service, protected-refinement and same-anchor uncertainty; all actual unqualified',prior_R19_data_commit='4fbeb0fc78f3c2b60ee9e6092f1c4a9a539d60ab',prior_manifest=H(P/'TRACK-MANIFEST.json'),partition_candidates=len(J(D/'PARTITION-CANDIDATES.json')),low_partition_candidates=len(J(D/'LOW-PARTITIONS.json')),observation_detection_cases=len(obs),three_observation_lips_missed=sum(x['synthetic_segments']=='2' and x['known_synthetic_lip']=='True' and x['observed_variation_detects_lip']=='False' for x in obs),matched_refinement_cases=len(rr),low_refinement_cases=len(low),fine_reference_cases=len(J(D/'FINE-MATCHED-REFERENCE.json')),matched_gate_passes=sum(x['diagnostic_pass'] for x in rows),matched_fallbacks=sum(x['fallback_full_cellwise'] for x in rows),supplemental_matched_cases=sum(x['supplemental'] for x in rows),supplemental_fallbacks=sum(x['supplemental'] and x['fallback_full_cellwise'] for x in rows),max_matched_mass_relative=max(x['mass_relative'] for x in rr+low),same_anchor_group_binary_completions=sum(x['grouped'] for x in J(D/'FACE-COMPLETION-LEDGER.json')),same_anchor_mixed_completions=sum(not x['grouped'] for x in J(D/'FACE-COMPLETION-LEDGER.json')),same_anchor_dynamic_cases=len(u),same_anchor_mass_relative=max(x['mass_relative'] for x in u),robust_demand_controls=len(rob),diagnostic_passes=sum(x['diagnostic_pass'] for x in rob),face_pass_truth_failures=sum(x['fine_sampled_face_pass'] and not x['known_family_truth_pass'] for x in rob),nine_anchor_negative_cases=len(T('NINE-ANCHOR-ALIAS.tsv')),nine_anchor_dynamic_cases=len(alias),adaptive_finite_cases=len(a),adaptive_mass_relative=max(x['mass_relative'] for x in a),adaptive_max_reserve_violation_m=max(x['reserve_violation_m'] for x in a),adaptive_zero_water_cases=sum(x['scenario']=='dry_denial' for x in a),adaptive_zero_water_served_m3=max(x['served_m3'] for x in a if x['scenario']=='dry_denial'),adaptive_worst_L1_by_tol={str(t):max(x['max_checkpoint_L1_relative'] for x in a if x['local_tolerance']==t and x['scenario']!='dry_denial') for t in (1e-4,3e-5,1e-5)},source_packets=60,qualified_sources=0,actual_eligible_m3=0,measured_actual_inputs=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',s)
fig,ax=plt.subplots(1,2,figsize=(12,4))
for a1,name,sc in zip(ax,('two_basin_flat_sill','drain_split'),('limited_demand','high_stock')):
 r=[x for x in rows if x['case']==name and x['scenario']==sc and not x['supplemental']]
 for mode in ('baseline','source_boundary','protected','protected_equal','protected_equal_size2','protected_low_equal_size2'):
  q=[x for x in r if x['method']==mode and x['mode']=='truth'];a1.scatter([x['stock_nodes'] for x in q],[100*x['checkpoint_L1_relative'] for x in q],label=mode)
 a1.axhline(.5,ls='--',c='gray',label='diagnostic threshold');a1.set_yscale('log');a1.set_xlabel('stock nodes (35 full cells)');a1.set_ylabel('matched checkpoint L1 error (%)');a1.set_title(name);a1.legend(fontsize=7)
fig.tight_layout();fig.savefig(D/'r20-refinement.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a1,name,sc in zip(ax,('two_basin_flat_sill','drain_split'),('limited_demand','high_stock')):
 for mode,n in [('truth',0),('linear',2),('linear',8)]:
  r=[x for x in u if x['case']==name and x['mode']==mode and x['segments']==n and x['method']=='fine'];v=np.array([np.array(x['states_m3'])[:,-1] for x in r]);a1.fill_between(ref.CP,v.min(axis=0),v.max(axis=0),alpha=.23,label=mode+str(n)+' sampled family')
 a1.plot(ref.CP,ref.SCENARIOS[sc]['demand']*np.maximum(ref.CP-ref.demand_start,0),ls='--',label='requested');a1.set_title(name);a1.set_xlabel('seconds');a1.set_ylabel('cumulative served (m³)');a1.legend(fontsize=8)
fig.suptitle('Same observation anchors: finite family service range, not certified bound');fig.tight_layout();fig.savefig(D/'r20-uncertainty.png',dpi=145)
