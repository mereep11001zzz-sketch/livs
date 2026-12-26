#!/usr/bin/env python3
"""Diagnostic minimal monotone ice-surface envelope; not simulated ice motion."""
from pathlib import Path
import heapq,json,math
import numpy as np
P=Path(__file__).resolve().parent;a=np.load(P/'c7-ice-candidate.npz');r=json.load(open(P/'ice-review.json'))
h=a['grounded_surface_m'].astype(np.float64);I=a['grounded_thickness_m']>0;C=a['c7_mask'];H,W=I.shape;N=I.size;A=r['c7_land_area_km2']/r['c7_land_cells'];R=1250.
o=np.load(P.parent/'world-water-terrain-r01/elevation-candidate.npz')['oceanmask']
def adj(m):
    v=np.roll(m,1,1)|np.roll(m,-1,1);v[1:]|=m[:-1];v[:-1]|=m[1:];return v
margin=I&adj(~I);marine=I&adj(o);flat=I.ravel();orig=h.ravel();coast=np.flatnonzero(margin.ravel())
lat=np.arcsin(1-2*(np.arange(H)+.5)/H)
ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));ns=R*np.abs(np.diff(lat))
diag=2*R*np.arcsin(np.sqrt(np.sin(np.diff(lat)/2)**2+np.cos(lat[1:])*np.cos(lat[:-1])*np.sin(np.pi/W)**2))
def neighbors(i):
    y,x=divmod(int(i),W);l=i-1 if x else i+W-1;r=i+1 if x<W-1 else i-W+1
    yield l,ew[y];yield r,ew[y]
    if y:
        yield i-W,ns[y-1]
        if flat[l] and flat[i-W]:yield l-W,diag[y-1]
        if flat[r] and flat[i-W]:yield r-W,diag[y-1]
    if y<H-1:
        yield i+W,ns[y]
        if flat[l] and flat[i+W]:yield l+W,diag[y]
        if flat[r] and flat[i+W]:yield r+W,diag[y]
# Preserve margin heights exactly; minimum slope 0.02m/km is purely a numerical directional guide.
F=np.full(N,np.inf);to=np.full(N,-1,np.int32);F[coast]=orig[coast];heap=[(float(F[i]),int(i)) for i in coast];heapq.heapify(heap)
order=[];done=np.zeros(N,bool)
while heap:
    v,i=heapq.heappop(heap)
    if done[i]:continue
    done[i]=True;order.append(i)
    for j,dist in neighbors(i):
        if not flat[j] or done[j] or margin.flat[j]:continue
        value=max(orig[j],v+.02*max(dist,.001))
        if value<F[j]:F[j]=value;to[j]=i;heapq.heappush(heap,(value,j))
ids=np.flatnonzero(flat);assert len(order)==len(ids) and np.array_equal(F[coast],orig[coast])
assert np.all(F[ids]>=orig[ids]);inside=ids[to[ids]>=0];assert np.all(F[inside]>F[to[inside]])
term=np.full(N,-1,np.int32);acc=np.zeros(N,np.int32);acc[ids]=1
for i in order:term[i]=term[to[i]] if to[i]>=0 else i
for i in reversed(order):
    if to[i]>=0:acc[to[i]]+=acc[i]
assert np.all(term[ids]>=0) and np.sum(acc[coast])==len(ids)
delta=F[ids]-orig[ids];oldterm=a['ice_surface_terminal'].ravel()
rise=np.zeros(N,np.float32);rise[ids]=delta.astype(np.float32)
# Keep proposal separate, no change to prior geometry or shelf attachments in this diagnostic.
np.savez_compressed(P/'conditioned-surface.npz',surface_raise_m=rise.reshape(H,W),diagnostic_next_cell=to.reshape(H,W),diagnostic_terminal=term.reshape(H,W))
out={'status':'comparison-only minimum monotone surface conditioning; no actual ice flow, changing thickness would require matched thermal and shelf tests','old_interior_sink_count':r['interior_sink_count'],'new_interior_sink_count':0,'old_interior_sink_area_km2':r['interior_sink_source_area_km2'],'new_marine_terminal_source_area_km2':float(acc[marine.ravel()&(to<0)].sum()*A),'new_land_margin_source_area_km2':float(acc[(to<0)&margin.ravel()&~marine.ravel()].sum()*A),'raised_area_km2':float(np.sum(delta>1e-6)*A),'max_raise_m':float(delta.max()),'mean_raise_m':float(delta.mean()),'extra_ice_volume_km3':float(delta.sum()*A/1000),'extra_volume_fraction':float(delta.sum()*A/1000/r['grounded_ice_volume_km3']),'old_terminal_match_fraction':float((term[ids]==oldterm[ids]).mean()),'fixed_margins':True}
(P/'drainage-comparison.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
