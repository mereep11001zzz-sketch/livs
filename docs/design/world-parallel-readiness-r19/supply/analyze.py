from routing import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def T(n):return list(csv.DictReader((D/n).open(),delimiter='\t'))
r=J(D/'ENSEMBLE-FACE-DYNAMICS.json');c=J(D/'CELLWISE-FACE-DYNAMICS.json');f=J(D/'FINITE-FACE-WITHDRAWAL.json');fine=J(D/'FINITE-FINE-REFINEMENT.json')
# Matched prior plain profile (same geometry/stock/demand). Compare exact prior states, no overwriting.
prior=J(P/'ENSEMBLE-ROUTING.json')+J(P/'CELLWISE-REFERENCE.json');reg=[]
for x in [x for x in r+c if x['mode']=='plain']:
 tag=x['partition'] if x['partition']!='cellwise' else 'cellwise_reference'
 old=next(y for y in prior if y['case']==x['case'] and y['scenario']==x['scenario'] and y['partition']==tag);A=np.asarray(x['states_m3']);B=np.asarray(old['states_m3']);scale=x['stock_m3']+x['finite_input_m3']
 reg.append(dict(case=x['case'],scenario=x['scenario'],partition=x['partition'],max_checkpoint_L1_relative=float(abs(A-B).sum(axis=1).max()/max(1.,scale)),served_difference_m3=abs(x['served_m3']-old['served_m3']),actual_qualified=False))
write('R18-PLAIN-REGRESSION.tsv',reg)
# Independent reference quadrature and time refinement.
conv=[]
for x in c:
 if x['mode']!='truth' or x['truth_face_quadrature']!=64:continue
 y=next(a for a in c if a['case']==x['case'] and a['scenario']==x['scenario'] and a['mode']=='truth' and a['truth_face_quadrature']==128)
 scale=x['stock_m3']+x['finite_input_m3'];conv.append(dict(case=x['case'],scenario=x['scenario'],coarse_q_points=64,fine_q_points=128,max_checkpoint_L1_relative=float(abs(np.array(x['states_m3'])-np.array(y['states_m3'])).sum(axis=1).max()/max(1.,scale)),served_difference_m3=abs(x['served_m3']-y['served_m3']),actual_qualified=False))
