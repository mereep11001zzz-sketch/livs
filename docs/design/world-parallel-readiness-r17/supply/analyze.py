from topology import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def T(n):return list(csv.DictReader((D/n).open(),delimiter='\t'))
r=J(D/'FINITE-DYNAMICS.json');m=J(D/'MIDPOINT-DYNAMICS.json');f=J(D/'MIDPOINT-REFINEMENT.json');pairs=J(D/'INDEPENDENT-PAIR-ODE.json');mp=J(D/'MIDPOINT-PAIR-ODE.json')
rows=[];tie=[]
for x in m+f:
 ref=next(y for y in r if y['case']==x['case'] and y['scenario']==x['scenario'] and y['tie_policy']==x['tie_policy'] and y['reference'])
 rows.append(dict(case=x['case'],scenario=x['scenario'],tie_policy=x['tie_policy'],dt_s=x['dt_s'],backward_implicit_checkpoint_L1_relative=x.get('prior_backward_implicit_L1_relative'),bounded_midpoint_checkpoint_L1_relative=x['max_checkpoint_L1_relative'],reference_final_outlet_m3=ref['states_m3'][-1][-1],candidate_final_outlet_m3=x['states_m3'][-1][-1],mass_relative=x['mass_relative'],actual_qualified=False))
write('NUMERICAL-COMPARISON.tsv',rows)
for a in [x for x in r if x['reference'] and x['tie_policy']=='min']:
 b=next(x for x in r if x['reference'] and x['tie_policy']=='max' and x['case']==a['case'] and x['scenario']==a['scenario'])
 A=np.array(a['states_m3']);B=np.array(b['states_m3']);total=sum(a['initial_m3'])+a['finite_input_m3']
 tie.append(dict(case=a['case'],scenario=a['scenario'],max_checkpoint_L1_relative=float(abs(A-B).sum(axis=1).max()/max(1.,total)),outlet_min_partition_m3=float(A[-1,-1]),outlet_max_partition_m3=float(B[-1,-1]),max_outlet_difference_m3=float(abs(A[:,-1]-B[:,-1]).max()),not_confidence_bounds=True,actual_qualified=False))
dump('PLATEAU-PARTITION-SENSITIVITY.json',tie)
# Separate true dynamic wet connectivity transitions from inclusive topological merge.
trans=[]
for x in r:
 if not x['reference']:continue
 comp=x['wet_connected_basin_ids']
 for i in range(1,len(comp)):
  if comp[i]!=comp[i-1]:
   trans.append(dict(case=x['case'],scenario=x['scenario'],tie_policy=x['tie_policy'],before_s=x['checkpoint_s'][i-1],after_s=x['checkpoint_s'][i],before=comp[i-1],after=comp[i],interface_before=x['interface_modes'][i-1],interface_after=x['interface_modes'][i],actual_qualified=False))
dump('WET-CONNECTIVITY-TRANSITIONS.json',trans)
# R16 all denied; preserve prior missing evidence and rerun negative gate.
prior=J(P/'SOURCE-TO-SUPPLY.json');keys=prior[0]['missing_evidence']
def gate(e,amount):return amount if all(e.get(k,False) for k in keys) else 0.
pack=[]
for a in prior:
 b=dict(a);b['prior_source_id']=a['source_id'];b['source_id']=a['source_id'].replace('R16-B','R17-B');b['actual_eligible_m3']=gate({},a['boundary_candidate_m3']);b['synthetic_plateau_does_not_qualify']=True;pack.append(b)
