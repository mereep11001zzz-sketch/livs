import pathlib,sys,numpy as np,json,hashlib
from scipy.ndimage import gaussian_filter
P=pathlib.Path(sys.argv[1]);B=pathlib.Path(sys.argv[2]);Q=pathlib.Path(sys.argv[3]);H,W=1500,3000
D,F,K3=[np.fromfile(P/f'{n}-z.bin','i2').reshape(H,W) for n in ['D','F','K3']]
K4=np.fromfile(B/'K.bin','i2').reshape(H,W);T4=np.fromfile(B/'target.bin','i2').reshape(H,W);L=np.fromfile(B/'land.bin','u1').reshape(H,W).astype(bool);A=np.fromfile(B/'anchor.bin','u1').reshape(H,W).astype(bool)
sha=lambda z:hashlib.sha256(z.tobytes()).hexdigest()
assert [sha(x) for x in [D,F,K3,K4,T4]]==['c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff','f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7','7a9fa121e88bfcfae09b0656f57b72c4fcfe2929567d8a08f726229d537d1584','19752a85946002018a7da0224ca86be51d122837d416bf37c158924117e1fdad','b96bdf5b00b6a2e241c9d84828f5a15cbb100777800eaa571c76a7e725c4ec74']
def mean(z,s):
 w=gaussian_filter(L.astype('f4'),s,mode=('nearest','wrap'));return np.divide(gaussian_filter(np.where(L,z,0).astype('f4'),s,mode=('nearest','wrap')),w,out=z.astype('f4'),where=w>1e-6)
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
# K4 σ12 broad geology retained; recover fine D ridge amplitude without hard masks.
Dfine=mean(D,2.5);Fbar=mean(F,12)
# Smoothstep means no hard slope discontinuity at zero/one support.
q=np.clip((Dfine-3800)/1600,0,1);q=q*q*(3-2*q)
geo=np.exp(-((lon[None,:]-82)/42)**4-((lat[:,None]-34)/23)**4)
w=q*geo
# Source-derived F anomalies add corrugation to D fine geological ridge; no forced altitude count or direct site edits.
detail=np.clip(F-Fbar,-850,850);ridge=Dfine+.65*detail
z=T4.astype('f4')+w*(ridge-T4)
T=D.copy();T[L]=np.rint(z[L]).clip(1,8500).astype('i2');T[A]=D[A]
lo=np.full(D.shape,1,'i2');hi=np.full(D.shape,8500,'i2');lo[A]=D[A];hi[A]=D[A]
assert A.sum()==255557 and np.all(lo[L]<=D[L]) and np.all(D[L]<=hi[L])
for n,a in [('D',D),('land',L.astype('u1')),('anchor',A.astype('u1')),('target',T),('lower',lo),('upper',hi)]:a.tofile(Q/f'{n}.bin')
for n in ['road_a','road_b','road_cap']:(Q/f'{n}.bin').write_bytes(b'')
print(json.dumps({'status':'K5 soft geological ridge alternative, not adopted','K4_native_sha':sha(K4),'K4_target_sha':sha(T4),'K5_target_sha':sha(T),'weight_gt_half':int((L&(w>.5)).sum()),'target_delta_vs_K4_target':int(np.sum(T!=T4)),'target_ge6000':int(np.sum(T>=6000)),'no_road_constraints':True,'protected_cells':int(A.sum())},indent=2))