write('CELLWISE-REFERENCE-REFINEMENT.tsv',conv)
# Full 32 topology assignment ensemble for each mode; external physical profile has same ID across partitions.
rows=[];robust=[];bound=[]
for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
 ref=next(x for x in c if x['case']==name and x['scenario']==sc and x['mode']=='truth' and x['truth_face_quadrature']==128)
 for mode,n in [('plain',0),('linear',2),('linear',4),('linear',8),('truth',0)]:
  rr=[x for x in r if x['case']==name and x['scenario']==sc and x['mode']==mode and x['segments']==n and x['partition']!='neutral'];assert len(rr)==32
  neutral=next(x for x in r if x['case']==name and x['scenario']==sc and x['mode']==mode and x['segments']==n and x['partition']=='neutral')
  cell=next(x for x in c if x['case']==name and x['scenario']==sc and x['mode']==mode and x['segments']==n and (mode!='truth' or x['truth_face_quadrature']==128))
  low=min(rr,key=lambda x:x['served_m3']);high=max(rr,key=lambda x:x['served_m3'])
  a=np.array([np.asarray(x['states_m3'])[:,-1] for x in rr]);lb=a.min(axis=0);ub=a.max(axis=0);rv=np.asarray(ref['states_m3'])[:,-1];nv=np.asarray(neutral['states_m3'])[:,-1];cv=np.asarray(cell['states_m3'])[:,-1]
  rows.append(dict(case=name,scenario=sc,mode=mode,segments=n,partition_min_service_m3=low['served_m3'],partition_min_id=low['partition'],partition_max_service_m3=high['served_m3'],partition_max_id=high['partition'],neutral_service_m3=neutral['served_m3'],matched_cellwise_service_m3=cell['served_m3'],truth_cellwise_service_m3=ref['served_m3'],known_truth_outside_partition_envelope=not(low['served_m3']-1e-8<=ref['served_m3']<=high['served_m3']+1e-8),matched_cellwise_outside_partition_envelope=not(low['served_m3']-1e-8<=cell['served_m3']<=high['served_m3']+1e-8),maximum_ignored_lip_faces=max(x['ignored_internal_lip_faces'] for x in rr),actual_qualified=False))
  for fraction in (.1,.25,.5,.65,1.):
   target=SCENARIOS[sc]['demand']*np.maximum(CP-demand_start,0.)*fraction
   passp=bool(np.all(lb>=target-1e-7));passn=bool(np.all(nv>=target-1e-7));passc=bool(np.all(cv>=target-1e-7));passref=bool(np.all(rv>=target-1e-7))
   robust.append(dict(case=name,scenario=sc,mode=mode,segments=n,target_fraction=fraction,target_m3=float(target[-1]),partition_all_pass=passp,neutral_all_pass=passn,matched_cellwise_pass=passc,known_truth_cellwise_pass=passref,diagnostic_pass=passp and passn and passc and passref,actual_approval=False,actual_eligible_m3=0))
 # Endpoint-wise crest envelopes are not certified time-dynamic service bounds; compare actual behavior.
 for tag in ('00000','11111','neutral','cellwise'):
  src=c if tag=='cellwise' else r
  exact=next(x for x in src if x['case']==name and x['scenario']==sc and x['partition']==tag and x['mode']=='truth' and (tag!='cellwise' or x['truth_face_quadrature']==128))
  for n in (2,8):
   lo=next(x for x in src if x['case']==name and x['scenario']==sc and x['partition']==tag and x['mode']=='lower' and x['segments']==n)
   hi=next(x for x in src if x['case']==name and x['scenario']==sc and x['partition']==tag and x['mode']=='upper' and x['segments']==n)
   v=np.array([lo['served_m3'],hi['served_m3']]);q=exact['served_m3']
   bound.append(dict(case=name,scenario=sc,partition=tag,segments=n,lower_crest_completion_service_m3=lo['served_m3'],upper_crest_completion_service_m3=hi['served_m3'],truth_service_m3=q,truth_outside_completion_range=bool(q<v.min()-1e-8 or q>v.max()+1e-8),is_proven_dynamic_bound=False,actual_qualified=False))
write('TOPOLOGY-FACE-SERVICE-ENVELOPE.tsv',rows);write('ROBUST-DEMAND-CONTROLS.tsv',robust);write('DYNAMIC-CREST-SENSITIVITY.tsv',bound)
# Explicit actual-source denial; no synthetic profile can qualify.
prior=J(P/'SOURCE-TO-SUPPLY.json');keys=prior[0]['missing_evidence']
def gate(e,amount):return amount if all(e.get(k,False) for k in keys) else 0.
pack=[]
for a in prior:
 b=dict(a);b['prior_source_id']=a['source_id'];b['source_id']=a['source_id'].replace('R18-B','R19-B');b['actual_eligible_m3']=gate({},a['boundary_candidate_m3']);b['synthetic_face_measurement_does_not_qualify']=True;pack.append(b)
