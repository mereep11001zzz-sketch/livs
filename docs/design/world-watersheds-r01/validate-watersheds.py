#!/usr/bin/env python3
"""Independent saved-array check; run after build-watersheds.py."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent
r=json.loads((P/'watershed-review.json').read_text());s=np.load(P.parent/'world-elevation-r01/elevation-candidate.npz');n=np.load(P/'watershed-candidate.npz')
l=s['landmask'];o=s['oceanmask'];lake=~(l|o);H,W=l.shape;N=l.size
assert hashlib.sha256(s['height_m'].tobytes()).hexdigest()==r['elevation_grid_sha256']
to=n['next_cell'].ravel();out=n['outlet_id'].ravel();acc=n['accum_cells'].ravel();fill=n['diagnostic_spill_m'].ravel();land=l.ravel()
idx=np.flatnonzero(land&(to>=0));dest=to[idx];y,x=np.divmod(idx,W);dy,dx=np.divmod(dest,W);ddx=(dx-x+W//2)%W-W//2;ddy=dy-y
assert ((np.abs(ddx)<=1)&(np.abs(ddy)<=1)&((ddx!=0)|(ddy!=0))).all() and land[dest].all()
diag=(ddx!=0)&(ddy!=0);assert l[y[diag],dx[diag]].all() and l[dy[diag],x[diag]].all()
assert (fill[dest]<=fill[idx]).all() and (out[dest]==out[idx]).all() and (acc[dest]>acc[idx]).all()
assert (out[land]>0).all()
roots=np.flatnonzero(land&(to<0));assert acc[roots].sum()==land.sum()
adj=np.roll(o,1,1)|np.roll(o,-1,1);adj[1:]|=o[:-1];adj[:-1]|=o[1:]
sea=roots[out[roots]<=N];assert adj.ravel()[sea].all() and (out[sea]==sea+1).all()
lab,k=ndimage.label(lake);p=np.arange(k+1)
def root(x):
 while x!=p[x]:p[x]=p[p[x]];x=p[x]
 return x
for a,b in zip(lab[:,0],lab[:,-1]):
 if a and b:p[root(a)]=root(b)
lab=np.array([root(i) for i in range(k+1)])[lab]
inland=roots[out[roots]>N]
for i in inland:
 y,x=divmod(int(i),W)
 v=[lab[y,(x-1)%W],lab[y,(x+1)%W]]+([lab[y-1,x]] if y else [])+([lab[y+1,x]] if y+1<H else [])
 assert out[i]-N in v
terms=[]
for c in r['G01_south_candidates'][:3]:
 lo,la=c['head_lon_lat'];i=int((1-np.sin(np.radians(la)))*H/2)*W+int((lo+180)*W/360)
 steps=0
 while to[i]>=0:i=to[i];steps+=1;assert steps<N
 assert i+1==c['outlet_id'] and adj.ravel()[i];terms.append(int(i+1))
assert len(set(terms))==3
print(json.dumps({'edges_checked':len(idx),'diagonals_checked':int(diag.sum()),'ocean_roots_checked':len(sea),'inland_roots_checked':len(inland),'invalid_edges':0,'terminal_accum_cells':int(acc[roots].sum()),'G01_distinct_outlets':terms}))

# NoData never becomes an elevation or a destination, and two water components remain distinct.
assert (s['height_m'][lake]==-32768).all() and (fill[~land]==-1).all() and (out[~land]==0).all()
ids=[]
for lo,la in [(-71.82,68.8544),(28.86,44.8026)]:
 y=int((1-np.sin(np.radians(la)))*H/2);x=int((lo+180)*W/360)%W
 cid=int(lab[y,x]);assert cid>0 and lake[y,x];ids.append((cid,int(np.count_nonzero(lab==cid))))
assert ids[0][0]!=ids[1][0] and [c[1] for c in ids]==[3741,1399]
latitude=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
slopes=[]
for phi,expected in [(62.47,'E'),(32,'N')]:
 y=int(np.argmin(np.abs(latitude-phi)))
 d_n=1250*abs(np.radians(latitude[y-1]-latitude[y]))
 d_e=2500*np.arcsin(np.cos(np.radians(latitude[y]))*np.sin(np.pi/W))
 chosen='N' if 20/d_n>15/d_e else 'E';assert chosen==expected
 slopes.append({'latitude_deg':float(latitude[y]),'N_km':float(d_n),'E_km':float(d_e),'N_m_per_km':float(20/d_n),'E_m_per_km':float(15/d_e),'chosen':chosen})
print(json.dumps({'separate_water_components':ids,'synthetic_slope_cases':slopes,'nodata_excluded':True}))
