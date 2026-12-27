"""W138 transport-generated P/E/runoff to same W121 Hstrict terminal / territory."""
import numpy as np,csv,json,hashlib,sys
from pathlib import Path
P=Path('w138-hydro');DEST=Path(sys.argv[2]) if len(sys.argv)>2 else P;DEST.mkdir(exist_ok=True,parents=True);S=Path('w134-hydro');p=Path('w121-recovered/terrain-base');N=4500000;area=4*np.pi*1250**2/N
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prev=json.load(open(S/'validation.json'))
def grid(k,t):
 f=p/('Hstrict-'+k+'.bin');assert sha(f)==prev['routing_sha256'][k];return np.fromfile(f,t)
land=grid('land','u1').astype(bool);nxt=grid('next','<i4');rank=grid('rank','<i4');out=grid('out','<i4')
atlas=Path('w121-recovered/ecology-source/territorial-allocation-candidate.npz');assert sha(atlas)==prev['atlas_sha256'];at=np.load(atlas);owner=at['territorial_index_candidate'].ravel().astype(int)
det=(at['allocation_status'].ravel()==6)&land;owner[det]=0
ids=np.flatnonzero(land);edges=ids[nxt[ids]>=0];term=ids[nxt[ids]<0];order=ids[np.argsort(rank[ids])[::-1]];ci=(ids//3000//5)*600+(ids%3000//5)
assert len(ids)==1664541 and det.sum()==697 and sum(np.count_nonzero(owner==k) for k in range(175,180))==4043
assert np.all(land[nxt[edges]]) and np.all(rank[edges]>rank[nxt[edges]]) and np.all(out[edges]==out[nxt[edges]])
npz=Path(sys.argv[1]) if len(sys.argv)>1 else P/'moist-transport-land-arrays.npz';x=np.load(npz);lf=x['land_fraction'].ravel()
assert np.array_equal(land.reshape(300,5,600,5).mean((1,3)).ravel(),lf)
size=owner.max()+1;cross=edges[owner[edges]!=owner[nxt[edges]]];labels,inv=np.unique(out[ids],return_inverse=True);tinv=np.searchsorted(labels,out[term])
def agg(v,keys):return np.array([np.bincount(keys,weights=v[:,s],minlength=size) for s in range(4)]).T
pop={int(q['stable_grid_index']):q for q in csv.DictReader(open('w132-country/country-177-water-demand-and-conditions.csv'))};assert len(pop)==177
w137=Path('w137-hydro/country-seasonal-snowcoupling.csv'); baseline={(q['country_id'],q['season']):q for q in csv.DictReader(open(w137)) if q['scenario']=='T_phase_and_melt_14d'}
cases=[k[:-len('_land_P')] for k in x.files if k.endswith('_land_P')]; cases=[k for k in cases if k==sys.argv[3]] if len(sys.argv)>3 else cases; print('cases',cases,flush=True)
rows=[];full=[];review={}
for name in cases:
 F={k:x[name+'_'+k].reshape(4,-1).T for k in ['land_P','land_E','runoff','net_storage','snowfall','melt']}
 assert np.allclose(F['land_P']-F['land_E']-F['runoff'],F['net_storage'],atol=1e-7)
 def fine(k):return F[k][ci]/lf[ci,None]*area*1000
 v=fine('runoff');flow=np.zeros((N,4));flow[ids]=v
 for i in order:
  j=nxt[i]
  if j>=0:flow[j]+=flow[i]
 for s in range(4):
  q1=np.bincount(inv,weights=v[:,s],minlength=len(labels));q2=np.bincount(tinv,weights=flow[term,s],minlength=len(labels))
  assert np.allclose(q1,q2,rtol=1e-11,atol=.005)
 G={k+'_m3':agg(fine(k),owner[ids]) for k in ['land_P','land_E','net_storage','snowfall','melt']}
 G['generated_m3']=agg(v,owner[ids]);G['imports_gross_m3']=agg(flow[cross],owner[nxt[cross]]);G['exports_gross_m3']=agg(flow[cross],owner[cross])
 for col,mask in [('sea_terminal_m3',out[term]<=N),('inland_terminal_m3',out[term]>N)]:
  t=term[mask];G[col]=agg(flow[t],owner[t])
 rr=G['generated_m3']+G['imports_gross_m3']-G['exports_gross_m3']-G['sea_terminal_m3']-G['inland_terminal_m3'];assert np.max(np.abs(rr))<.1
 review[name]=dict(max_owner_route_residual_m3=float(np.max(np.abs(rr))),global_m3={k:v.sum(0).tolist() for k,v in G.items()})
 for k in np.unique(owner[ids]):
  for s in range(4):full.append(dict(grid_index=int(k),scenario=name,season=s,**{n:float(v[k,s]) for n,v in G.items()},route_residual_m3=float(rr[k,s])))
 for k,c in pop.items():
  for s,season in enumerate(['N_spring','N_summer','N_autumn','N_winter']):
   row=dict(country_id=c['country_id'],scenario=name,season=season,**{n:float(v[k,s]) for n,v in G.items()})
   if name=='W137_baseline':
    prior=baseline[(c['country_id'],season)]
    for col in ['land_P_m3','land_E_m3','generated_m3','net_storage_m3','imports_gross_m3','exports_gross_m3']:assert abs(row[col]-float(prior[col]))<.01,(col,row['country_id'])
   net=float(c['water_net_required_L_day'])/1000
   for label,days in [('14d',14),('91_25d',91.25)]:
    d=net*days/.75;row['gross_demand_'+label+'_m3']=d;row['minimum_other_source_'+label+'_m3']=max(0,d-row['generated_m3'])
   row['actual_capacity_m3']=None;rows.append(row)
 print(name,review[name]['max_owner_route_residual_m3'],flush=True)
def write(f,rr):
 with (DEST/f).open('w') as ff:
  w=csv.DictWriter(ff,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
write('country-seasonal-moisture.csv',rows);write('all-owner-closure.csv',full)
summary=[]
for k in range(175,180):
 cid=pop[k]['country_id'];ar=np.count_nonzero(owner==k)*area
 for name in cases:
  q=[r for r in rows if r['country_id']==cid and r['scenario']==name];v={n:sum(z[n] for z in q) for n in ['land_P_m3','land_E_m3','generated_m3','net_storage_m3','imports_gross_m3','exports_gross_m3']}
  summary.append(dict(country_id=cid,scenario=name,area_km2=ar,**{n.replace('_m3','_mm'):vv/ar/1000 for n,vv in v.items()},annual_other_source_14d_m3=max(0,sum(z['gross_demand_14d_m3'] for z in q)-v['generated_m3']),annual_other_source_91_25d_m3=max(0,sum(z['gross_demand_91_25d_m3'] for z in q)-v['generated_m3']),actual_capacity_m3=None))
write('five-country-moisture.csv',summary)
(DEST/'route-validation.json').write_text(json.dumps(dict(source_sha256=sha(npz),w137_baseline_csv_sha256=sha(w137),routing_sha256=prev['routing_sha256'],atlas_sha256=sha(atlas),detached_unassigned=697,land_count=len(ids),cases=review,actual_supply=None),indent=2))
