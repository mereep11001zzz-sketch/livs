import numpy as np,sys,pathlib,hashlib,json
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree
P=pathlib.Path(sys.argv[1]);S=pathlib.Path(sys.argv[2]);R=1250.;H,W=1500,3000
D=np.fromfile(S/'D-z.bin','i2').reshape(H,W);F=np.fromfile(S/'F-z.bin','i2').reshape(H,W);land=np.fromfile(S/'D-land.bin','u1').reshape(H,W).astype(bool);A=np.unpackbits(np.load(sys.argv[5])['polar_mask_packed'])[:H*W].reshape(H,W).astype(bool)
manifest=np.load(sys.argv[5]);
for name in ['hub_cell_id','L_cell_id','D_cell_id','peak_cell_id']:A.ravel()[manifest[name]]=True
A&=land;assert A.sum()==255557
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(S/'D-z.bin')=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
assert sha(S/'F-z.bin')=='f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7'
top=np.load(sys.argv[3]);assert np.array_equal(land,top['landmask']);sea=top['largest_ocean_4near']
def xyz(r,c):
 a=(c+.5)*2*np.pi/W-np.pi;b=np.arcsin(1-2*(r+.5)/H)
 return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def dist(mask,query,maxkm):
 a,b=np.where(mask);c,d=np.where(query);tree=cKDTree(xyz(a,b));ch=tree.query(xyz(c,d),distance_upper_bound=2*np.sin(maxkm/(2*R)),workers=2)[0]
 z=np.full(D.shape,np.inf,np.float32);z[c,d]=np.where(np.isfinite(ch),2*R*np.arcsin(np.minimum(1,ch/2)),np.inf)
 return z
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
core=land&(D>=3000)&(lat[:,None]>=20)&(lat[:,None]<=45)&(lon[None,:]>=55)&(lon[None,:]<=110)
assert np.sum(D[core]>=6000)==2085
dplat=dist(core,land,45);pw=np.exp(-dplat**2/(2*15**2));pw[~np.isfinite(dplat)]=0;pw[core]=1
plain=land&(D<=300)&(lat[:,None]>=10)&(lat[:,None]<=30)&(lon[None,:]>=55)&(lon[None,:]<=110)
dplain=dist(plain,land,45);sw=np.exp(-dplain**2/(2*15**2));sw[~np.isfinite(dplain)]=0;sw[plain]=1
coast=dist(sea&maximum_filter(land,size=3,mode=('nearest','wrap')),land,40)
# only D low terrain: blend to D near ocean, soft taper by land elevation approaching 500m
cw=.5+.5*np.cos(np.pi*np.minimum(coast,40)/40);cw*=np.clip((500-np.maximum(D,F).astype(float))/200,0,1);cw[~land]=0
# weighted sequential: plateau first, coastal lowland second (disjoint core)
T=np.rint(F+(D.astype(float)-F)*pw);T=np.rint(T+(D.astype(float)-T)*sw);T=np.rint(T+(D.astype(float)-T)*cw).astype(np.int16)
lo=np.full(D.shape,1,'i2');hi=np.full(D.shape,8500,'i2');lo[core]=np.maximum(D[core]-100,3000);lo[core&(D>=4500)]=np.maximum(lo[core&(D>=4500)],4500);lo[core&(D>=6000)]=np.maximum(lo[core&(D>=6000)],6000);hi[plain]=300
coastguard=land&(coast<=20)&(D<=300)&(F<=300);hi[coastguard]=300
lo[A]=D[A];hi[A]=D[A];T[A]=D[A]
assert np.all(lo[land]<=D[land]) and np.all(D[land]<=hi[land])
road=np.load(sys.argv[4]);a,b,cap=road['a'],road['b'],road['cap'];assert np.all(np.abs(D.ravel()[a].astype(int)-D.ravel()[b].astype(int))<=cap)
for n,z in [('D',D),('target',T),('land',land.astype('u1')),('anchor',A.astype('u1')),('lower',lo),('upper',hi),('road_a',a),('road_b',b),('road_cap',cap),('core',core.astype('u1')),('coastguard',coastguard.astype('u1')),('plain',plain.astype('u1'))]:z.tofile(P/(n+'.bin'))
print(json.dumps({'plateau_core':int(core.sum()),'southern_plain_guard':int(plain.sum()),'coastal_guard':int(coastguard.sum()),'road_plus_transition_edges':len(a),'K3_coast_eligibility':'D<=300 and F<=300, F is source-derived GMT proxy not raw DEM','D_witness':True,'target_sha':sha(P/'target.bin'),'lower_sha':sha(P/'lower.bin'),'upper_sha':sha(P/'upper.bin'),'inputs':{str(x):sha(pathlib.Path(x)) for x in [sys.argv[3],sys.argv[4]]}},indent=2))
