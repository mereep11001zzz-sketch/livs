from pathlib import Path
import csv,json,math,os
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent;R=D.parents[1];P9=R/'parallel-r09/supply'
if os.environ.get('R10_OUTPUT'):D=Path(os.environ['R10_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
r=T(D/'route-monthly.tsv');f=J(D/'FLOOD-SUMMARY.json');g=J(D/'FLOOD-GEOMETRY.json');old=T(P9/'route-monthly.tsv');i=T(D/'independent-spill-routing.tsv');fc=J(D/'FLOOD-CONTROLS.json');hc=J(D/'HYDRAULIC-CONTROLS.json')
groups=[x['group'] for x in f];cells={(x['group'],int(x['cell_id'])):x for x in T(D/'cell-spill.tsv')}
blocked=[]
for e in T(P9/'terrain-edges.tsv'):
 if e['classification']=='positive_grade_candidate':continue
 x=cells[(e['group'],int(e['cell_id']))];y=cells[(e['group'],int(e['downstream_id']))]
 if x['plateau_id']==y['plateau_id']:why='same_static_level_component'
 elif float(x['candidate_spill_m'])>float(y['candidate_spill_m']):why='separate_lower_level_not_necessarily_selected'
 elif float(x['candidate_spill_m'])<float(y['candidate_spill_m']):why='raw_edge_runs_to_higher_static_level'
 else:why='separate_equal_level_inconsistent'
 assert why!='separate_equal_level_inconsistent'
 blocked.append(dict(group=e['group'],cell_id=e['cell_id'],downstream_id=e['downstream_id'],raw_classification=e['classification'],raw_drop_m=e['drop_m'],upstream_spill_m=x['candidate_spill_m'],downstream_spill_m=y['candidate_spill_m'],upstream_plateau=x['plateau_id'],downstream_plateau=y['plateau_id'],classification=why,actual_qualified=False))
assert len(blocked)==802
write('R09-BLOCKED-EDGE-DIAGNOSIS.tsv',blocked)
def select(name,y=2,width=10,policy='primary',initial='empty',dt=3,mode='unbounded_diagnostic'):
 return sorted([x for x in r if x['group']==name and int(x['year'])==y and int(x['width_m'])==width and x['path_policy']==policy and x['initial']==initial and x['mode']==mode and float(x['dt_h'])==dt],key=lambda x:int(x['month']))
def v(rr,k):return np.array([float(x[k]) for x in rr])
def prior(name):return sorted([x for x in old if x['group']==name and x['case']=='R09-symmetric' and int(x['year'])==2 and float(x['dt_h'])==3],key=lambda x:int(x['month']))
diag=[];packet=[];case_summary=[]
for name in groups:
 oldr=prior(name);new=select(name);first=select(name,1)
 q=v(new,'boundary_m3');raw=v(new,'input_m3');oldq=v(oldr,'boundary_m3');ob=v(oldr,'blocked_m3')
 diff=float(np.max(abs(raw-v(oldr,'input_m3'))))/max(1,float(raw.sum()))
 assert diff<1e-12
 # All R09 volume retained by current candidate network, initial reservoir mass is separate.
 d=[]
 for dt1,dt2 in [(24,12),(12,6),(6,3)]:
  d.append(float(abs(v(select(name,dt=dt1),'boundary_m3')-v(select(name,dt=dt2),'boundary_m3')).sum()))
 a=select(name,width=30);b=select(name,initial='filled_to_spill');c=select(name,policy='alternate');bounded=select(name,mode='bounded_geometry')
 row=dict(group=name,prior_input_match_relative=diff,year2_input_m3=float(raw.sum()),R09_boundary_m3=float(oldq.sum()),R09_unresolved_m3=float(ob.sum()),R10_boundary_m3=float(q.sum()),R10_storage_year_start_m3=float(new[0]['storage_begin_m3']),R10_storage_year_end_m3=float(new[-1]['storage_end_m3']),R10_pond_end_m3=float(new[-1]['pond_end_m3']),year2_storage_drift_m3=float(new[-1]['storage_end_m3'])-float(new[0]['storage_begin_m3']),initial_zero=abs(float(first[0]['storage_begin_m3']))<1e-12,refinement_24_12_m3=d[0],refinement_12_6_m3=d[1],refinement_6_3_m3=d[2],refinement_nontrivial=bool(d[0]>max(1e-6,float(raw.sum())*1e-12) and d[1]<d[0] and d[2]<d[1]),width30_L1_boundary_m3=float(abs(v(a,'boundary_m3')-q).sum()),alternate_path_L1_boundary_m3=float(abs(v(c,'boundary_m3')-q).sum()),filled_start_L1_boundary_m3=float(abs(v(b,'boundary_m3')-q).sum()),filled_stock_at_start_m3=float(select(name,1,initial='filled_to_spill')[0]['storage_begin_m3']),backwater_steps=sum(int(x['backwater_steps']) for x in new),extrapolation_steps=sum(int(x['extrapolation_steps']) for x in new),max_head_m=max(float(x['max_excess_head_m']) for x in new),bounded_boundary_m3=float(v(bounded,'boundary_m3').sum()),bounded_unresolved_expansion_m3=float(v(bounded,'unresolved_expansion_m3').sum()),bounded_expansion_events=sum(int(x['expansion_events']) for x in bounded),bounded_max_head_m=max(float(x['max_excess_head_m']) for x in bounded),actual_eligible_m3=0)
 diag.append(row)
 for label,rr in [('primary_empty_w10',new),('primary_empty_w30',a),('alternate_empty_w10',c),('primary_filled_w10',b),('bounded_geometry_w10',bounded)]:
  case_summary.append(dict(group=name,case=label,input_m3=float(v(rr,'input_m3').sum()),boundary_m3=float(v(rr,'boundary_m3').sum()),storage_start_m3=float(rr[0]['storage_begin_m3']),storage_end_m3=float(rr[-1]['storage_end_m3']),pond_end_m3=float(rr[-1]['pond_end_m3']),max_head_m=max(float(x['max_excess_head_m']) for x in rr),extrapolation_steps=sum(int(x['extrapolation_steps']) for x in rr),unresolved_expansion_m3=float(v(rr,'unresolved_expansion_m3').sum()),actual_eligible_m3=0))
 for month,x in enumerate(bounded,1):
  packet.append(dict(source_id='R10-B:'+name,month=month,boundary_candidate_m3=float(x['boundary_m3']),candidate_pond_storage_m3=float(x['pond_end_m3']),unresolved_expansion_m3=float(x['unresolved_expansion_m3']),actual_eligible_m3=0,qualified_source=False,actual_supply=False,missing_evidence=['qualified climate','measured actual subgrid bathymetry and depression storage','actual spill crest width and multi-outlet discharge','downstream hydraulic stage/river flow','validated surface period','environmental reserve','rights','intake/treatment/delivery']))
dump('R09-R10-COMPARISON.json',diag);dump('SCENARIO-COMPARISON.json',case_summary);dump('SOURCE-TO-SUPPLY.json',packet)
# Seasonal external demand arithmetic with finite candidate storage. Prior capacity unchanged; no actual allocation.
need=sorted([x for x in T(R/'parallel-r04/supply/periodic-country-monthly.tsv') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);assert len(dem)==12
cap=[];store=[]
for label,rr in [('primary_empty_w10',select('N03-LOCAL-UNION')),('primary_empty_w30',select('N03-LOCAL-UNION',width=30)),('alternate_empty_w10',select('N03-LOCAL-UNION',policy='alternate')),('primary_filled_w10',select('N03-LOCAL-UNION',initial='filled_to_spill')),('bounded_geometry_w10',select('N03-LOCAL-UNION',mode='bounded_geometry'))]:
 q=v(rr,'boundary_m3')
 for frac in (.3,.75,1.):
  qq=q*frac;net=dem-qq;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
  cap.append(dict(case=label,capture_fraction=frac,annual_boundary_candidate_m3=float(qq.sum()),annual_demand_m3=float(dem.sum()),annual_gap_lower_m3=gap,min_cyclic_capacity_m3=cyc,source_periodic_qualified=False,initial_stock_qualified=False,actual_eligible_m3=0))
  for C in (0.,2166756667.021267):
   storage=0.
   # Artificial repeated year-boundary candidate only, not qualified reservoir or water allocation.
   for y in range(1,4):
    for m in range(12):
     st=storage;avail=st+qq[m];served=min(dem[m],avail);spill=max(0.,avail-served-C);storage=avail-served-spill;res=storage-st-qq[m]+served+spill
     assert 0<=storage<=C+max(1,C)*1e-14 and abs(res)<max(1,avail)*1e-12
     store.append(dict(case=label,capture_fraction=frac,capacity_m3=C,year=y,month=m+1,inflow_m3=float(qq[m]),demand_m3=float(dem[m]),initial_m3=float(st),end_m3=float(storage),served_m3=float(served),shortage_m3=float(dem[m]-served),spill_m3=float(spill),mass_residual_m3=float(res),actual_eligible_m3=0))
dump('N03-CAPACITY-SENSITIVITY.json',cap);write('seasonal-storage.tsv',store)
counts={key:sum(x['classification']==key for x in blocked) for key in ('same_static_level_component','separate_lower_level_not_necessarily_selected','raw_edge_runs_to_higher_static_level')}
mass=max(abs(float(x['residual_m3']))/max(1,float(x['input_m3'])+float(x['storage_begin_m3'])) for x in r)
summary=dict(track='B',status='diagnostic depression/spill storage, no qualified climate or supply',prior='77c65809196478dbf5280bb77afc08d52c04257f',fine_cells=sum(x['fine_cells'] for x in f),independent_minimax_exact=sum(x['independent_exact'] for x in f),depression_plateaus=sum(x['depression_plateaus'] for x in f),flat_weir_plateaus=sum(x['flat_weir_plateaus'] for x in f),filled_cells=sum(x['filled_cells'] for x in f),closed_cells=sum(x['closed_cells'] for x in f),ambiguous_target_plateaus=sum(x['ambiguous_target_plateaus'] for x in f),R09_blocked_edge_classes=counts,flood_controls_passed=sum(x['passed'] for x in fc),flood_controls=len(fc),hydraulic_controls_passed=sum(x['passed'] for x in hc),hydraulic_controls=len(hc),route_months=len(r),independent_spill_route_rows=len(i),matched_R09_groups=sum(x['prior_input_match_relative']<1e-12 for x in diag),maximum_route_month_relative_residual=mass,maximum_route_step_relative_residual=max(float(x['max_step_relative_residual']) for x in r),maximum_weir_relative_residual=max(float(x['max_weir_equation_relative_residual']) for x in r),maximum_independent_relative_difference=max(float(x['independent_relative_difference']) for x in i),nontrivial_route_refinement=sum(x['refinement_nontrivial'] for x in diag),seasonal_storage_rows=len(store),max_seasonal_storage_residual_m3=max(abs(x['mass_residual_m3']) for x in store),source_packets=len(packet),qualified_sources=0,actual_eligible_m3=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',summary)
fig,axs=plt.subplots(2,3,figsize=(13,8),layout='constrained')
for ax,name in zip(axs.flat,groups):
 new=select(name);p=prior(name)
 ax.plot(range(1,13),v(p,'boundary_m3')/1e6,'--',label='R09 boundary')
 ax.plot(range(1,13),v(new,'boundary_m3')/1e6,label='R10 candidate boundary')
 ax.plot(range(1,13),v(select(name,mode='bounded_geometry'),'boundary_m3')/1e6,':',label='R10 bounded geometry')
 ax2=ax.twinx();ax2.plot(range(1,13),v(new,'pond_end_m3')/1e6,color='gray',alpha=.6,label='R10 pond storage');ax2.set_ylabel('Pond million m³')
 ax.set(title=name,xlabel='Month',ylabel='Boundary million m³');ax.grid(alpha=.2)
axs.flat[-1].axis('off');axs.flat[-1].legend(*axs.flat[0].get_legend_handles_labels(),loc='center')
fig.suptitle('R10-B — Unqualified raster spill/depression scenarios; not actual supply')
fig.savefig(D/'r10-water.png',dpi=140)
