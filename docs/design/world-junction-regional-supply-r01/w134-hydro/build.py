"""WORLD134: old gridded W109/L forcing over recovered Hstrict. Run from scratch root."""
import numpy as np, json, hashlib, csv, subprocess
from pathlib import Path
P=Path('w134-hydro'); p=Path('w121-recovered/terrain-base'); base='45781b1303f221d1689632aa636aaeecbb51374d'
git=Path('livs-geo-cache')
root='docs/design/world-integrated-natural-r01/water'
raw=P/'source/seasonal-water.npz'
sha=lambda a:hashlib.sha256(Path(a).read_bytes()).hexdigest()
if not raw.exists():
 raw.parent.mkdir(exist_ok=True)
 with raw.open('wb') as f:
  for i in range(3): subprocess.run(['git','-C',str(git),'show',f'{base}:{root}/chunks/seasonal-water.npz.part{i:03}'],stdout=f,check=True)
manifest=json.loads(subprocess.check_output(['git','-C',str(git),'show',f'{base}:{root}/binary-manifest.json']))
assert sha(raw)==manifest['records'][0]['sha256']
x=np.load(raw)
for k,meta in manifest['records'][0]['arrays'].items():
 assert hashlib.sha256(x[k].tobytes()).hexdigest()==meta['decoded_sha256'],k
