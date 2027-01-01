from pathlib import Path
import csv,json,math,os
import numpy as np,networkx as nx
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent;R=D.parents[1];P11=R/'parallel-r11/supply'
if os.environ.get('R12_OUTPUT'):D=Path(os.environ['R12_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
src=(Path(__file__).resolve().parent/'geometry.py').read_text();exec(src[src.index('def tri('):src.index('controls=[]')])
r=T(D/'route-monthly.tsv');old=T(P11/'route-monthly.tsv');ga=J(D/'GEOMETRY-AUDIT.json');hc=J(D/'HYDRAULIC-CONTROLS.json');gc=J(D/'GEOMETRY-CONTROLS.json');cells=T(D/'subcell-geometry.tsv');edges=T(D/'face-crests.tsv');oldc=T(P11/'wet-grid-cells.tsv');groups=[x['group'] for x in ga]
def sel(g,y=2,c='D4',geom='mid',dt=3,initial='empty'):
 return sorted([x for x in r if x['group']==g and int(x['year'])==y and x['connectivity']==c and x['geometry']==geom and float(x['dt_h'])==dt and x['initial']==initial],key=lambda x:int(x['month']))
def prior(g,y=2,c='D4'):
 return sorted([x for x in old if x['group']==g and int(x['year'])==y and x['connectivity']==c and x['width_m']=='10' and x['initial']=='empty' and float(x['dt_h'])==3],key=lambda x:int(x['month']))
def ar(rr,k):return np.array([float(x[k]) for x in rr])
def vec_va(h,p,A):
 V=np.zeros(len(h));wet=np.zeros(len(h))
 for k in range(1,5):
  a,b,c=np.sort(p[:,[0,k,k%4+1]],axis=1).T
  above=(h>a)&(h>=c);V[above]+=A[above]/4*(h[above]-(a[above]+b[above]+c[above])/3);wet[above]+=A[above]/4
  lower=(h>a)&(h<=b)&(h<c)&(b>a)
  d=h[lower]-a[lower];den=(b[lower]-a[lower])*(c[lower]-a[lower])
  V[lower]+=A[lower]/4*d**3/(3*den);wet[lower]+=A[lower]/4*d*d/den
  upper=(h>b)&(h<c)
  aa,bb,cc,hh=a[upper],b[upper],c[upper],h[upper];area=A[upper]/4
  vb=(bb-aa)**2/(3*(cc-aa))
  V[upper]+=area*(vb+hh-bb-((cc-bb)**3-(cc-hh)**3)/(3*(cc-aa)*(cc-bb)))
  wet[upper]+=area*(1-(cc-hh)**2/((cc-aa)*(cc-bb)))
 return V,wet
# Stratified geometric samples (immutable cells, independent clip formula) and complete exact analytic area.
diag=[];case=[];wet=[];closed=[];packet=[];refine=[]
for g in groups:
 name=g;nd=sorted([x for x in cells if x['group']==g],key=lambda x:int(x['index']));n=len(nd)
 p=np.array([[float(x[k]) for k in ('center_z_m','NW_m','NE_m','SE_m','SW_m')] for x in nd]);A=np.array([float(x['area_m2']) for x in nd])
 # Curve discretization independent of water scenario: four fixed depth fractions on every raw-cell reconstruction.
 # Each resolution is nested in the raw vertex-height intervals; compare interpolation directly to exact triangle volume.
 maxerrs=[0.,0.,0.];sumerrs=[0.,0.,0.];count=0
 for row,area in zip(p,A):
  levels=np.unique(row)
  if len(levels)<2:continue
  for q in (.03,.13,.37,.71):
   hh=levels[0]+q*(levels[-1]-levels[0]);j=np.searchsorted(levels,hh,side='right')-1;j=min(j,len(levels)-2);lo,hi=levels[j:j+2]
   true=cell_va(hh,row,area)[0]
   for k,nsub in enumerate((4,8,16)):
    d=(hi-lo)/nsub;t=(hh-lo)/d;ii=min(nsub-1,int(t));ha=lo+ii*d;hb=ha+d
    va=cell_va(ha,row,area)[0];vb=cell_va(hb,row,area)[0];approx=va+(hh-ha)/d*(vb-va)
    err=abs(approx-true)/max(1,area*(levels[-1]-levels[0]));maxerrs[k]=max(maxerrs[k],err);sumerrs[k]+=err
   count+=1
 refine.append(dict(group=g,samples=count,resolutions=[4,8,16],max_scaled_volume_errors=maxerrs,mean_scaled_volume_errors=[x/max(1,count) for x in sumerrs],nonincreasing=all(maxerrs[k+1]<=maxerrs[k]+1e-12 for k in range(2)),actual_qualified=False))
 pr=prior(g);rr=sel(g);base=sel(g,geom='flat')
 old2=np.concatenate([ar(prior(g,y),'boundary_m3') for y in (1,2)]);new2=np.concatenate([ar(sel(g,y,geom='flat'),'boundary_m3') for y in (1,2)])
 flatdiff=float(abs(new2-old2).max())/max(1,float(old2.sum()))
 inputdiff=float(abs(ar(rr,'input_m3')-ar(pr,'input_m3')).max())/max(1,float(ar(pr,'input_m3').sum()));assert inputdiff<1e-12
 curves=[ar(sel(g,dt=t),'boundary_m3') for t in (24,12,6,3)];ds=[float(abs(curves[k]-curves[k+1]).sum()) for k in range(3)]
 qq=ar(rr,'boundary_m3');low=sel(g,geom='low');high=sel(g,geom='high');d8=sel(g,c='D8');fill=sel(g,initial='R10_stock_candidate')
 row=dict(group=g,R11_flat_regression_max_relative=flatdiff,input_match_relative=inputdiff,R11_boundary_m3=float(ar(pr,'boundary_m3').sum()),R11_max_1mm_wet_area_m2=max(float(x['wet_1mm_area_m2']) for x in pr),subcell_mid_boundary_m3=float(qq.sum()),subcell_mid_year2_initial_m3=float(rr[0]['storage_begin_m3']),subcell_mid_year2_storage_m3=float(rr[-1]['storage_end_m3']),subcell_mid_year2_drift_m3=float(rr[-1]['storage_end_m3'])-float(rr[0]['storage_begin_m3']),low_crest_boundary_m3=float(ar(low,'boundary_m3').sum()),high_crest_boundary_m3=float(ar(high,'boundary_m3').sum()),D8_boundary_m3=float(ar(d8,'boundary_m3').sum()),filled_initial_boundary_m3=float(ar(fill,'boundary_m3').sum()),L1_24_12_m3=ds[0],L1_12_6_m3=ds[1],L1_6_3_m3=ds[2],nontrivial_refinement=bool(ds[0]>max(1e-6,float(ar(rr,'input_m3').sum())*1e-12) and ds[1]<ds[0] and ds[2]<ds[1]),actual_eligible_m3=0)
 for label,series in [('flat-regression',base),('mid-D4',rr),('low-D4',low),('high-D4',high),('mid-D8',d8),('mid-filled',fill)]:
  case.append(dict(group=g,case=label,year2_boundary_m3=float(ar(series,'boundary_m3').sum()),year2_storage_begin_m3=float(series[0]['storage_begin_m3']),year2_storage_end_m3=float(series[-1]['storage_end_m3']),max_interpolated_wet_area_m2=max(float(x['interpolated_wet_area_m2']) for x in series),max_depth_m=max(float(x['max_depth_m']) for x in series),actual_eligible_m3=0))
 for month,x in enumerate(rr,1):packet.append(dict(source_id='R12-B:'+g,month=month,boundary_candidate_m3=float(x['boundary_m3']),candidate_storage_m3=float(x['storage_end_m3']),actual_eligible_m3=0,qualified_source=False,actual_supply=False,missing_evidence=['qualified atmosphere','measured true subcell hypsometry and hydraulic face','validated wetness/depth/evaporation/infiltration','actual seasonal hydrology','rights/environmental flow/intake/treatment/delivery']))
 oldnd=sorted([x for x in oldc if x['group']==g],key=lambda x:int(x['index']));seed=[x['designated_seed']=='True' for x in oldnd]
 ee=[x for x in edges if x['group']==g]
 for conn in ('D4','D8'):
  series=sel(g,c=conn);cr=T(D/f'{g}-{conn}-mid-ns8-init0-cells.tsv')
  sub=[x for x in ee if conn=='D8' or x['diagonal']=='0'];graph=nx.Graph();graph.add_nodes_from(range(n));graph.add_edges_from((int(x['a']),int(x['b'])) for x in sub)
  ids=sorted(set().union(*(cc for cc in nx.connected_components(graph) if not any(seed[i] for i in cc))))
  srcin=(D/f'{g}-{conn}-mid.tsv').read_text().splitlines();qmat=np.array([[float(t) for t in line.split()[-12:]] for line in srcin[1:n+1]])
  for m in range(1,13):
   subset=sorted([x for x in cr if int(x['month'])==m],key=lambda x:int(x['index']));h=np.array([float(x['stage_m']) for x in subset]);v=np.array([float(x['volume_m3']) for x in subset]);assert (v>=0).all()
   vol,area=vec_va(h,p,A)
   assert (area>=-1e-10).all() and (area<=A*(1+1e-12)).all()
   convex_violation=float(np.max(np.maximum(0.,vol-v)/np.maximum(1.,np.maximum(v,A))))
   assert convex_violation<1e-10
   # Wet area above 1mm depth uses the same shape but water surface threshold h-0.001.
   _,wet1=vec_va(h-.001,p,A)
   actual=series[m-1];vdiff=abs(v.sum()-float(actual['storage_end_m3']))/max(1,float(v.sum()));assert vdiff<1e-12
   sample=sorted(set(np.linspace(0,n-1,min(n,64),dtype=int).tolist()));verr=aerr=0.
   for k in sample:
    va,aa=geom(h[k],p[k],A[k]);verr=max(verr,abs(va-vol[k])/max(1,A[k],abs(va)));aerr=max(aerr,abs(aa-area[k])/A[k])
   assert verr<1e-10 and aerr<1e-10
   exp=float(qmat[ids,:].sum()+qmat[ids,:m].sum()) if ids else 0.;obs=float(v[ids].sum()) if ids else 0.;cdiff=abs(exp-obs)/max(1,exp);assert cdiff<1e-10
   closed.append(dict(group=g,connectivity=conn,month=m,closed_cells=len(ids),cumulative_input_m3=exp,stored_m3=obs,relative_difference=cdiff,passed=True))
   interpvol=float(abs(vol-v).sum());wet.append(dict(group=g,connectivity=conn,month=m,modeled_storage_m3=float(v.sum()),exact_triangle_storage_at_stage_m3=float(vol.sum()),model_vs_exact_volume_L1_m3=interpvol,model_vs_exact_volume_relative=interpvol/max(1,float(v.sum())),convex_interpolation_underestimate_scaled=convex_violation,interpolated_wet_area_m2=float(actual['interpolated_wet_area_m2']),exact_candidate_wet_area_m2=float(area.sum()),exact_candidate_1mm_area_m2=float(wet1.sum()),independent_storage_relative=vdiff,polygon_samples=len(sample),independent_polygon_volume_error=verr,independent_polygon_area_error=aerr,passed=True))
  if conn=='D4':
   ww=[x for x in wet if x['group']==g and x['connectivity']=='D4']
   row.update(subcell_exact_max_wet_area_m2=max(x['exact_candidate_wet_area_m2'] for x in ww),subcell_exact_max_1mm_area_m2=max(x['exact_candidate_1mm_area_m2'] for x in ww),subcell_max_stage_volume_approx_relative=max(x['model_vs_exact_volume_relative'] for x in ww))
 diag.append(row)
dump('GEOMETRY-REFINEMENT.json',refine);dump('R11-R12-COMPARISON.json',diag);dump('SCENARIOS.json',case);dump('SOURCE-TO-SUPPLY.json',packet);write('WET-AREA-EXACT-CANDIDATE.tsv',wet);write('CLOSED-COMPONENT-CHECKS.tsv',closed)
# Capacity arithmetic using unchanged demand and candidate boundary. No actual supply.
need=sorted([x for x in T(R/'parallel-r04/supply/periodic-country-monthly.tsv') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);caps=[];storage=[]
for label,rr in [('mid-D4',sel('N03-LOCAL-UNION')),('low-D4',sel('N03-LOCAL-UNION',geom='low')),('high-D4',sel('N03-LOCAL-UNION',geom='high')),('mid-D8',sel('N03-LOCAL-UNION',c='D8')),('mid-filled',sel('N03-LOCAL-UNION',initial='R10_stock_candidate'))]:
 q=ar(rr,'boundary_m3')
 for f in (.3,.75,1.):
  qq=q*f;net=dem-qq;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
  caps.append(dict(case=label,capture_fraction=f,annual_candidate_m3=float(qq.sum()),annual_demand_m3=float(dem.sum()),annual_gap_lower_m3=gap,cyclic_capacity_m3=cyc,actual_eligible_m3=0))
  for C in (0.,2166756667.021267):
   s=0.
   for y in range(1,4):
    for m in range(12):
     init=s;av=init+qq[m];served=min(dem[m],av);spill=max(0,av-served-C);s=av-served-spill;res=s-init-qq[m]+served+spill
     assert 0<=s<=C+max(1,C)*1e-14 and abs(res)<max(1,av)*1e-12
     storage.append(dict(case=label,capture_fraction=f,capacity_m3=C,year=y,month=m+1,inflow_m3=float(qq[m]),initial_m3=float(init),end_m3=float(s),demand_m3=float(dem[m]),shortage_m3=float(dem[m]-served),spill_m3=float(spill),mass_residual_m3=float(res),actual_eligible_m3=0))
dump('N03-CAPACITY-SENSITIVITY.json',caps);write('seasonal-storage.tsv',storage)
summary=dict(track='B',status='diagnostic interpolated subcell geometry and stage-volume; no qualified climate/supply',prior='f2553dd0f043dba9418d51d3c66c6ea75edf5b3c',fine_cells=sum(x['fine_cells'] for x in ga),raw_centers_exact=sum(x['raw_centers_exact'] for x in ga),corner_partial_count=sum(x['corner_partial_count'] for x in ga),geometry_controls_passed=sum(x['passed'] for x in gc),geometry_controls=len(gc),hydraulic_controls_passed=sum(x['passed'] for x in hc),hydraulic_controls=len(hc),max_geometry_reference_volume_error=max(x['max_triangle_volume_reference_relative'] for x in ga),max_geometry_reference_area_error=max(x['max_triangle_area_reference_relative'] for x in ga),geometry_refinement_groups=sum(x['nonincreasing'] for x in refine),route_months=len(r),flat_regression_groups=sum(x['R11_flat_regression_max_relative']<1e-10 for x in diag),flat_regression_max_relative=max(x['R11_flat_regression_max_relative'] for x in diag),matched_R11_input_groups=sum(x['input_match_relative']<1e-12 for x in diag),nontrivial_route_refinement=sum(x['nontrivial_refinement'] for x in diag),max_route_month_relative_residual=max(abs(float(x['residual_m3']))/max(1,float(x['input_m3'])+float(x['storage_begin_m3'])) for x in r),max_route_step_relative_residual=max(float(x['max_step_relative_residual']) for x in r),wet_area_checks=len(wet),wet_area_polygon_samples=sum(x['polygon_samples'] for x in wet),wet_area_independent_passed=sum(x['passed'] for x in wet),max_actual_stage_polygon_volume_error=max(x['independent_polygon_volume_error'] for x in wet),max_actual_stage_polygon_area_error=max(x['independent_polygon_area_error'] for x in wet),max_stage_volume_approx_relative=max(x['model_vs_exact_volume_relative'] for x in wet),max_convex_interpolation_underestimate=max(x['convex_interpolation_underestimate_scaled'] for x in wet),closed_component_checks=len(closed),closed_positive_volume_checks=sum(x['cumulative_input_m3']>0 for x in closed),max_closed_component_relative=max(x['relative_difference'] for x in closed),seasonal_storage_rows=len(storage),max_seasonal_storage_residual_m3=max(abs(x['mass_residual_m3']) for x in storage),source_packets=len(packet),qualified_sources=0,actual_eligible_m3=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',summary)
fig,axes=plt.subplots(2,3,figsize=(13,8),layout='constrained')
for g,ax in zip(groups,axes.flat):
 rr=sel(g);pr=prior(g);ax.plot(range(1,13),ar(pr,'boundary_m3')/1e6,'--',label='R11 flat');ax.plot(range(1,13),ar(rr,'boundary_m3')/1e6,label='R12 mid crest');ax.plot(range(1,13),ar(sel(g,geom='low'),'boundary_m3')/1e6,':',label='R12 low crest');ax.plot(range(1,13),ar(sel(g,geom='high'),'boundary_m3')/1e6,'-.',label='R12 high crest')
 ax2=ax.twinx();w=[x['exact_candidate_1mm_area_m2']/1e6 for x in wet if x['group']==g and x['connectivity']=='D4'];ax2.plot(range(1,13),w,color='gray',alpha=.5);ax2.set_ylabel('Candidate wet area ≥1mm km²')
 ax.set(title=g,xlabel='Month',ylabel='Boundary million m³');ax.grid(alpha=.15)
axes.flat[-1].axis('off');axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(),loc='center');fig.suptitle('R12-B — interpolated subcell geometry, not measured bathymetry or supply');fig.savefig(D/'r12-water.png',dpi=140)
