#!/usr/bin/env python3
"""Independent K3 frozen extent, plateau/lowland/corridor guards and global edge budget verification."""
import sys,pathlib,json,hashlib,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
d,k,w,o=map(pathlib.Path,sys.argv[1:]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D=np.fromfile(d/'D-z.bin','<i2').reshape(1500,3000);K=np.fromfile(k/'K-z.bin','<i2').reshape(1500,3000);L=np.fromfile(d/'D-land.bin','u1').reshape(1500,3000).astype(bool);sea=np.fromfile(d/'D-sea.bin','u1').reshape(1500,3000).astype(bool);lat=np.degrees(np.arcsin(1-2*(np.arange(1500)+.5)/1500));lon=(np.arange(3000)+.5)*360/3000-180
core=L&(D>=3000)&(lat[:,None]>=20)&(lat[:,None]<=45)&(lon[None,:]>=55)&(lon[None,:]<=110)
plain=L&(D<=300)&(lat[:,None]>=10)&(lat[:,None]<=30)&(lon[None,:]>=55)&(lon[None,:]<=110)
floor=np.maximum(D.astype('i4')-100,3000);floor=np.maximum(floor,np.where(D>=6000,6000,np.where(D>=4500,4500,3000)))
def xyz(r,c):
 a=(c+.5)*2*np.pi/3000-np.pi;b=np.arcsin(1-2*(r+.5)/1500);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
# Candidate coast guard fixed D-low (<300 m) and geodesic distance to actual open ocean edge.
sr,sc=np.where(sea&ndimage.maximum_filter(L,size=3,mode=('nearest','wrap')));F=np.fromfile(d/'F-z.bin','<i2').reshape(1500,3000);qr,qc=np.where(L&(D<=300)&(F<=300))
a=cKDTree(xyz(sr,sc));dd=a.query(xyz(qr,qc),distance_upper_bound=2*np.sin(20/(2*1250)),workers=2)[0]
coast=np.zeros(D.shape,bool);coast[qr,qc]=np.isfinite(dd)
anchors=np.fromfile(w/'anchor.bin','u1').reshape(D.shape).astype(bool)
checks={'native_exact':sha(k/'K-z.bin')=='7a9fa121e88bfcfae09b0656f57b72c4fcfe2929567d8a08f726229d537d1584','water_exact':np.array_equal(D[~L],K[~L]),'plateau_core_exact_count':core.sum()==37844,'southern_plain_exact_count':plain.sum()==58287,'coastguard_exact_count':coast.sum()==217839,'all_plateau_floor_pass':np.all(K[core]>=floor[core]),'all_southern_plain_upper_pass':np.all(K[plain]<=300),'all_coastguard_upper_pass':np.all(K[coast]<=300),'frozen_anchors_exact':np.array_equal(D[anchors],K[anchors])}
rows=[];R=1250000;rad=np.radians(lat)
for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
 l2=np.roll(L,(-dr,-dc),(0,1));mask=L&l2
 if dr:mask[-1]=False
 if dr and dc:mask &= np.roll(L,-dr,0)&np.roll(L,-dc,1)
 r,c=np.where(mask);r2=r+dr;c2=(c+dc)%3000
 dist=2*R*np.arcsin(np.clip(np.sqrt(np.sin((rad[r2]-rad[r])/2)**2+np.cos(rad[r])*np.cos(rad[r2])*np.sin(dc*np.pi/3000)**2),0,1))
 dv=np.abs(D[r,c].astype('i4')-D[r2,c2]);kv=np.abs(K[r,c].astype('i4')-K[r2,c2]);budget=np.maximum(dv,np.floor(.25*dist+1e-9).astype('i4'));bad=kv>budget
 rows.append({'dir':[dr,dc],'edges':len(r),'violations':int(bad.sum()),'new_25pct_violations':int(np.sum((dv<=.25*dist)&(kv>.25*dist)))})
checks['global_edge_budget_exact']=sum(x['violations'] for x in rows)==0
t=np.load(d.parent/'transition/frozen-transition-edge-caps.npz');a,b=t['a'],t['b'];cap=t['cap'];ks=np.abs(K.ravel()[a].astype('i4')-K.ravel()[b].astype('i4'));checks['transition_caps_all_pass']=bool(np.all(ks<=cap));checks['transition_exact_count']=len(ks)==763249
assert all(checks.values()),checks
out={'checks':{n:bool(v)for n,v in checks.items()},'plateau_core_cells':int(core.sum()),'plateau_floor_pass_cells':int((K[core]>=floor[core]).sum()),'plain_guard_cells':int(plain.sum()),'plain_guard_pass':int((K[plain]<=300).sum()),'coastguard_cells':int(coast.sum()),'coastguard_pass':int((K[coast]<=300).sum()),'anchor_sha':sha(w/'anchor.bin'),'anchors_cells':int(anchors.sum()),'global_edge_budget':rows,'all_global_edges':sum(x['edges']for x in rows),'formal_adoption':False}
(o/'K3-guards-verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
