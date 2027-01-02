from model import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def T(n):return list(csv.DictReader((D/n).open(),delimiter='\t'))
r=J(D/'DISCRETE-DYNAMICS.json');ref=J(D/'CONTINUOUS-REFERENCE.json');hidden=J(D/'HIDDEN-DYNAMICS.json');agg=J(D/'MERGED-BASIN-NEGATIVE.json')
rows=[]
for x in ref:
 name=x['terrain'];case=x['scenario'];rr=[y for y in r if y['terrain']==name and y['scenario']==case];assert len(rr)==8
 total=sum(x['initial_m3'])+x['finite_input_m3']
 for y in rr:
  rows.append(dict(terrain=name,scenario=case,n=y['n'],connectivity=y['connectivity'],dt_s=y['dt_s'],knots=y['knots'],known_face_samples=y['known_face_samples'],checkpoint_L1_relative=y['max_checkpoint_L1_relative'],final_outlet_error_m3=abs(y['state_m3'][-1][-1]-x['state_m3'][-1][-1]),mass_relative=y['mass_max_relative_error'],actual_qualified=False))
write('DYNAMIC-CONVERGENCE.tsv',rows)
hrows=[]
for ini,pulse,opened in [(1000.,500.,True),(5000.,2000.,True),(5000.,2000.,False),(0.,0.,True)]:
 rr=[x for x in hidden if x['initial_m3']==ini and x['finite_pulse_m3']==pulse and x['open_boundary']==opened];assert len(rr)==8
 base=np.array(next(x for x in rr if x['adaptive'])['state_m3'])
 for x in rr:
  a=np.array(x['state_m3']);err=float(abs(a-base).sum(axis=1).max()/max(1.,ini+pulse)) if a.shape==base.shape else None
  hrows.append(dict(initial_m3=ini,finite_input_m3=pulse,open_boundary=opened,mode=x['mode'],n=x['n'],connectivity=x['connectivity'],dt_s=x['dt_s'],adaptive=x['adaptive'],basins=x['basins'],final_outlet_m3=float(a[-1,-1]),reference_outlet_m3=float(base[-1,-1]),outlet_L1_relative=float(abs(a[:,-1]-base[:,-1]).max()/max(1.,ini+pulse)),checkpoint_distribution_L1_relative=err,actual_qualified=False))
write('HIDDEN-DYNAMIC-COMPARISON.tsv',hrows)
# Preserve prior negative and all denied sources. No synthetic measurement can satisfy gate.
prior=J(P/'SOURCE-TO-SUPPLY.json');keys=prior[0]['missing_evidence']
def gate(e,amount):return amount if all(e.get(k,False) for k in keys) else 0.
pack=[]
for x in prior:
 y=dict(x);y['prior_source_id']=x['source_id'];y['source_id']=x['source_id'].replace('R15-B','R16-B');y['actual_eligible_m3']=gate({},x['boundary_candidate_m3']);y['synthetic_subbasins_do_not_qualify']=True;pack.append(y)
