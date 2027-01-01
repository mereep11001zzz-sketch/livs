from pathlib import Path
import csv,json,math,os,hashlib
import numpy as np,networkx as nx
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from exact import direct_inverse,bisection,vec_va,geom
D=Path(__file__).resolve().parent;R=D.parents[1];P12=R/'parallel-r12/supply';P11=R/'parallel-r11/supply'
if os.environ.get('R13_OUTPUT'):D=Path(os.environ['R13_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
r=T(D/'route-monthly.tsv');old=T(P12/'route-monthly.tsv');cells=T(P12/'subcell-geometry.tsv');faces=T(P12/'face-crests.tsv');oldc=T(P11/'wet-grid-cells.tsv');ga=J(D/'GEOMETRY-REFINE.json');hc=J(D/'HYDRAULIC-CONTROLS.json');groups=[x['group'] for x in ga]
geo=np.load(R/'parallel-r03/supply/sources/N08-geography-design-r02.npz');z=geo['z'];land=geo['land'];H,W=z.shape
def sel(g,y=2,c='D4',geom='mid',res=16,dt=3,init='empty'):
 return sorted([x for x in r if x['group']==g and int(x['year'])==y and x['connectivity']==c and x['geometry']==geom and int(x['resolution'])==res and float(x['dt_h'])==dt and x['initial']==init],key=lambda x:int(x['month']))
def prior(g,y=2,c='D4',dt=3):
 return sorted([x for x in old if x['group']==g and int(x['year'])==y and x['connectivity']==c and x['geometry']=='mid' and float(x['dt_h'])==dt and x['initial']=='empty'],key=lambda x:int(x['month']))
def ar(rr,k):return np.array([float(x[k]) for x in rr])
diag=[];wet=[];closed=[];deep=[];packets=[];control=[];case=[]
# Manufactured exact curve inversion controls, including dry/flat, repeated vertices and high-volume water.
p0=np.array([[0.,0.,0.,0.,0.],[2.,0.,1.,3.,4.],[0.,0.,2.,2.,0.],[2.,2.,2.,0.,0.]])
for vv in (0.,.0001,.01,.5,2.,10.):
 V=np.full(len(p0),vv);A=np.ones(len(p0));h=direct_inverse(V,p0,A);ref=bisection(V,p0,A);calc,_=vec_va(h,p0,A)
 err=float(abs(calc-V).max());he=float(abs(h-ref).max());control.append(dict(volume_m3=vv,volume_error_m3=err,independent_stage_error_m=he,passed=err<1e-10 and he<1e-8))
try:
 direct_inverse(np.array([-1.]),p0[:1],np.ones(1));negative=False
except ValueError:negative=True
control.append(dict(name='negative exact inverse volume rejected',passed=negative))
assert all(x['passed'] for x in control)
dump('EXACT-INVERSE-CONTROLS.json',control)
for g in groups:
 nd=sorted([x for x in cells if x['group']==g],key=lambda x:int(x['index']));n=len(nd);p=np.array([[float(x[k]) for k in ('center_z_m','NW_m','NE_m','SE_m','SW_m')] for x in nd]);A=np.array([float(x['area_m2']) for x in nd]);pmin=p.min(axis=1)
 pr=prior(g);rr=sel(g);base=np.concatenate([ar(sel(g,y,res=4),'boundary_m3') for y in (1,2)]);oldb=np.concatenate([ar(prior(g,y),'boundary_m3') for y in (1,2)])
 cached_diff=float(abs(base-oldb).max())/max(1,float(oldb.sum()));assert cached_diff<1e-12
 inp=abs(ar(rr,'input_m3')-ar(pr,'input_m3')).max()/max(1,float(ar(pr,'input_m3').sum()));assert inp<1e-12
 mid6=sel(g,dt=6);profile=sel(g,geom='profile',dt=6);d8=sel(g,c='D8')
 row=dict(group=g,cached_curve4_regression_relative=cached_diff,matched_input_relative=float(inp),R12_mid_boundary_m3=float(ar(pr,'boundary_m3').sum()),R13_mid_boundary_m3=float(ar(rr,'boundary_m3').sum()),R13_mid_storage_begin_m3=float(rr[0]['storage_begin_m3']),R13_mid_storage_end_m3=float(rr[-1]['storage_end_m3']),R13_mid_storage_drift_m3=float(rr[-1]['storage_end_m3'])-float(rr[0]['storage_begin_m3']),R13_D8_boundary_m3=float(ar(d8,'boundary_m3').sum()),R13_D4_6h_boundary_m3=float(ar(mid6,'boundary_m3').sum()),R13_profile_6h_boundary_m3=float(ar(profile,'boundary_m3').sum()),R13_profile_vs_mid_month_L1_m3=float(abs(ar(profile,'boundary_m3')-ar(mid6,'boundary_m3')).sum()),R13_6h_3h_month_L1_m3=float(abs(ar(mid6,'boundary_m3')-ar(rr,'boundary_m3')).sum()),actual_eligible_m3=0)
 for label,series in [('curve4-regression',sel(g,res=4)),('curve16-mid-D4-3h',rr),('curve16-mid-D4-6h',mid6),('curve16-mid-D8-3h',d8),('curve16-profile-D4-6h',profile)]:
  case.append(dict(group=g,case=label,boundary_m3=float(ar(series,'boundary_m3').sum()),storage_initial_m3=float(series[0]['storage_begin_m3']),storage_final_m3=float(series[-1]['storage_end_m3']),actual_eligible_m3=0))
 if g=='N03-LOCAL-UNION':
  filled=sel(g,dt=6,init='R10_stock_candidate');case.append(dict(group=g,case='curve16-mid-D4-6h-R10-stock',boundary_m3=float(ar(filled,'boundary_m3').sum()),storage_initial_m3=float(filled[0]['storage_begin_m3']),storage_final_m3=float(filled[-1]['storage_end_m3']),actual_eligible_m3=0))
 for m,x in enumerate(rr,1):packets.append(dict(source_id='R13-B:'+g,month=m,boundary_candidate_m3=float(x['boundary_m3']),candidate_storage_m3=float(x['storage_end_m3']),actual_eligible_m3=0,qualified_source=False,actual_supply=False,missing_evidence=['qualified climate','measured subcell geometry','verified wet hydraulic face','validated seasonal cycle','environmental reserve','rights','intake','treatment','delivery']))
 oldnd=sorted([x for x in oldc if x['group']==g],key=lambda x:int(x['index']));seed=[x['designated_seed']=='True' for x in oldnd];ff=[x for x in faces if x['group']==g]
 for conn in ('D4','D8'):
  seq=sel(g,c=conn);cr=T(D/f'{g}-{conn}-mid-curve16-ns8-init0-cells.tsv');prior_cells=T(P12/f'{g}-{conn}-mid-ns8-init0-cells.tsv')
  sub=[x for x in ff if conn=='D8' or x['diagonal']=='0'];graph=nx.Graph();graph.add_nodes_from(range(n));graph.add_edges_from((int(x['a']),int(x['b'])) for x in sub)
  ids=sorted(set().union(*(cc for cc in nx.connected_components(graph) if not any(seed[i] for i in cc))));idset=set(ids)
  srcin=(D/f'{g}-{conn}-mid-curve16.tsv').read_text().splitlines();qmat=np.array([[float(t) for t in line.split()[-12:]] for line in srcin[1:n+1]])
  for m in range(1,13):
   subc=sorted([x for x in cr if int(x['month'])==m],key=lambda x:int(x['index']));h=np.array([float(x['stage_m']) for x in subc]);v=np.array([float(x['volume_m3']) for x in subc])
   oldsub=sorted([x for x in prior_cells if int(x['month'])==m],key=lambda x:int(x['index']));oh=np.array([float(x['stage_m']) for x in oldsub]);ov=np.array([float(x['volume_m3']) for x in oldsub])
   exacth=direct_inverse(v,p,A,h);ev,ea=vec_va(exacth,p,A);_,ea1=vec_va(exacth-.001,p,A)
   # Independent bisection and direct polygon check at deterministic 64 cells plus deepest 8.
   sample=sorted(set(np.linspace(0,n-1,min(n,64),dtype=int).tolist()+np.argsort(exacth-pmin)[-min(n,8):].tolist()))
   bise=bisection(v[sample],p[sample],A[sample]);stageerr=float(abs(exacth[sample]-bise).max())
   # In near-dry zero-capacity case tiny volume tolerance leaves stage uncertain, use explicit mass residual.
   resid=float(np.max(abs(ev-v)/np.maximum(1.,v)));polyv=polya=0.
   for k in sample:
    q,a0=geom(exacth[k],p[k],A[k]);polyv=max(polyv,abs(q-ev[k])/max(1,A[k],abs(q)));polya=max(polya,abs(a0-ea[k])/A[k])
   assert resid<1e-8 and polyv<1e-10 and polya<1e-10
   # Curve interpolation capacity error at modeled stage remains a separately visible failure.
   vv,_=vec_va(h,p,A);ovv,_=vec_va(oh,p,A);err=float(abs(vv-v).sum())/max(1,float(v.sum()));olderr=float(abs(ovv-ov).sum())/max(1,float(ov.sum()))
   act=seq[m-1];mass=abs(v.sum()-float(act['storage_end_m3']))/max(1,float(v.sum()));assert mass<1e-12
   expected=float(qmat[ids,:].sum()+qmat[ids,:m].sum()) if ids else 0.;obs=float(v[ids].sum()) if ids else 0.;cm=abs(expected-obs)/max(1,expected);assert cm<1e-10
   closed.append(dict(group=g,connectivity=conn,month=m,closed_cells=len(ids),candidate_annual_and_cumulative_input_m3=expected,stored_m3=obs,relative_difference=cm,passed=True))
   wet.append(dict(group=g,connectivity=conn,month=m,modeled_storage_m3=float(v.sum()),curve16_modeled_vs_exact_at_stage_L1_relative=err,curve4_matched_prior_state_L1_relative=olderr,direct_exact_inverse_max_relative_volume_residual=resid,max_stage_difference_model_vs_exact_m=float(abs(h-exacth).max()),independent_bisection_max_stage_difference_m=stageerr,independent_polygon_volume_scaled_error=polyv,independent_polygon_area_scaled_error=polya,polygon_samples=len(sample),exact_candidate_wet_area_m2=float(ea.sum()),exact_candidate_1mm_wet_area_m2=float(ea1.sum()),max_exact_depth_below_inferred_min_m=float((exacth-pmin).max()),independent_storage_relative=mass,passed=True))
   # Diagnose actual saved top 5 depths per group/connection/month.
   top_new=np.argsort(exacth-pmin)[-min(n,5):][::-1].tolist();top_old=np.argsort(oh-pmin)[-min(n,5):][::-1].tolist()
   extreme=list(dict.fromkeys(top_new+top_old));oh_exact=direct_inverse(ov[extreme],p[extreme],A[extreme],oh[extreme])
   oldexact_map=dict(zip(extreme,oh_exact))
   for k in extreme:
    cid=int(nd[k]['cell_id']);ry,cx=divmod(cid,W);neighbors=[float(z[y,c%W]) for y in range(max(0,ry-1),min(H,ry+2)) for c in range(cx-1,cx+2) if land[y,c%W]]
    depth=float(exacth[k]-pmin[k]);relief=float(p[k,0]-pmin[k]);centerdepth=float(exacth[k]-p[k,0])
    deep.append(dict(group=g,connectivity=conn,month=m,cell_id=cid,index=int(k),raw_center_m=float(p[k,0]),candidate_min_m=float(pmin[k]),candidate_max_m=float(p[k].max()),nearby_raw_center_min_m=min(neighbors),nearby_raw_center_max_m=max(neighbors),raw_to_inferred_min_relief_m=relief,exact_stage_m=float(exacth[k]),model_stage_m=float(h[k]),numerical_inverse_delta_m=float(exacth[k]-h[k]),exact_depth_from_inferred_min_m=depth,exact_stage_above_raw_center_m=centerdepth,decomposition_error_m=abs(depth-relief-centerdepth),volume_m3=float(v[k]),exact_wet_area_m2=float(ea[k]),closed_component=k in idset,prior_R12_stage_m=float(oh[k]),prior_R12_volume_m3=float(ov[k]),prior_R12_exact_stage_m=float(oldexact_map[k]),prior_R12_exact_depth_m=float(oldexact_map[k]-pmin[k]),prior_R12_numerical_inverse_delta_m=float(oldexact_map[k]-oh[k]),ranked_R13_top5=k in top_new,ranked_R12_top5=k in top_old,actual_qualified=False))
  if conn=='D4':
   ww=[x for x in wet if x['group']==g and x['connectivity']=='D4']
   row.update(R13_model_exact_max_capacity_L1=max(x['curve16_modeled_vs_exact_at_stage_L1_relative'] for x in ww),R12_model_exact_max_capacity_L1=max(x['curve4_matched_prior_state_L1_relative'] for x in ww),R13_exact_max_1mm_area_m2=max(x['exact_candidate_1mm_wet_area_m2'] for x in ww),R13_exact_max_depth_m=max(x['max_exact_depth_below_inferred_min_m'] for x in ww))
 diag.append(row)
write('EXACT-INVERSE-WET-MONTHLY.tsv',wet);write('DEEPEST-CELLS.tsv',deep);write('CLOSED-COMPONENT-CHECKS.tsv',closed);dump('R12-R13-COMPARISON.json',diag);dump('SCENARIOS.json',case);dump('SOURCE-TO-SUPPLY.json',packets)
# Actual source denial and matched synthetic one-field-missing negative cases. No real source is admitted.
keys=['qualified climate','measured subcell geometry','verified wet hydraulic face','validated seasonal cycle','environmental reserve','rights','intake','treatment','delivery']
def admit(amount,fields):return amount if all(fields.get(k,False) for k in keys) else 0.
neg=[]
for k in keys:
 state={x:True for x in keys};state[k]=False;observed=admit(1,state);neg.append(dict(missing=k,synthetic_amount_m3=1,eligible_m3=observed,passed=observed==0))
assert all(x['passed'] for x in neg) and all(admit(x['boundary_candidate_m3'],{})==0 for x in packets)
dump('SOURCE-DENIAL-CONTROLS.json',dict(missing_field_negative=neg,actual_source_packets=len(packets),actual_denied=len(packets),actual_eligible_m3=0,synthetic_only=True))
# Candidate seasonal capacity; unchanged demand and no actual supply.
need=sorted([x for x in T(R/'parallel-r04/supply/periodic-country-monthly.tsv') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);caps=[];st=[]
for label,series in [('mid-D4-3h',sel('N03-LOCAL-UNION')),('mid-D8-3h',sel('N03-LOCAL-UNION',c='D8')),('profile-D4-6h',sel('N03-LOCAL-UNION',geom='profile',dt=6)),('mid-D4-6h',sel('N03-LOCAL-UNION',dt=6)),('mid-D4-6h-initial-stock',sel('N03-LOCAL-UNION',dt=6,init='R10_stock_candidate'))]:
 q=ar(series,'boundary_m3')
 for f in (.3,.75,1.):
  qq=q*f;net=dem-qq;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
  caps.append(dict(case=label,capture_fraction=f,annual_candidate_m3=float(qq.sum()),demand_m3=float(dem.sum()),annual_gap_lower_m3=gap,cyclic_capacity_m3=cyc,actual_eligible_m3=0))
  for C in (0.,2166756667.021267):
   s=0.
   for y in range(1,4):
    for m in range(12):
     init=s;av=init+qq[m];served=min(dem[m],av);spill=max(0,av-served-C);s=av-served-spill;res=s-init-qq[m]+served+spill
     assert 0<=s<=C+max(1,C)*1e-14 and abs(res)<max(1,av)*1e-12
     st.append(dict(case=label,capture_fraction=f,capacity_m3=C,year=y,month=m+1,input_m3=float(qq[m]),initial_m3=float(init),end_m3=float(s),demand_m3=float(dem[m]),shortage_m3=float(dem[m]-served),spill_m3=float(spill),mass_residual_m3=float(res),actual_eligible_m3=0))
dump('N03-CAPACITY-SENSITIVITY.json',caps);write('seasonal-storage.tsv',st)
pair=J(D/'DIRECT-PAIR-ODE.json');summary=dict(track='B',status='diagnostic 16-section cached subcell curves and independent exact inverse; no qualified supply',prior='c62588dd8f715f2cead1738b47d4ffbcceee6361',fine_cells=sum(x['fine_cells'] for x in ga),geometry_samples=sum(x['geometry_samples'] for x in ga),geometry_improved_groups=sum(x['max_scaled_error16']<x['max_scaled_error4'] for x in ga),hydraulic_controls_passed=sum(x['passed'] for x in hc),hydraulic_controls=len(hc),exact_inverse_controls_passed=sum(x['passed'] for x in control),exact_inverse_controls=len(control),direct_pair_curve4_L1_m3=pair['rows'][1]['L1_volume_diff_vs_direct_m3'],direct_pair_curve16_L1_m3=pair['rows'][2]['L1_volume_diff_vs_direct_m3'],route_months=len(r),cached_regression_groups=sum(x['cached_curve4_regression_relative']<1e-12 for x in diag),cache_monthly_checks=sum(int(x['cache_monthly_checks']) for x in r),max_cache_stage_difference=max(float(x['cache_max_stage_difference_m']) for x in r),cache_on_off_exact=J(D/'CACHE-BENCHMARK.json')['matched_output_exact'],max_route_mass_relative=max(abs(float(x['residual_m3']))/max(1,float(x['input_m3'])+float(x['storage_begin_m3'])) for x in r),max_step_mass_relative=max(float(x['max_step_relative_residual']) for x in r),wet_months=len(wet),wet_polygon_samples=sum(x['polygon_samples'] for x in wet),exact_inverse_max_relative_residual=max(x['direct_exact_inverse_max_relative_volume_residual'] for x in wet),independent_max_stage_difference_m=max(x['independent_bisection_max_stage_difference_m'] for x in wet),max_polygon_volume_scaled_error=max(x['independent_polygon_volume_scaled_error'] for x in wet),max_polygon_area_scaled_error=max(x['independent_polygon_area_scaled_error'] for x in wet),curve16_max_model_capacity_error=max(x['curve16_modeled_vs_exact_at_stage_L1_relative'] for x in wet),curve4_prior_max_capacity_error=max(x['curve4_matched_prior_state_L1_relative'] for x in wet),closed_checks=len(closed),closed_positive_volume_checks=sum(x['candidate_annual_and_cumulative_input_m3']>0 for x in closed),max_closed_relative=max(x['relative_difference'] for x in closed),deep_cells_rows=len(deep),seasonal_rows=len(st),source_negative_controls=len(neg),source_packets=len(packets),qualified_sources=0,actual_eligible_m3=0,F06_qualified=False,production_authorization=False,new_skill_recognized=0)
dump('TRACK-SUMMARY.json',summary)
fig,axes=plt.subplots(2,3,figsize=(13,8),layout='constrained')
for g,ax in zip(groups,axes.flat):
 ax.plot(range(1,13),ar(prior(g),'boundary_m3')/1e6,'--',label='R12 curve4');ax.plot(range(1,13),ar(sel(g),'boundary_m3')/1e6,label='R13 curve16');ax.plot(range(1,13),ar(sel(g,dt=6),'boundary_m3')/1e6,':',label='R13 mid 6h');ax.plot(range(1,13),ar(sel(g,geom='profile',dt=6),'boundary_m3')/1e6,'-.',label='R13 profile 6h')
 ax2=ax.twinx();ax2.plot(range(1,13),[q['exact_candidate_1mm_wet_area_m2']/1e6 for q in wet if q['group']==g and q['connectivity']=='D4'],color='gray',alpha=.6);ax2.set_ylabel('Exact candidate wet ≥1mm km²')
 ax.set(title=g,xlabel='Month',ylabel='Boundary million m³');ax.grid(alpha=.18)
axes.flat[-1].axis('off');axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(),loc='center');fig.suptitle('R13-B — curve refinement, exact inverse diagnostic and face profile sensitivity');fig.savefig(D/'r13-water.png',dpi=140)
