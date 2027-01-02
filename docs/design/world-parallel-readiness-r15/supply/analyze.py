from model import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def T(n):return list(csv.DictReader((D/n).open(),delimiter='\t'))
r=J(D/'DYNAMIC-RESULTS.json');g=J(D/'SYNTHETIC-OBSERVATION-DYNAMIC.json');o=J(D/'FINITE-OVERFLOW.json');b=J(D/'FINITE-BELOW-SILL.json')
records=r+g+o+b
rows=[];convergence=[]
def get(rr,name,mode,dt,n=None,k=None,e=None):
 return next(x for x in rr if x['terrain']==name and x['mode']==mode and x['dt_s']==dt and (n is None or x['mesh']==n) and (k is None or x['curve_knots']==k) and (e is None or x['edge_samples']==e) and not x['closed'] and not x['empty'])
def error(a,b):
 # temporal outlet & storage distribution differences at fixed six 300s checkpoints
 mass=a['initial_m3']+a['input_m3'];u=np.array([x['volumes_m3'] for x in a['log']]);v=np.array([x['volumes_m3'] for x in b['log']])
 delta=np.array([x['outflow_m3'] for x in a['log']])-np.array([x['outflow_m3'] for x in b['log']])
 return dict(outlet_final_error_m3=abs(a['outflow_m3']-b['outflow_m3']),outlet_checkpoint_max_normalized=float(abs(delta).max()/max(1,mass)),cell_storage_checkpoint_L1_max_normalized=float(abs(u-v).sum(axis=1).max()/max(1,mass)))
for name in ['straight_valley','sinuous_river','reservoir_sill','hidden_river']:
 q=get(r,name,'truth',.5,256,1024,128)
 for mode in ('corner_fan','edge_fan','coons','grid4','grid8','grid16'):
  x=get(r+g,name,mode,1)
  rows.append(dict(terrain=name,mode=mode,known_truth_outflow_m3=q['outflow_m3'],candidate_outflow_m3=x['outflow_m3'],actual_qualified=False,**error(x,q)))
 pairs=[('face_quadrature',get(r,name,'truth',2,128,512,64),get(r,name,'truth',2,128,512,128)),('dt_2_to_1',get(r,name,'truth',2,128,512,128),get(r,name,'truth',1,128,512,128)),('dt_1_to_half',get(r,name,'truth',1,128,512,128),get(r,name,'truth',.5,128,512,128)),('geometry_quadrature_128_to_256',get(r,name,'truth',.5,128,512,128),get(r,name,'truth',.5,256,512,128)),('stage_knots_512_to_1024',get(r,name,'truth',.5,256,512,128),q)]
 for test,a,z in pairs:convergence.append(dict(terrain=name,variation=test,**error(a,z),actual_qualified=False))
 for mode in ('corner_fan','edge_fan','coons'):
  x=get(r,name,mode,2);y=get(r,name,mode,1);convergence.append(dict(terrain=name,variation=f'{mode}_dt2_to1',**error(x,y),actual_qualified=False))
write('DYNAMIC-COMPARISON.tsv',rows);write('NUMERICAL-CONVERGENCE.tsv',convergence)
# R14 deny all actual sources with live gate checks, preserve previous diagnostics separately.
prior=J(P/'SOURCE-TO-SUPPLY.json');fields=prior[0]['missing_evidence']
def gate(e,amount):return amount if all(e.get(f,False) for f in fields) else 0
pack=[]
for q in prior:
 x=dict(q);x['prior_source_id']=q['source_id'];x['source_id']=q['source_id'].replace('R14-B','R15-B');x['actual_eligible_m3']=gate({},x['boundary_candidate_m3']);x['synthetic_terrain_does_not_qualify']=True;pack.append(x)
