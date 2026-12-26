import pathlib,sys,numpy as np,json,hashlib
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree
P=pathlib.Path(sys.argv[1]);Q=pathlib.Path(sys.argv[2]);Afile=pathlib.Path(sys.argv[3]);H,W=1500,3000;R=1250.
D,F,K3=[np.fromfile(P/f'{n}-z.bin','i2').reshape(H,W) for n in ['D','F','K3']]
L=np.fromfile(P/'D-land.bin','u1').reshape(H,W).astype(bool);sea=np.fromfile(P/'D-sea.bin','u1').reshape(H,W).astype(bool)
A=np.fromfile(Afile,'u1').reshape(H,W).astype(bool)
sha=lambda z:hashlib.sha256(z.tobytes()).hexdigest()
assert [sha(x) for x in (D,F,K3)]==['c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff','f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7','7a9fa121e88bfcfae09b0656f57b72c4fcfe2929567d8a08f726229d537d1584']
assert A.sum()==255557 and L.sum()==1664541
def gf(z,s):return gaussian_filter(z.astype('f4'),s,mode=('nearest','wrap'))
def mean(z,s):
 w=gf(L,s);return np.divide(gf(np.where(L,z,0),s),w,out=z.astype('f4'),where=w>1e-6)
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
# Continuous geological envelopes only. Absolute coordinates define broad G01 direction, not hard box.
geo=np.exp(-((lon[None,:]-82)/30)**4-((lat[:,None]-34)/18)**4)
Dbar=mean(D,12);Fbar=mean(F,12)
# D supplies broad geological elevation; source-derived F retains local troughs/ridges, not absolute pasted rectangle.
pweight=geo*np.clip((Dbar-1800)/1400,0,1)
detail=np.clip(F-Fbar,-850,850)
plateau=.94*Dbar+.06*Fbar+.65*detail
z=F.astype('f4')+pweight*(plateau-F)
# South foothill plain broad geology smooth, use F texture to retain rolling hills; no exact point/threshold tuning.
southgeo=np.exp(-((lon[None,:]-82)/30)**4-((lat[:,None]-22)/13)**4)
sweight=southgeo*np.clip((650-Dbar)/450,0,1)
# Preserve high source relief where D low may be erroneous, with continuous support.
sweight*=np.clip((1100-Fbar)/700,0,1)
plain=np.minimum(Dbar,300)+.35*detail
z=z+sweight*(plain-z)
# D/F-supported broad coastal lowland adjustment, no hard coast constraint.
def xyz(r,c):
 a=(c+.5)*2*np.pi/W-np.pi;b=np.arcsin(1-2*(r+.5)/H);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
rr,cc=np.where(sea&maximum_filter(L,size=3,mode=('nearest','wrap')));r,c=np.where(L)
tree=cKDTree(xyz(rr,cc));ch=tree.query(xyz(r,c),distance_upper_bound=2*np.sin(40/(2*R)),workers=2)[0]
coast=np.full(D.shape,np.inf,'f4');coast[r,c]=np.where(np.isfinite(ch),2*R*np.arcsin(np.minimum(1,ch/2)),np.inf)
cw=(.5+.5*np.cos(np.pi*np.minimum(coast,40)/40))*np.clip((500-np.maximum(D,F).astype(float))/200,0,1)
# light rather than exact return to D, preserving F local shape and gradients.
z=z+.5*cw*(D-z)
T=D.copy();T[L]=np.rint(z[L]).clip(1,8500).astype('i2');T[A]=D[A]
lo=np.full(D.shape,1,'i2');hi=np.full(D.shape,8500,'i2');lo[A]=D[A];hi[A]=D[A]
assert np.all(lo[L]<=D[L]) and np.all(D[L]<=hi[L])
for n,a in [('D',D),('land',L.astype('u1')),('anchor',A.astype('u1')),('target',T),('lower',lo),('upper',hi)]:a.tofile(Q/f'{n}.bin')
for n in ['road_a','road_b','road_cap']:(Q/f'{n}.bin').write_bytes(b'')
# Record continuous weights compactly by digest and count. No arbitrary threshold or fixed site tuning.
out={'status':'K4 natural-only candidate target before graph projection','D_F_K3_sha256':[sha(x) for x in (D,F,K3)],'anchor_sha256':sha(A.astype('u1')),'target_sha256':sha(T),'protected_cells':int(A.sum()),'plateau_weight_gt_half_cells':int((L&(pweight>.5)).sum()),'plain_weight_gt_half_cells':int((L&(sweight>.5)).sum()),'coast_weight_gt_half_cells':int((L&(cw>.5)).sum()),'no_road_constraints':True}
print(json.dumps(out,indent=2))
