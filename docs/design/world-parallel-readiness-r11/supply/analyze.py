from pathlib import Path
import csv,json,math,os
import numpy as np,networkx as nx
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent;R=D.parents[1];P10=R/'parallel-r10/supply';P9=R/'parallel-r09/supply'
if os.environ.get('R11_OUTPUT'):D=Path(os.environ['R11_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
r=T(D/'route-monthly.tsv');old=T(P10/'route-monthly.tsv');a=J(D/'NETWORK-AUDIT.json');ctrl=J(D/'HYDRAULIC-CONTROLS.json');cells=T(D/'wet-grid-cells.tsv');edges=T(D/'wet-grid-edges.tsv');groups=[x['group'] for x in a]
def sel(name,y=2,conn='D4',width='10',initial='empty',dt=3):
 return sorted([x for x in r if x['group']==name and int(x['year'])==y and x['connectivity']==conn and x['width_m']==str(width) and x['initial']==initial and float(x['dt_h'])==dt],key=lambda x:int(x['month']))
def prior(name):return sorted([x for x in old if x['group']==name and int(x['year'])==2 and x['mode']=='bounded_geometry'],key=lambda x:int(x['month']))
def ar(rr,key):return np.array([float(x[key]) for x in rr])
diag=[];case_summary=[];packet=[];wet_checks=[];closed_checks=[]
for name in groups:
 rr=sel(name);pr=prior(name);q=ar(rr,'boundary_m3');raw=ar(rr,'input_m3');diff=float(abs(raw-ar(pr,'input_m3')).max())/max(1,float(raw.sum()));assert diff<1e-12
 curves=[ar(sel(name,dt=t),'boundary_m3') for t in (24,12,6,3)];delta=[float(abs(curves[k]-curves[k+1]).sum()) for k in range(3)]
 widths=sel(name,width='30');diagonal=sel(name,conn='D8');filled=sel(name,initial='filled_R10_hypothesis');whole=sel(name,width='fullface')
 diag.append(dict(group=name,R10_input_match_relative=diff,year2_input_m3=float(raw.sum()),R10_bounded_boundary_m3=float(ar(pr,'boundary_m3').sum()),R10_unresolved_expansion_m3=float(ar(pr,'unresolved_expansion_m3').sum()),D4_boundary_m3=float(q.sum()),D4_storage_begin_m3=float(rr[0]['storage_begin_m3']),D4_storage_end_m3=float(rr[-1]['storage_end_m3']),D4_storage_drift_m3=float(rr[-1]['storage_end_m3'])-float(rr[0]['storage_begin_m3']),D4_monthly_cross_plateau_transfer_m3=float(ar(rr,'cross_plateau_transfer_m3').sum()),D4_prior_block_forward_m3=float(ar(rr,'prior_block_forward_m3').sum()),D4_prior_block_reverse_m3=float(ar(rr,'prior_block_reverse_m3').sum()),D4_max_wet_area_m2=max(float(x['wet_area_m2']) for x in rr),D4_max_1mm_wet_area_m2=max(float(x['wet_1mm_area_m2']) for x in rr),D4_max_depth_m=max(float(x['max_depth_m']) for x in rr),D4_max_cells_above_R10_level=max(int(x['above_R10_level_cells']) for x in rr),D4_max_cross_plateau_wet_edges=max(int(x['connected_cross_plateau_edges']) for x in rr),D4_max_wet_components=max(int(x['connected_wet_components']) for x in rr),L1_24_12_m3=delta[0],L1_12_6_m3=delta[1],L1_6_3_m3=delta[2],nontrivial_refinement=bool(delta[0]>max(1e-6,float(raw.sum())*1e-12) and delta[1]<delta[0] and delta[2]<delta[1]),D4_width30_L1_m3=float(abs(ar(widths,'boundary_m3')-q).sum()),D8_L1_m3=float(abs(ar(diagonal,'boundary_m3')-q).sum()),D4_fullface_L1_m3=float(abs(ar(whole,'boundary_m3')-q).sum()),D4_initial_filled_L1_m3=float(abs(ar(filled,'boundary_m3')-q).sum()),D4_initial_filled_stock_m3=float(sel(name,y=1,initial='filled_R10_hypothesis')[0]['storage_begin_m3']),actual_eligible_m3=0))
 for label,rr0 in [('D4-10-empty',rr),('D4-30-empty',widths),('D8-10-empty',diagonal),('D4-fullface-empty',whole),('D4-10-filled',filled)]:
  case_summary.append(dict(group=name,case=label,year2_input_m3=float(ar(rr0,'input_m3').sum()),year2_boundary_m3=float(ar(rr0,'boundary_m3').sum()),year2_storage_begin_m3=float(rr0[0]['storage_begin_m3']),year2_storage_end_m3=float(rr0[-1]['storage_end_m3']),max_depth_m=max(float(x['max_depth_m']) for x in rr0),max_wet_area_m2=max(float(x['wet_area_m2']) for x in rr0),max_wet_1mm_area_m2=max(float(x['wet_1mm_area_m2']) for x in rr0),max_connected_wet_components=max(int(x['connected_wet_components']) for x in rr0),max_cross_plateau_wet_edges=max(int(x['connected_cross_plateau_edges']) for x in rr0),sum_cross_plateau_transfer_m3=float(ar(rr0,'cross_plateau_transfer_m3').sum()),sum_prior_block_forward_m3=float(ar(rr0,'prior_block_forward_m3').sum()),sum_prior_block_reverse_m3=float(ar(rr0,'prior_block_reverse_m3').sum()),sum_diagonal_transfer_m3=float(ar(rr0,'diagonal_transfer_m3').sum()),actual_eligible_m3=0))
 for month,x in enumerate(rr,1):
  packet.append(dict(source_id='R11-B:'+name,month=month,boundary_candidate_m3=float(x['boundary_m3']),candidate_wet_storage_m3=float(x['storage_end_m3']),actual_eligible_m3=0,qualified_source=False,actual_supply=False,missing_evidence=['qualified climate','actual subgrid terrain/cell area wetting and bed crest','channel cross-section/roughness and true hydraulic equations','evaporation/infiltration/groundwater surface coupling','validated seasonal cycle','rights/environmental flows/intake/treatment/delivery']))
 # Independent wet storage & connectivity from saved cell arrays at every month, no reuse native union-find.
 nd=sorted([x for x in cells if x['group']==name],key=lambda x:int(x['index']))
 ee=[x for x in edges if x['group']==name]
 zz=np.array([float(x['z_m']) for x in nd]);area=np.array([float(x['area_m2']) for x in nd]);p=np.array([int(x['R10_plateau']) for x in nd]);n=len(nd)
 for conn in ('D4','D8'):
  cr=T(D/f'{name}-{conn}-w10-full0-ns8-cells.tsv')
  subset=[x for x in ee if conn=='D8' or x['diagonal']=='0'];ia=np.array([int(x['a']) for x in subset],int);ib=np.array([int(x['b']) for x in subset],int);crest=np.array([float(x['candidate_crest_m']) for x in subset])
  native=sel(name,conn=conn)
  graph0=nx.Graph();graph0.add_nodes_from(range(n));graph0.add_edges_from(zip(ia.tolist(),ib.tolist()))
  seed=[x['designated_seed']=='True' for x in nd]
  closed=sorted(set().union(*(cc for cc in nx.connected_components(graph0) if not any(seed[k] for k in cc))))
  inputfile=(D/f'{name}-{conn}-w10.tsv').read_text().splitlines()
  qmat=np.array([[float(t) for t in line.split()[5:]] for line in inputfile[1:n+1]])
  for m in range(1,13):
   c=sorted([x for x in cr if int(x['month'])==m],key=lambda x:int(x['index']));assert len(c)==n
   v=np.array([float(x['volume_m3']) for x in c]);depth=v/area;stage=zz+depth
   assert (v>=0).all() and np.max(abs(depth-np.array([float(x['depth_m']) for x in c])))<1e-12
   wet=v>0;wet1=depth>=.001;connected=(wet[ia]&wet[ib]&(depth[ia]>=crest-zz[ia])&(depth[ib]>=crest-zz[ib]))
   graph=nx.Graph();graph.add_nodes_from(np.flatnonzero(wet).tolist());graph.add_edges_from(zip(ia[connected].tolist(),ib[connected].tolist()))
   cc=nx.number_connected_components(graph) if graph.number_of_nodes() else 0
   cw=int(np.count_nonzero(connected&(p[ia]!=p[ib])))
   actual=native[m-1];massdiff=abs(float(v.sum())-float(actual['storage_end_m3']))/max(1,float(v.sum()))
   wetdiff=abs(float(area[wet].sum())-float(actual['wet_area_m2']))/max(1,float(area.sum()))
   area1diff=abs(float(area[wet1].sum())-float(actual['wet_1mm_area_m2']))/max(1,float(area.sum()))
   passed=massdiff<1e-12 and wetdiff<1e-12 and area1diff<1e-12 and cc==int(actual['connected_wet_components']) and cw==int(actual['connected_cross_plateau_edges'])
   wet_checks.append(dict(group=name,connectivity=conn,month=m,cell_count=n,storage_relative_diff=massdiff,wet_area_relative_diff=wetdiff,wet_1mm_area_relative_diff=area1diff,independent_components=cc,native_components=int(actual['connected_wet_components']),independent_cross_R10_wet_edges=cw,native_cross_R10_wet_edges=int(actual['connected_cross_plateau_edges']),passed=passed))
   assert passed,wet_checks[-1]
   # Closed components with no authorized seed: their cumulative source must remain in their own cells.
   expected=float(qmat[closed,:].sum()+qmat[closed,:m].sum()) if closed else 0.
   obs=float(v[closed].sum()) if closed else 0.
   cdiff=abs(expected-obs)/max(1,expected)
   assert cdiff<1e-12
   closed_checks.append(dict(group=name,connectivity=conn,month=m,closed_cells=len(closed),cumulative_candidate_input_m3=expected,measured_closed_storage_m3=obs,relative_difference=cdiff,passed=True))
write('CLOSED-COMPONENT-INDEPENDENT-CHECKS.tsv',closed_checks)
write('WET-AREA-INDEPENDENT-CHECKS.tsv',wet_checks);dump('R10-R11-COMPARISON.json',diag);dump('SCENARIO-COMPARISON.json',case_summary);dump('SOURCE-TO-SUPPLY.json',packet)
# External monthly reservoir needs using only diagnostic boundary volumes. Keep R10 no qualification.
need=sorted([x for x in T(R/'parallel-r04/supply/periodic-country-monthly.tsv') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);assert len(dem)==12
caps=[];storage=[]
for name,rr in [('D4-10-empty',sel('N03-LOCAL-UNION')),('D4-30-empty',sel('N03-LOCAL-UNION',width='30')),('D8-10-empty',sel('N03-LOCAL-UNION',conn='D8')),('D4-fullface-empty',sel('N03-LOCAL-UNION',width='fullface')),('D4-10-filled',sel('N03-LOCAL-UNION',initial='filled_R10_hypothesis'))]:
 q=ar(rr,'boundary_m3')
 for f in (.3,.75,1.):
  qq=q*f;net=dem-qq;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
  caps.append(dict(case=name,capture_fraction=f,annual_candidate_boundary_m3=float(qq.sum()),annual_demand_m3=float(dem.sum()),annual_gap_lower_m3=gap,cyclic_capacity_m3=cyc,actual_eligible_m3=0))
  for C in (0.,2166756667.021267):
   s=0.
   for y in range(1,4):
    for mo in range(12):
     ini=s;av=ini+qq[mo];served=min(dem[mo],av);spill=max(0.,av-served-C);s=av-served-spill;res=s-ini-qq[mo]+served+spill
     assert 0<=s<=C+max(1,C)*1e-14 and abs(res)<=max(1,av)*1e-12
     storage.append(dict(case=name,capture_fraction=f,capacity_m3=C,year=y,month=mo+1,inflow_m3=float(qq[mo]),demand_m3=float(dem[mo]),initial_m3=float(ini),storage_end_m3=float(s),served_m3=float(served),shortage_m3=float(dem[mo]-served),spill_m3=float(spill),mass_residual_m3=float(res),actual_eligible_m3=0))
dump('N03-CAPACITY-SENSITIVITY.json',caps);write('seasonal-storage.tsv',storage)
summary=dict(track='B',status='diagnostic adjacent wet raster multi-basin; no qualified climate or supply',prior='cba431b9939821d4d4d76d8a8105274ec4ffb793',fine_cells=sum(x['fine_cells'] for x in a),D4_edges=sum(x['connectivity'][0]['edges'] for x in a),D8_edges=sum(x['connectivity'][1]['edges'] for x in a),D4_closed_cells=sum(x['connectivity'][0]['closed_cells'] for x in a),D8_closed_cells=sum(x['connectivity'][1]['closed_cells'] for x in a),D4_prior_block_edges=sum(x['connectivity'][0]['prior_block_edges'] for x in a),D8_prior_block_edges=sum(x['connectivity'][1]['prior_block_edges'] for x in a),hydraulic_controls_passed=sum(x['passed'] for x in ctrl),hydraulic_controls=len(ctrl),route_months=len(r),matched_R10_groups=sum(x['R10_input_match_relative']<1e-12 for x in diag),nontrivial_route_refinement=sum(x['nontrivial_refinement'] for x in diag),max_route_month_relative_residual=max(abs(float(x['residual_m3']))/max(1,float(x['input_m3'])+float(x['storage_begin_m3'])) for x in r),max_route_step_relative_residual=max(float(x['max_step_relative_residual']) for x in r),wet_area_independent_checks=len(wet_checks),wet_area_independent_passed=sum(x['passed'] for x in wet_checks),max_wet_storage_independent_diff=max(x['storage_relative_diff'] for x in wet_checks),max_wet_area_independent_diff=max(x['wet_area_relative_diff'] for x in wet_checks),closed_component_checks=len(closed_checks),closed_positive_volume_checks=sum(x['cumulative_candidate_input_m3']>0 for x in closed_checks),max_closed_component_independent_diff=max(x['relative_difference'] for x in closed_checks),seasonal_storage_rows=len(storage),max_seasonal_storage_residual_m3=max(abs(x['mass_residual_m3']) for x in storage),source_packets=len(packet),qualified_sources=0,actual_eligible_m3=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',summary)
fig,axs=plt.subplots(2,3,figsize=(13,8),layout='constrained')
for ax,name in zip(axs.flat,groups):
 rr=sel(name);ax.plot(range(1,13),ar(prior(name),'boundary_m3')/1e6,'--',label='R10 bounded');ax.plot(range(1,13),ar(rr,'boundary_m3')/1e6,label='D4 w10')
 ax.plot(range(1,13),ar(sel(name,conn='D8'),'boundary_m3')/1e6,':',label='D8 w10');ax.plot(range(1,13),ar(sel(name,width='fullface'),'boundary_m3')/1e6,'-.',label='D4 full face')
 ax2=ax.twinx();ax2.plot(range(1,13),ar(rr,'storage_end_m3')/1e6,color='gray',alpha=.5);ax2.set_ylabel('Wet storage million m³')
 ax.set(title=name,xlabel='Month',ylabel='Boundary million m³');ax.grid(alpha=.2)
axs.flat[-1].axis('off');axs.flat[-1].legend(*axs.flat[0].get_legend_handles_labels(),loc='center')
fig.suptitle('R11-B — adjacent wet raster, alternative width and connectivity; no source qualification');fig.savefig(D/'r11-water.png',dpi=140)
