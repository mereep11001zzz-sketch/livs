#!/usr/bin/env python3
"""Reproduce W109 L native routing prerequisites with original route.cpp and exact inputs."""
import sys,pathlib,subprocess,hashlib,json
import numpy as np
from scipy import ndimage as ndi
s,d,w=map(pathlib.Path,sys.argv[1:]);w.mkdir(exist_ok=True,parents=True)
W,H,N=3000,1500,4500000
q=np.load(s/'elevation-candidate.npz');z=q['height_m'].copy()
q=np.load(s/'island-patch.npz');a,b,c,e=q['crop'];z[a:b,c:e]=q['height_m']
q=np.load(s/'terrain-C-patch.npz');z[q['rows'],q['cols']]=q['height_m']
q=np.load(d/'L-from-C-height-patch.npz');z.ravel()[q['cell_id']]=q['height_m']
q=np.load(s/'combined-land-topology.npz');L=q['landmask'];O=q['largest_ocean_4near'];wet=~(L|O)
assert L.sum()==1664541 and not np.any(L&O)
labels,n=ndi.label(wet);parents=np.arange(n+1,dtype=np.int32)
def root(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for a,b in zip(labels[:,0],labels[:,-1]):
 if a and b:parents[root(a)]=root(b)
roots=np.array([root(i) for i in range(n+1)],np.int32)[labels];idx=np.flatnonzero(wet.ravel());mins=np.full(n+1,N,dtype=np.int32)
np.minimum.at(mins,roots.ravel()[idx],idx)
lake=np.zeros(N,np.int32);lake[idx]=N+1+mins[roots.ravel()[idx]];lake=lake.reshape(H,W)
base=str(w/'L')
for k,v in [('z',z),('land',L),('sea',O),('lake',lake)]:v.tofile(base+'-'+k+'.bin')
exe=w/'route';subprocess.run(['g++','-std=c++17','-O3',str(w/'route.cpp'),'-o',str(exe)],check=True);subprocess.run([str(exe),base,base],check=True)
hashes={k:hashlib.sha256(pathlib.Path(base+'-'+k+'.bin').read_bytes()).hexdigest() for k in ['z','land','sea','acc','spill']}
print(json.dumps(hashes,indent=2))