assert len(pack)==60 and all(x['actual_eligible_m3']==0 and not x['qualified_source'] for x in pack)
neg=[dict(missing=k,eligible_m3=gate({f:f!=k for f in keys},1.),passed=gate({f:f!=k for f in keys},1.)==0) for k in keys]
assert all(x['passed'] for x in neg)
dump('SOURCE-TO-SUPPLY.json',pack);dump('SOURCE-DENIAL-CONTROLS.json',dict(denied_sources=60,actual_eligible_m3=0,negative=neg))
a=T('PLATEAU-AUDIT.tsv');ind=T('INDEPENDENT-PLATEAU-CHECKS.tsv');h=T('HIDDEN-REGRESSION.tsv');ev=T('MERGE-EVENTS.tsv');flow_=T('WET-DRY-FLOW-CONTINUITY.tsv')
s=dict(track='B',status='synthetic plateau resolution, atomic merge tree, bounded positive-width wet/dry routing; no actual qualification',prior_R16_data_commit='384c74c2b74c0ae8195974641a4cc5bb41d5a2d8',prior_manifest=H(P/'TRACK-MANIFEST.json'),plateau_fixture_cases=len(a),independent_plateau_cases=len(ind),independent_plateau_cells=sum(int(x['cells']) for x in ind),independent_label_mismatches=sum(int(x['label_mismatch']) for x in ind),independent_ambiguity_mismatches=sum(int(x['ambiguous_mask_mismatch']) for x in ind),independent_merge_levels=sum(int(x['merge_levels']) for x in ind),independent_merge_disagreements=sum(int(x['merge_disagreement']) for x in ind),fixture_atomic_events=len(ev),hidden_regression_cases=len(h),hidden_regression_mismatch=sum(int(x['mismatch']) for x in h),wet_dry_continuity_cases=len(flow_),synthetic_elevation_interval_cases=len(T('SYNTHETIC-ELEVATION-INTERVALS.tsv')),pair_ode_cases=len(pairs),midpoint_pair_ode_cases=len(mp),adaptive_reference_cases=sum(x['reference'] for x in r),backward_implicit_cases=sum(not x['reference'] for x in r),midpoint_cases=len(m),midpoint_refinement_cases=len(f),max_backward_mass_relative=max(x['max_mass_relative'] for x in r),max_midpoint_mass_relative=max(x['mass_relative'] for x in m+f),backward_worst_L1_by_dt={str(dt):max(x['max_checkpoint_L1_relative'] for x in r if x['dt_s']==dt) for dt in (1.,.5,.25)},midpoint_worst_L1_by_dt={str(dt):max(x['max_checkpoint_L1_relative'] for x in m if x['dt_s']==dt) for dt in (1.,.5,.25)},midpoint_refined_worst_L1_by_dt={str(dt):max(x['max_checkpoint_L1_relative'] for x in f if x['dt_s']==dt) for dt in (.125,.0625)},midpoint_improved_cases=sum(x['max_checkpoint_L1_relative']<x['prior_backward_implicit_L1_relative'] for x in m),plateau_partition_cases=len(tie),max_partition_sensitivity=max(x['max_checkpoint_L1_relative'] for x in tie),wet_connectivity_transition_records=len(trans),source_packets=60,qualified_sources=0,actual_eligible_m3=0,actual_measurements=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',s)
fig,ax=plt.subplots(1,3,figsize=(11,3.6))
z=fixtures()['two_basin_flat_sill'];l,root,amb,_=plateau_route(z,4,'min');r2,_,_,_=plateau_route(z,4,'max')
for a,grid,title in zip(ax,(z,l,r2),('known synthetic height','min tie partition','max tie partition')):
 im=a.imshow(grid,origin='lower',cmap='terrain' if title.startswith('known') else 'tab10',vmin=None if title.startswith('known') else 0,vmax=None if title.startswith('known') else 2);a.set_title(title);a.set_xticks([]);a.set_yticks([]);fig.colorbar(im,ax=a,fraction=.046,pad=.02)
 if not title.startswith('known'):
  y,x=np.where(amb);a.scatter(x,y,facecolors='none',edgecolors='white',s=80,lw=1)
fig.suptitle('Flat-sill ambiguity: equal shortest outlet options (white rings)');fig.tight_layout();fig.savefig(D/'r17-plateau.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,name,sc in zip(ax,('three_basin_saddles','drain_split'),('open_proven_overflow','merge_then_split')):
 rr=[x for x in r if x['case']==name and x['scenario']==sc and x['tie_policy']=='min' and not x['reference']];mm=[x for x in m+f if x['case']==name and x['scenario']==sc and x['tie_policy']=='min']
 a.loglog([x['dt_s'] for x in rr],[x['max_checkpoint_L1_relative']*100 for x in rr],marker='o',label='backward implicit')
 a.loglog([x['dt_s'] for x in mm],[x['max_checkpoint_L1_relative']*100 for x in mm],marker='o',label='bounded midpoint')
 a.set_xlabel('timestep (s)');a.set_ylabel('checkpoint L1 error (%)');a.set_title(sc);a.legend(fontsize=8)
fig.suptitle('Finite-volume convergence, same geometry and adaptive ODE reference');fig.tight_layout();fig.savefig(D/'r17-convergence.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(figsize=(7,4))
x=next(x for x in r if x['case']=='drain_split' and x['scenario']=='merge_then_split' and x['tie_policy']=='min' and x['reference']);v=np.array(x['states_m3']);ax.plot(x['checkpoint_s'],v[:,0],label='left basin');ax.plot(x['checkpoint_s'],v[:,1],label='right basin');ax.plot(x['checkpoint_s'],v[:,2],label='outlet');ax.axvspan(0,5,color='gray',alpha=.2,label='transition observed by 5 s');ax.set_xlabel('seconds');ax.set_ylabel('water volume (m³)');ax.legend();ax.set_title('Drain split: connected → one-sided spill');fig.tight_layout();fig.savefig(D/'r17-split.png',dpi=145)
