"""W135 actual historical seasonal field and explicitly hypothetical perturbations.
Run from scratch root with W121 / W134 preserved artifacts."""
import csv,json,hashlib,subprocess
from pathlib import Path
import numpy as np
P=Path('w135-hydro'); S=Path('w134-hydro'); p=Path('w121-recovered/terrain-base')
N=4500000; area=4*np.pi*1250**2/N
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=S/'source/seasonal-water.npz'; x=np.load(source); prev=json.load(open(S/'validation.json'))
assert sha(source)==prev['source_sha256']
def grid(k,t): 
 a=p/('Hstrict-'+k+'.bin'); assert sha(a)==prev['routing_sha256'][k]; return np.fromfile(a,t)
land=grid('land','u1').astype(bool); nxt=grid('next','<i4');rank=grid('rank','<i4');out=grid('out','<i4')
atlas=Path('w121-recovered/ecology-source/territorial-allocation-candidate.npz');assert sha(atlas)==prev['atlas_sha256']
at=np.load(atlas);owner=at['territorial_index_candidate'].ravel().astype(np.int32)
detached=(at['allocation_status'].ravel()==6)&land;owner[detached]=0
ids=np.flatnonzero(land); edges=ids[nxt[ids]>=0];termin=ids[nxt[ids]<0];order=ids[np.argsort(rank[ids])[::-1]]
assert len(ids)==1664541 and detached.sum()==697 and sum(np.count_nonzero(owner==k) for k in range(175,180))==4043
assert np.all(land[nxt[edges]]) and np.all(rank[edges]>rank[nxt[edges]]) and np.all(out[edges]==out[nxt[edges]])
assert np.array_equal(land.reshape(300,5,600,5).mean((1,3)),x['land_fraction'])
ci=(ids//3000//5)*600+(ids%3000//5);den=x['land_fraction'].ravel()[ci]
def fine(k):return x[k].reshape(4,-1)[:,ci].T/den[:,None]*area*1000
r=fine('runoff'); pe=fine('land_P')-fine('land_E')
assert np.allclose(pe-r,fine('net_storage'),atol=1e-5)
# Reachability masks are purely topological, using same rank/order.
# A source cell is masked if its Hstrict downstream path ever touches P145 or P147.
local=np.isin(owner,[177,179]); upstream=local.copy()
for i in order[::-1]:
 j=nxt[i]
 if j>=0 and upstream[j]:upstream[i]=True
assert np.all(upstream[local]) and np.all(upstream[edges]==(local[edges]|upstream[nxt[edges]]))
size=owner.max()+1
cross=edges[owner[edges]!=owner[nxt[edges]]];labels,inv=np.unique(out[ids],return_inverse=True)
term_inv=np.searchsorted(labels,out[termin])
def agg(vals,keys):
 return np.array([np.bincount(keys,weights=vals[:,s],minlength=size) for s in range(4)]).T
pop={int(q['stable_grid_index']):q for q in csv.DictReader(open('w132-country/country-177-water-demand-and-conditions.csv'))}
assert len(pop)==177
prior={(q['country_id'],q['season']):float(q['generated_m3']) for q in csv.DictReader(open(S/'country-seasonal-water.csv'))}
w112_path=P/'source/W112-climate-comparison.npz'
w112_commit='6f4ca5f0856b9aecc6c367f8e7c54584ddeea9a0'
w112_repo='docs/design/world-layered-atmosphere-r01/climate/comparison/climate-comparison.npz'
if not w112_path.exists():
 w112_path.parent.mkdir(exist_ok=True)
 with w112_path.open('wb') as f:subprocess.run(['git','-C','livs-geo-cache','show',f'{w112_commit}:{w112_repo}'],stdout=f,check=True)
assert sha(w112_path)=='ac93f5606cf8d331bd840d2ebc5939f0be534a2af6887e0cd53856571b553929'
assert subprocess.check_output(['git','hash-object',str(w112_path)]).decode().strip()=='c3443cf4581c73519965d232a53f7bfda5b4e1e0'
w112=np.load(w112_path); assert list(w112['case'])==['D','G','GL']
patch=w112['rows'].astype(np.int64)*3000+w112['cols'].astype(np.int64)
assert len(np.unique(patch))==31755 and np.all(land[patch])
patch_idx=np.searchsorted(ids,patch);assert np.all(ids[patch_idx]==patch)
rain=w112['precip_mm_model_season_native_coarse'];assert np.all(np.isfinite(rain)) and (rain>0).all()
ratio=(rain[2]/rain[0]).T
assert np.count_nonzero(np.isin(owner[patch],np.arange(175,180)))==4043
rows=[]; full=[]; report={}
for scenario in ['L_recovered_baseline','all_seasons_dry_50','all_seasons_wet_125','P145_P147_local_summer_autumn_dry50','P145_P147_upstream_summer_autumn_dry50','W112_GL_over_D_precip_proxy_raw','W112_GL_over_D_precip_proxy_bounded']:
 v=r.copy()
 if scenario=='all_seasons_dry_50':v*=.5
 elif scenario=='all_seasons_wet_125':v*=1.25
 elif 'local_summer' in scenario:v[local[ids],1:3]*=.5
 elif 'upstream_summer' in scenario:v[upstream[ids],1:3]*=.5
 elif scenario.endswith('proxy_raw'):v[patch_idx]*=ratio
 elif scenario.endswith('proxy_bounded'):v[patch_idx]*=np.clip(ratio,.25,4.)
 delta=pe-v
 assert (v>=0).all() and np.allclose(v+delta,pe,atol=1e-4)
 flow=np.zeros((N,4));flow[ids]=v
 for i in order:
  j=nxt[i]
  if j>=0:flow[j]+=flow[i]
 for s in range(4):
  direct=np.bincount(inv,weights=v[:,s],minlength=len(labels)); routed=np.bincount(term_inv,weights=flow[termin,s],minlength=len(labels))
  assert np.allclose(direct,routed,rtol=1e-11,atol=.005)
 L={'generated_m3':agg(v,owner[ids]),'imports_gross_m3':agg(flow[cross],owner[nxt[cross]]),'exports_gross_m3':agg(flow[cross],owner[cross]),'conditional_land_storage_delta_m3':agg(delta,owner[ids])}
 for name,mask in [('sea_terminal_m3',out[termin]<=N),('inland_terminal_m3',out[termin]>N)]:
  t=termin[mask];L[name]=agg(flow[t],owner[t])
 res=L['generated_m3']+L['imports_gross_m3']-L['exports_gross_m3']-L['sea_terminal_m3']-L['inland_terminal_m3']
 assert np.max(np.abs(res))<.1
 report[scenario]={'global_m3':{k:z.sum(0).tolist() for k,z in L.items()},'owner_max_residual_m3':float(np.max(np.abs(res))),'altered_land_cells':int(np.any(v!=r,axis=1).sum()),'altered_season_cell_count':int(np.count_nonzero(v!=r))}
 for k in np.unique(owner[ids]):
  for s in range(4):full.append(dict(grid_index=int(k),scenario=scenario,season=s,**{n:float(z[k,s]) for n,z in L.items()},residual_m3=float(res[k,s])))
 for k,c in pop.items():
  for s,name in enumerate(['N_spring','N_summer','N_autumn','N_winter']):
   q=dict(country_id=c['country_id'],grid_index=k,livs_name=c['livs_name'],scenario=scenario,season=name,**{n:float(z[k,s]) for n,z in L.items()})
   if scenario=='L_recovered_baseline':assert abs(q['generated_m3']-prior[(q['country_id'],name)])<.01
   net=float(c['water_net_required_L_day'])/1000
   for days,d in [('14d',14),('91_25d',91.25)]:
    gross=net*d/.75;q['gross_demand_'+days+'_m3']=gross;q['minimum_other_source_'+days+'_m3']=max(0,gross-q['generated_m3'])
    q['optimistic_domestic_coverage_'+days]=min(1,q['generated_m3']/gross) if gross else None
   q['actual_capacity_m3']=None;rows.append(q)
 print(scenario,report[scenario]['owner_max_residual_m3'],flush=True)
def write(name,rows):
 with (P/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
write('country-seasonal-water-sensitivity.csv',rows)
write('country-seasonal-water-sensitivity-five.csv',rows[:5*177*4])
assert sha(P/'country-seasonal-water-sensitivity-five.csv')=='9b0a0dd39cb5694aeaf2ccb4dca08286633917da650c53b9d118dec24691ce3e'
write('all-owner-closure.csv',full)
summary=[]
for code in [f'P{i}' for i in range(143,148)]:
 for sc in report:
  qq=[q for q in rows if q['country_id']==code and q['scenario']==sc];g=np.array([q['generated_m3'] for q in qq])
  for days in ['14d','91_25d']:
   d=np.array([q['gross_demand_'+days+'_m3'] for q in qq]);net=g-d; dd=np.tile(net,2)
   storage=max(0,max(-sum(dd[i:i+j]) for i in range(4) for j in range(1,5))) if net.sum()>=0 else None
   summary.append(dict(country_id=code,scenario=sc,time_mapping=days,annual_generated_m3=g.sum(),annual_gross_demand_m3=d.sum(),annual_other_source_min_m3=max(0,d.sum()-g.sum()),no_storage_other_source_sum_m3=np.maximum(d-g,0).sum(),ideal_cyclic_storage_m3=storage,gross_boundary_inflow_m3=sum(q['imports_gross_m3'] for q in qq),gross_boundary_outflow_m3=sum(q['exports_gross_m3'] for q in qq),actual_capacity_m3=None))
write('five-country-annual-sensitivity.csv',summary)
(P/'validation.json').write_text(json.dumps(dict(source_sha256=sha(source),routing_sha256=prev['routing_sha256'],atlas_sha256=sha(atlas),prior_W134_validation_sha256=sha(S/'validation.json'),baseline_w134_country_csv_sha256=sha(S/'country-seasonal-water.csv'),land_count=len(ids),detached_unassigned=int(detached.sum()),new_five_cells=4043,upstream_mask_land_cells=int(upstream[ids].sum()),local_mask_land_cells=int(local[ids].sum()),upstream_nonlocal_land_cells=int((upstream&~local).sum()),w112_precip_proxy=dict(commit=w112_commit,repo=w112_repo,sha256=sha(w112_path),git_blob='c3443cf4581c73519965d232a53f7bfda5b4e1e0',patch_land_cells=len(patch),new_five_cells=4043,ratio_quantiles=np.percentile(ratio,[0,1,10,50,90,99,100]).tolist(),bounded_ratio_clip_count=int(np.count_nonzero((ratio<.25)|(ratio>4.))),scope='precipitation ratio only; not actual runoff, ET, seasonal climate forcing or W129 coupling'),global_scenarios=report,actual_capacity=None,actual_climate_coupling=False),indent=2))
