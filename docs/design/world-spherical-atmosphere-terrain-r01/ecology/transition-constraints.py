#!/usr/bin/env python3
"""Pre-declare terrain transition constraints around frozen roads. No new height-driven site selection."""
import pathlib,sys,json,hashlib,numpy as np
from scipy import ndimage
D,F,K,Q,O=map(pathlib.Path,sys.argv[1:]);O.mkdir(exist_ok=True,parents=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=np.fromfile(D/'D-z.bin','<i2').reshape(1500,3000);f=np.fromfile(F/'F-z.bin','<i2').reshape(1500,3000);k=np.fromfile(K/'K2-z.bin','<i2').reshape(1500,3000);land=np.fromfile(D/'D-land.bin','u1').reshape(1500,3000).astype(bool)
q=np.load(Q);a,b=q['cell_a'],q['cell_b'];nod=np.zeros(d.size,bool);nod[np.r_[a,b]]=True;nod=nod.reshape(d.shape);near=ndimage.maximum_filter(nod.astype(np.uint8),size=7,mode=('nearest','wrap')).astype(bool)&land
# The same fixed 7×7 surrounding neighborhood as WORLD117. Both endpoints valid native land;
# orthogonal corner cells valid for diagonal edges; edge touches (either endpoint) neighborhood.
lat=np.arcsin(1-2*(np.arange(1500)+.5)/1500);data=[];reports=[]
for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
 l2=np.roll(land,(-dr,-dc),(0,1));sel=land&l2&(near|np.roll(near,(-dr,-dc),(0,1)))
 if dr:sel[-1]=False
 if dr and dc:sel &= np.roll(land,-dr,0)&np.roll(land,-dc,1)
 r,c=np.where(sel);r2=r+dr;c2=(c+dc)%3000
 ds=2500000*np.arcsin(np.clip(np.sqrt(np.sin((lat[r2]-lat[r])/2)**2+np.cos(lat[r])*np.cos(lat[r2])*np.sin(dc*np.pi/3000)**2),0,1))
 dv=np.abs(d[r,c].astype('i4')-d[r2,c2]);fv=np.abs(f[r,c].astype('i4')-f[r2,c2]);kv=np.abs(k[r,c].astype('i4')-k[r2,c2]);globalcap=np.maximum(dv,np.floor(.25*ds+1e-9).astype('i4'))
 cap=np.minimum(globalcap,np.maximum(dv,fv));assert np.all(dv<=cap) and np.all(fv<=globalcap)
 aa=r*3000+c;bb=r2*3000+c2;u=np.minimum(aa,bb);v=np.maximum(aa,bb);data.append(np.stack([u,v,cap,dv,fv,kv],1))
 bad=kv>cap; delta=kv-cap
 reports.append({'direction':[dr,dc],'edges':len(u),'K2_transition_violations':int(bad.sum()),'K2_max_excess_delta_m':int(delta.max(initial=0)),'K2_p95_excess_when_violating_m':float(np.percentile(delta[bad],95)) if bad.any() else 0.})
x=np.concatenate(data);s=np.lexsort((x[:,1],x[:,0]));x=x[s];assert len(np.unique(x[:,:2],axis=0))==len(x)
# Merge when a transition edge is also frozen road edge: old cap must remain stricter.
pkeys=x[:,0].astype('i8')*4500000+x[:,1];rkeys=a.astype('i8')*4500000+b.astype('i8');i=np.searchsorted(pkeys,rkeys);assert np.array_equal(pkeys[i],rkeys)
assert np.all(x[i,3]==q['D_delta_m'])
roadcap=q['max_delta_m'];x[i,2]=np.minimum(x[i,2],roadcap);assert np.all(x[:,3]<=x[:,2])
np.savez_compressed(O/'frozen-transition-edge-caps.npz',a=x[:,0].astype('i4'),b=x[:,1].astype('i4'),cap=x[:,2].astype('i2'))
np.savez_compressed(O/'transition-edge-audit.npz',a=x[:,0].astype('i4'),b=x[:,1].astype('i4'),cap=x[:,2].astype('i2'),D_delta=x[:,3].astype('i2'),F_delta=x[:,4].astype('i2'),K2_delta=x[:,5].astype('i2'))
out={'fixed_D_height_sha256':sha(D/'D-z.bin'),'fixed_F_height_sha256':sha(F/'F-z.bin'),'K2_height_sha256':sha(K/'K2-z.bin'),'road_contract_sha256':sha(Q),'geometric_neighborhood':'fixed 7x7 Chebyshev road-node neighborhood, longitude wrap; both endpoints native land and both orthogonal corner land for diagonal; edge touching neighborhood','road_nodes':int(nod.sum()),'nearby_land_nonroad_cells':int((near&~nod).sum()),'edge_count':len(x),'overlap_frozen_road_edges':len(i),'all_D_feasible':True,'cap_definition':'min(old global max(D_abs, floor(0.25*spherical_distance_m)), max(D_abs,F_abs)); overlap with road cap takes min. D is explicit feasible witness. Preserves existing reference gradients rather than regionwide flattening; allows valley or mountain slope supported by F or D. Not actual road construction or site acceptance.','K2_violation_count':int(np.sum(x[:,5]>x[:,2])),'K2_max_excess_delta_m':int(np.max(x[:,5]-x[:,2])),'direction_rows':reports,'F_existing_vs_transition_cap_violations_due_road_caps':int(np.sum(x[:,4]>x[:,2])),'full_edge_array_sha256':sha(O/'frozen-transition-edge-caps.npz'),'audit_array_sha256':sha(O/'transition-edge-audit.npz'),'formal_adoption':False}
(O/'transition-constraint-review.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