assert len(pack)==60 and all(x['actual_eligible_m3']==0 and not x['qualified_source'] for x in pack)
neg=[dict(missing=k,eligible_m3=gate({f:f!=k for f in keys},1.),passed=gate({f:f!=k for f in keys},1.)==0) for k in keys];assert all(x['passed'] for x in neg)
dump('SOURCE-TO-SUPPLY.json',pack);dump('SOURCE-DENIAL-CONTROLS.json',dict(denied_sources=60,actual_eligible_m3=0,negative=neg))
stat=T('FACE-FLOW-BOUNDS.tsv');noisy=T('SYNTHETIC-NOISY-FACE-BOUNDS.tsv');obs=T('SYNTHETIC-FACE-OBSERVATIONS.tsv');faces=T('PHYSICAL-FACE-REGISTRY.tsv');aliases=T('SAME-ANCHOR-FACE-NEGATIVE.tsv')
s=dict(track='B',status='synthetic face profiles/observations and topology uncertainty; finite withdrawal diagnostics only',prior_R18_data_commit='451c175c83977d5a480b108091a6887f43626611',prior_manifest=H(P/'TRACK-MANIFEST.json'),physical_faces=len(faces),synthetic_lip_faces=sum(float(x['amplitude_m'])>0 for x in faces),synthetic_face_observations=len(obs),fixed_head_controls=len(stat),fixed_head_covered=sum(x['reference_covered']=='True' for x in stat),noisy_face_bound_cases=len(noisy),noisy_face_covered=sum(x['true_profile_covered']=='True' for x in noisy),same_anchor_face_negatives=len(aliases),measurement_false_exact_negatives=len(T('FALSE-EXACT-FACE-NEGATIVE.tsv')),ensemble_ode_cases=len(r),cellwise_ode_cases=len(c),ode_retries=sum('prior_numerical_gate_fail' in x for x in r+c),max_ode_mass_relative=max(x['mass_relative'] for x in r+c),prior_plain_regression_cases=len(reg),prior_plain_regression_max_checkpoint_L1=max(x['max_checkpoint_L1_relative'] for x in reg),cellwise_refinement_cases=len(conv),cellwise_refinement_max_L1=max(x['max_checkpoint_L1_relative'] for x in conv),finite_discrete_cases=len(f),finite_fine_cases=len(fine),finite_max_mass_relative=max(x['mass_relative'] for x in f+fine),finite_max_reserve_violation_m=max(x['reserve_violation_m'] for x in f+fine),finite_worst_L1_by_dt={str(dt):max(x['max_checkpoint_L1_relative'] for x in f if x['dt_s']==dt and x['scenario']!='dry_denial') for dt in (.125,.0625,.03125)},finite_fine_worst_by_dt={str(dt):max(x['max_checkpoint_L1_relative'] for x in fine if x['dt_s']==dt) for dt in (.015625,.0078125)},zero_water_cases=sum(x['scenario']=='dry_denial' for x in c+f),maximum_zero_water_served_m3=max(x['served_m3'] for x in c+f if x['scenario']=='dry_denial'),complete_ensemble_comparison_cases=len(rows),known_truth_outside_partition_envelope=sum(x['known_truth_outside_partition_envelope'] for x in rows),matched_cellwise_outside_partition_envelope=sum(x['matched_cellwise_outside_partition_envelope'] for x in rows),crest_completion_sensitivity_cases=len(bound),truth_outside_dynamic_completion_range=sum(x['truth_outside_completion_range'] for x in bound),robust_demand_controls=len(robust),diagnostic_passes=sum(x['diagnostic_pass'] for x in robust),source_packets=60,qualified_sources=0,actual_eligible_m3=0,measured_actual_inputs=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',s)
fig,ax=plt.subplots(1,2,figsize=(11,4))
face=next(x for x in physical_faces('two_basin_flat_sill',fixtures()['two_basin_flat_sill']) if x['amplitude_m']>0)
t=np.linspace(0,1,501);ax[0].plot(t,profile(face,t),label='known hidden lip');ax[0].plot(t,profile(face,t,'plain'),label='same 3 anchors plain');u,v=samples(face,2);ax[0].scatter(u,v,label='3 synthetic observations',zorder=5);ax[0].set_xlabel('face position');ax[0].set_ylabel('crest (m)');ax[0].legend(fontsize=8)
for n in (2,4,8,16):
 u,lo,hi=interval(face,n,8);ax[1].plot(u,hi-lo,label=f'{n+1} observations')
ax[1].set_xlabel('face position');ax[1].set_ylabel('synthetic crest bound width (m)');ax[1].legend(fontsize=8)
fig.suptitle('Same observed heights do not identify an internal face profile');fig.tight_layout();fig.savefig(D/'r19-face.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,(name,sc) in zip(ax,[('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]):
 for mode,n in [('plain',0),('linear',4),('linear',8),('truth',0)]:
  x=next(x for x in c if x['case']==name and x['scenario']==sc and x['mode']==mode and x['segments']==n and (mode!='truth' or x['truth_face_quadrature']==128));a.plot(CP,np.array(x['states_m3'])[:,-1],label=mode+str(n))
 a.plot(CP,SCENARIOS[sc]['demand']*np.maximum(CP-demand_start,0),ls='--',label='requested');a.set_title(name);a.set_xlabel('seconds');a.set_ylabel('served (m³)');a.legend(fontsize=8)
fig.suptitle('Cellwise finite withdrawal: face observations alter service');fig.tight_layout();fig.savefig(D/'r19-demand.png',dpi=145)