assert len(pack)==60 and all(x['actual_eligible_m3']==0 and not x['qualified_source'] for x in pack)
neg=[dict(missing=k,eligible_m3=gate({f:f!=k for f in keys},1.),passed=gate({f:f!=k for f in keys},1.)==0) for k in keys]
assert all(x['passed'] for x in neg)
dump('SOURCE-TO-SUPPLY.json',pack);dump('SOURCE-DENIAL-CONTROLS.json',dict(denied_sources=60,actual_eligible_m3=0,negative=neg))
topo=T('BASIN-TOPOLOGY.tsv');cap=T('BASIN-CAPACITY.tsv');saddle=T('BASIN-SADDLE-FLOW.tsv');ell=T('ELLIPSE-VOLUME-CONTROLS.tsv');ht=T('HIDDEN-TOPOLOGY.tsv');hc=T('HIDDEN-CONNECTIVITY.tsv');ub=T('SYNTHETIC-FLOW-BOUNDS.tsv')
s=dict(track='B',status='known synthetic inner basin separation, continuous storage and saddle-flow reference; no qualified supply',prior_R15_data_commit='d4d24aac3a5a9b84d88590c90f55a1ee946da147',prior_R15_B_manifest=H(P/'TRACK-MANIFEST.json'),synthetic_known_terrains=3,analytic_ellipse_controls=len(ell),analytic_ellipse_max_abs_m3=max(float(x['absolute_error_m3']) for x in ell),basin_topology_cases=len(topo),basin_topology_mismatched_cells=sum(int(x['watershed_mismatch']) for x in topo),basin_capacity_cases=len(cap),saddle_flow_cases=len(saddle),continuous_reference_cases=len(ref),discrete_dynamic_cases=len(r),discrete_max_mass_relative=max(x['mass_max_relative_error'] for x in r),max_coarse_center_only_checkpoint_L1_relative=max(x['max_checkpoint_L1_relative'] for x in r if x['n']==24),max_refined_known_face_checkpoint_L1_relative=max(x['max_checkpoint_L1_relative'] for x in r if x['n']==192),synthetic_slope_bound_cases=len(ub),synthetic_bounds_covered=sum(x['covered']=='True' for x in ub),hidden_topology_cases=len(ht),hidden_connectivity_checks=len(hc),hidden_connectivity_mismatch_cases=sum(int(x['component_count_mismatch'])>0 for x in hc),hidden_dynamic_cases=len(hidden),hidden_dynamic_mass_relative=max(x['max_mass_relative_error'] for x in hidden),merged_basin_negative_cases=len(agg),merged_max_checkpoint_L1_relative=max(x['max_distribution_L1_relative'] for x in agg),source_packets=60,qualified_sources=0,actual_eligible_m3=0,actual_measurements=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',s)
fig,ax=plt.subplots(1,3,figsize=(12,4))
for a,name in zip(ax,CASES):
 z=mesh(name,192);im=a.imshow(z,origin='lower',cmap='terrain');a.axvline(95.5,color='white',ls='--');a.set_title(name);a.set_xticks([]);a.set_yticks([]);fig.colorbar(im,ax=a,fraction=.047,pad=.02,label='m')
fig.suptitle('One synthetic cell / two separate basins and known internal saddle');fig.tight_layout();fig.savefig(D/'r16-basins.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11,4))
# compare maximum checkpoint distribution error for positive-flow scenarios.
for a,name in zip(ax,('symmetric','asymmetric')):
 for case in ('cross_saddle','reverse_cross','outlet_overflow'):
  rr=[x for x in r if x['terrain']==name and x['scenario']==case];a.plot(range(len(rr)),[100*x['max_checkpoint_L1_relative'] for x in rr],marker='o',label=case)
 a.set_yscale('log');a.set_xticks(range(8),['24','48','96','96 D8','96 half dt','96 face','96 face 1k','192 face'],rotation=35,ha='right');a.set_ylabel('Checkpoint L1 error (%)');a.set_title(name);a.legend(fontsize=8)
fig.suptitle('Synthetic convergence: geometry and saddle observations separated from timestep');fig.tight_layout();fig.savefig(D/'r16-convergence.png',dpi=145);plt.close(fig)
# hidden positive water comparison: actual same anchor plane versus separate stores.
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,stock,pulse in zip(ax,(1000.,5000.),(500.,2000.)):
 rr=[x for x in hidden if x['initial_m3']==stock and x['finite_pulse_m3']==pulse and x['open_boundary'] and ((x['mode']=='truth' and x['adaptive']) or x['mode'] in ('plane','grid4','grid16'))]
 for x in rr:a.plot(x['checkpoint_s'],np.array(x['state_m3'])[:,-1],label=x['mode']+(' adaptive' if x['adaptive'] else ''))
 a.set_title(f'finite water {stock+pulse:,.0f} m³');a.set_xlabel('seconds');a.set_ylabel('outlet (m³)');a.legend()
fig.suptitle('Same-anchor negative: hidden separate depressions vs inferred plane');fig.tight_layout();fig.savefig(D/'r16-hidden.png',dpi=145)