N=4500000
area=4*np.pi*1250**2/N
def grid(k,t): return np.fromfile(p/('Hstrict-'+k+'.bin'),t)
land=grid('land','u1').astype(bool); nxt=grid('next','<i4'); rank=grid('rank','<i4'); out=grid('out','<i4')
atlas=Path('w121-recovered/ecology-source/territorial-allocation-candidate.npz')
at=np.load(atlas); owner=at['territorial_index_candidate'].ravel().astype(np.int32)
detached=(at['allocation_status'].ravel()==6)&land
owner[detached]=0
ids=np.flatnonzero(land); edges=ids[nxt[ids]>=0]; terminals=ids[nxt[ids]<0]
assert np.all(land[nxt[edges]]) and np.all(rank[edges]>rank[nxt[edges]]) and np.all(out[edges]==out[nxt[edges]])
assert detached.sum()==697 and sum(np.count_nonzero(owner==i) for i in range(175,180))==4043
assert np.array_equal(land.reshape(300,5,600,5).mean((1,3)),x['land_fraction'])
ci=(ids//3000//5)*600+(ids%3000//5); den=x['land_fraction'].ravel()[ci]
# coarse column mm divided by land fraction; 1 mm over one square km = 1,000 m³
fine={k:x[k].reshape(4,-1)[:,ci]/den*area*1000 for k in ['land_P','land_E','runoff','net_storage']}
for k,v in fine.items(): assert np.allclose(v.sum(1),x[k].sum((1,2))*25*area*1000,rtol=1e-11)
assert np.allclose(fine['land_P']-fine['land_E']-fine['runoff'],fine['net_storage'],atol=1e-5)
ordered=ids[np.argsort(rank[ids])[::-1]]; flow=np.zeros((N,4));flow[ids]=fine['runoff'].T
for i in ordered:
 j=nxt[i]
 if j>=0: flow[j]+=flow[i]
# Basin independent source total aggregated by Hstrict terminal label.
labels,inv=np.unique(out[ids],return_inverse=True)
term_inv=np.searchsorted(labels,out[terminals])
for s in range(4):
 direct=np.bincount(inv,weights=fine['runoff'][s],minlength=len(labels))
 routed=np.bincount(term_inv,weights=flow[terminals,s],minlength=len(labels))
 assert np.allclose(direct,routed,rtol=1e-11,atol=.005)
cross=edges[owner[edges]!=owner[nxt[edges]]]
size=owner.max()+1
ledger={}
def sums(cells,values,keys):
 return np.array([np.bincount(keys,weights=values[:,s],minlength=size) for s in range(4)]).T
ledger['generated_m3']=sums(ids,fine['runoff'].T,owner[ids])
ledger['imports_gross_m3']=sums(cross,flow[cross],owner[nxt[cross]])
ledger['exports_gross_m3']=sums(cross,flow[cross],owner[cross])
for label,mask in [('sea_terminal_m3',out[terminals]<=N),('inland_terminal_m3',out[terminals]>N)]:
 t=terminals[mask];ledger[label]=sums(t,flow[t],owner[t])
for k,col in [('land_P','land_precip_m3'),('land_E','land_evap_m3'),('net_storage','land_storage_delta_m3')]:
 ledger[col]=sums(ids,fine[k].T,owner[ids])
res=ledger['generated_m3']+ledger['imports_gross_m3']-ledger['exports_gross_m3']-ledger['sea_terminal_m3']-ledger['inland_terminal_m3']
assert np.max(np.abs(res))<.1, np.max(np.abs(res))
population={int(q['stable_grid_index']):q for q in csv.DictReader(open('w132-country/country-177-water-demand-and-conditions.csv'))}
old={q['id']:q for q in json.load(open('w133-water/source/water-review.json'))['five_regions']}
rows=[]
for k,c in population.items():
 if k>=size:continue
 # official IDs only; others still included in complete closure CSV below
 for s,name in enumerate(['N_spring','N_summer','N_autumn','N_winter']):
  row=dict(country_id=c['country_id'],grid_index=k,livs_name=c['livs_name'],season=name)
  row.update({key:round(float(v[k,s]),6) for key,v in ledger.items()})
  row['old_C_generated_m3']=round(old[k]['seasonal_generation_km3']['runoff'][s]*1e9,6) if k in old else ''
  row['residual_m3']=round(float(res[k,s]),6)
  net=float(c['water_net_required_L_day'])/1000
  row['gross_demand_14d_m3']=net*14/.75
  row['gross_demand_91_25d_m3']=net*91.25/.75
  # zero actual capacity, optimistic 100% domestic generation capture, no additional water from cross-border claims
  for days in ['14d','91_25d']:
   row['minimum_other_source_'+days+'_m3']=max(0,row['gross_demand_'+days+'_m3']-row['generated_m3'])
  rows.append(row)
def write(path,rows):
 with path.open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
write(P/'country-seasonal-water.csv',rows)
write(P/'all-grid-owner-closure.csv',[dict(grid_index=k,season=s,**{name:float(val[k,s]) for name,val in ledger.items()},residual_m3=float(res[k,s])) for k in np.unique(owner[ids]) for s in range(4)])
# 14-day outage without production; required net water at demand only, gross if losses apply.
write(P/'five-country-outage.csv',[dict(country_id=population[k]['country_id'],net_demand_14d_m3=float(population[k]['water_net_required_L_day'])*14/1000,gross_demand_14d_loss25_m3=float(population[k]['water_net_required_L_day'])*14/750,confirmed_storage_m3='',actual_capacity_m3='') for k in range(175,180)])
# input fingerprints, fixed commit source paths
records=[]
for i in range(3):
 path=f'{root}/chunks/seasonal-water.npz.part{i:03}'
 records.append(dict(repo=path,git_blob=subprocess.check_output(['git','-C',str(git),'rev-parse',f'{base}:{path}']).decode().strip()))
verification=dict(base=base,forcing='W109 preferred L historical forcing; not C nor new atmosphere',source_sha256=sha(raw),source_chunks=records,atlas_sha256=sha(atlas),routing_sha256={k:sha(p/('Hstrict-'+k+'.bin')) for k in ['land','next','rank','out','acc','z']},land_cells=len(ids),edges=len(edges),terminals=len(terminals),detached_unassigned_cells=int(detached.sum()),new_five_cells=4043,global_balance_m3={k:v.sum(0).tolist() for k,v in ledger.items()},max_country_bucket_residual_m3=float(np.max(np.abs(res))),checks=['SHA / decoded SHA all arrays','same land fractions','strict descending rank','all edges land-to-land and preserve terminal label','coarse to fine conservation','P-E-runoff = delta storage','independent basin totals equal routed terminals','per grid owner continuity includes unassigned detached','new five exact areas'],actual_storage_capacity=None,actual_supply=None)
old_hashes=json.load(open('w133-water/source-manifest.json'))['W121_replayed_Hstrict_sha256']
assert all(verification['routing_sha256'][k]==v for k,v in old_hashes.items())
verification['checks'].append('W133 W121 stored routing hashes exactly match all five declared arrays')
(P/'validation.json').write_text(json.dumps(verification,indent=2))
print(json.dumps({k:verification[k] for k in ['land_cells','edges','terminals','max_country_bucket_residual_m3','global_balance_m3']},indent=2))
