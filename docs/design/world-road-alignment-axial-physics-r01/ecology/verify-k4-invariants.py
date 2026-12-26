#!/usr/bin/env python3
"""Native candidate invariants and fixed previous geometry guards; claims separated by candidate role."""
import json,hashlib,pathlib,sys,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
b,o,anchor=map(pathlib.Path,sys.argv[1:]);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D=np.fromfile(b/'D-z.bin','<i2').reshape(1500,3000);F=np.fromfile(b/'F-z.bin','<i2').reshape(D.shape);K3=np.fromfile(b/'K3-z.bin','<i2').reshape(D.shape);K4=np.fromfile(b/'K4-z.bin','<i2').reshape(D.shape);L=np.fromfile(b/'D-land.bin','u1').reshape(D.shape).astype(bool);sea=np.fromfile(b/'D-sea.bin','u1').reshape(D.shape).astype(bool);A=np.fromfile(anchor,'u1').reshape(D.shape).astype(bool)
assert A.sum()==255557 and L.sum()==1664541
checks={'K4_water_exact_vs_D':bool(np.array_equal(K4[~L],D[~L])),'K4_all_land_positive':bool((K4[L]>0).all()),'K4_frozen_anchors_exact':bool(np.array_equal(K4[A],D[A])),'K3_water_exact_vs_D':bool(np.array_equal(K3[~L],D[~L]))}
lat=np.degrees(np.arcsin(1-2*(np.arange(1500)+.5)/1500));lon=(np.arange(3000)+.5)*360/3000-180
core=L&(D>=3000)&(lat[:,None]>=20)&(lat[:,None]<=45)&(lon[None,:]>=55)&(lon[None,:]<=110);floor=np.maximum(D.astype('i4')-100,3000);floor=np.maximum(floor,np.where(D>=6000,6000,np.where(D>=4500,4500,3000)))
plain=L&(D<=300)&(lat[:,None]>=10)&(lat[:,None]<=30)&(lon[None,:]>=55)&(lon[None,:]<=110)
def xyz(r,c):
 a=(c+.5)*2*np.pi/3000-np.pi;b=np.arcsin(1-2*(r+.5)/1500);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
sr,sc=np.where(sea&ndimage.maximum_filter(L,size=3,mode=('nearest','wrap')));qr,qc=np.where(L&(D<=300)&(F<=300));a=cKDTree(xyz(sr,sc));ds=a.query(xyz(qr,qc),distance_upper_bound=2*np.sin(20/(2*1250)),workers=2)[0];coast=np.zeros(D.shape,bool);coast[qr,qc]=np.isfinite(ds)
assert core.sum()==37844 and plain.sum()==58287 and coast.sum()==217839
rows={}
for name,Z in [('D',D),('K3',K3),('K4',K4)]:
 rows[name]={'plateau_floor_pass_count':int(np.sum(Z[core]>=floor[core])),'plain_upper_pass_count':int(np.sum(Z[plain]<=300)),'coast_supported_lowland_pass_count':int(np.sum(Z[coast]<=300))}
# Global terrain edge budget independent of road-engineering candidate. Former road transition caps are diagnostics if terrain and road separated.
rad=np.radians(lat);R=1250000;globalrows=[]
for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
 mask=L&np.roll(L,(-dr,-dc),(0,1))
 if dr:mask[-1]=False
 if dr and dc:mask &= np.roll(L,-dr,0)&np.roll(L,-dc,1)
 r,c=np.where(mask);r2=r+dr;c2=(c+dc)%3000
 dist=2*R*np.arcsin(np.clip(np.sqrt(np.sin((rad[r2]-rad[r])/2)**2+np.cos(rad[r])*np.cos(rad[r2])*np.sin(dc*np.pi/3000)**2),0,1))
 base=np.abs(D[r,c].astype('i4')-D[r2,c2]);now=np.abs(K4[r,c].astype('i4')-K4[r2,c2]);cap=np.maximum(base,np.floor(.25*dist+1e-9).astype('i4'));globalrows.append({'direction':[dr,dc],'edges':len(r),'over_old_global_budget':int(np.sum(now>cap)),'max_excess_m':int(np.max(now-cap))})
assert all(checks.values()),checks
t=np.load(o/'frozen-transition-edge-caps.npz');a,b0,cap=t['a'],t['b'],t['cap'];delta3=np.abs(K3.ravel()[a].astype('i4')-K3.ravel()[b0]);delta4=np.abs(K4.ravel()[a].astype('i4')-K4.ravel()[b0]);record={'invariants':checks,'reference_K3_guards_and_K4_counts':rows,'plateau_cells':int(core.sum()),'plain_cells':int(plain.sum()),'K3_supported_coast_cells':int(coast.sum()),'global_budget':globalrows,'transition_cap_diagnostic':{'K3':int(np.sum(delta3>cap)),'K4':int(np.sum(delta4>cap)),'edges':len(a),'max_K4_excess_m':int(np.max(delta4-cap))},'anchor_sha256':h(anchor),'K4_height_sha256':h(b/'K4-z.bin'),'changed_K4_vs_D_cells':int(np.sum(D!=K4)),'changed_K4_vs_K3_cells':int(np.sum(K3!=K4)),'formal_adoption':False}
(o/'K4-invariants-verification.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