assert len(pack)==60 and all(x['actual_eligible_m3']==0 and not x['qualified_source'] for x in pack)
neg=[dict(missing=f,eligible_m3=gate({k:k!=f for k in fields},1.),passed=gate({k:k!=f for k in fields},1.)==0) for f in fields];assert all(x['passed'] for x in neg)
dump('SOURCE-TO-SUPPLY.json',pack);dump('SOURCE-DENIAL-CONTROLS.json',dict(denied_sources=60,actual_eligible_m3=0,negative=neg))
geo=T('GEOMETRY-SUMMARY.tsv');anchor=T('ANCHOR-CHECKS.tsv');edge=T('EDGE-ANALYTIC.tsv');ode=J(D/'INDEPENDENT-RESERVOIR-ODE.json');obsr=T('OBSERVATION-BUDGET.tsv');face=T('FACE-FLOW-SENSITIVITY.tsv')
# Actual geometry gate: none of these synthetic tests are actual terrain inputs or supply qualification.
s=dict(track='B',status='synthetic-known valley, river, basin geometry uncertainty and finite water diagnostic only',prior=J(D/'R14-BASELINE.json'),synthetic_terrains=6,cells_each=12,stage_volume_comparisons=len(T('STAGE-VOLUME-KNOWN.tsv')),anchor_model_checks=len(anchor),max_center_error_m=max(float(x['center_max_error_m']) for x in anchor),max_observed_quarter_edge_error_m=max(float(x['observed_quarter_edge_max_error_m']) for x in anchor if x['quarter_edges_required']=='True'),max_shared_trace_error_m=max(float(x['shared_complete_trace_error_m']) for x in anchor),synthetic_observation_budget_cases=len(obsr),edge_analytic_controls=len(edge),edge_analytic_max_abs_error=max(float(x['absolute_error']) for x in edge),face_flow_sensitivity_cases=len(face),independent_ode_cases=len(ode),independent_ode_max_mass_residual=max(x['mass_residual_m3'] for x in ode),dynamic_cases=len(records),dynamic_main_cases=len(r),synthetic_grid_dynamic_cases=len(g),overflow_cases=len(o),below_sill_cases=len(b),dynamic_max_mass_relative=max(x['max_relative_mass_error'] for x in records),dynamic_min_volume_m3=min(x['min_volume_m3'] for x in records),finite_empty_controls=sum(x['empty'] for x in records),closed_controls=sum(x['closed'] for x in records),max_truth_refined_numerical_checkpoint_storage_L1_relative=max(x['cell_storage_checkpoint_L1_max_normalized'] for x in convergence if not '_dt2' in x['variation']),actual_eligible_m3=0,source_packets=60,qualified_sources=0,actual_measurements=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',s)
# visuals: known and inferred terrain maps and finite hydrograph for hidden/sinuous.
fig,ax=plt.subplots(2,3,figsize=(12,6.5))
for i,name in enumerate(['sinuous_river','hidden_river']):
 for j,mode in enumerate(['truth','corner_fan','coons']):
  z=sample(name,mode,64);z=z.reshape(NY,NX,64,64).transpose(0,2,1,3).reshape(NY*64,NX*64)
  low=min(terrain(name,*orig.T))-4;high=sample(name,'truth',64).max();im=ax[i,j].imshow(z,origin='lower',vmin=low,vmax=high,cmap='terrain');ax[i,j].set_title(name+' / '+mode);ax[i,j].set_xticks([]);ax[i,j].set_yticks([])
  fig.colorbar(im,ax=ax[i,j],fraction=.047,pad=.02,label='m')
fig.suptitle('Known synthetic terrain vs constrained reconstruction — no real DEM');fig.tight_layout();fig.savefig(D/'r15-terrain.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,name in zip(ax,['sinuous_river','hidden_river']):
 for mode in ('truth','corner_fan','edge_fan','coons','grid4','grid16'):
  x=get(r+g,name,mode,.5 if mode=='truth' else 1,256 if mode=='truth' else None,1024 if mode=='truth' else None)
  a.plot([0]+[q['t_s'] for q in x['log']],[0]+[q['outflow_m3'] for q in x['log']],label=mode)
 a.set_title(name);a.set_xlabel('seconds');a.set_ylabel('cumulative discharge (m³)');a.legend(fontsize=8)
fig.suptitle('Finite 32,000 m³ test / invisible depression false discharge');fig.tight_layout();fig.savefig(D/'r15-routing.png',dpi=145)
