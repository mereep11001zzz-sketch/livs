import pathlib,sys,json,hashlib,numpy as np
from scipy import ndimage
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(sys.argv[1]);Q=pathlib.Path(sys.argv[2]);O=pathlib.Path(sys.argv[3]);H,W=1500,3000;R=1250.
D,F=[np.fromfile(P/f'{n}-z.bin','i2').reshape(H,W) for n in ['D','F']];K4=np.fromfile(sys.argv[6],'i2').reshape(H,W);K=np.fromfile(Q/'K.bin','i2').reshape(H,W)
L,A=[np.fromfile(Q/f'{n}.bin','u1').reshape(H,W).astype(bool) for n in ['land','anchor']]; R3=pathlib.Path(sys.argv[5]);core,plain,coast=[np.fromfile(R3/f'{n}.bin','u1').reshape(H,W).astype(bool) for n in ['core','plain','coastguard']]
lwr,upr=[np.fromfile(Q/f'{n}.bin','i2').reshape(H,W) for n in ['lower','upper']]
g=np.load(sys.argv[4]);sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest();hasharr=lambda z:hashlib.sha256(z.tobytes()).hexdigest()
assert hasharr(K)=='238cb9e2882a2feaa06c53fcf885c29c79fdea224fc66924c4414d3dc3fd6cc0'
assert np.all(K[L]>=lwr[L]) and np.all(K[L]<=upr[L]) and np.array_equal(K[A],D[A]) and np.array_equal(K[~L],D[~L]);transition_fail=int(np.sum(np.abs(K.ravel()[g['a']].astype(int)-K.ravel()[g['b']].astype(int))>g['cap']))
ids=np.flatnonzero(K.ravel()!=K4.ravel()).astype('i4');patch=O/'K5-from-K4-height-patch.npz';np.savez_compressed(patch,cell_id=ids,height_m=K.ravel()[ids]);rec=K4.copy();rec.ravel()[ids]=K.ravel()[ids];assert np.array_equal(rec,K)
def xyz(r,c):
 a=(c+.5)*2*np.pi/W-np.pi;b=np.arcsin(1-2*(r+.5)/H);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def dist(a,b):return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(xyz(a//W,a%W)-xyz(b//W,b%W),axis=-1)/2))*1000
r0,c0=np.where(L);grades={k:[] for k in ['D','F','K4','K5']};count=violation=0
arrays={'D':D,'F':F,'K4':K4,'K5':K}
for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
 r1=r0+dr;c1=(c0+dc)%W;ok=r1<H;r,c,rr,cc=r0[ok],c0[ok],r1[ok],c1[ok];ok=L[rr,cc]
 if dr and dc:ok&=L[r,cc]&L[rr,c]
 r,c,rr,cc=r[ok],c[ok],rr[ok],cc[ok];a=r*W+c;b=rr*W+cc;ds=dist(a,b);count+=len(a);d=np.abs(D.ravel()[a].astype(int)-D.ravel()[b]);k=np.abs(K.ravel()[a].astype(int)-K.ravel()[b]);violation+=int((k>np.maximum(d,np.floor(.25*ds+1e-7))).sum())
 for n,z in arrays.items(): grades[n].append((np.abs(z.ravel()[a].astype(int)-z.ravel()[b])/ds*100).astype('f4'))
assert count==6586196 and violation==0
stats={}
for n,z in arrays.items():
 gr=np.concatenate(grades[n]);stats[n]={'global_grade_p95_p99_max':np.percentile(gr,[95,99,100]).tolist(),'global_grade_over_percent':{str(v):int((gr>v).sum()) for v in [10,20,25,40,60,100]},'G01_core_counts_ge':{str(v):int((z[core]>=v).sum()) for v in [3000,4500,6000]},'south_plain_le300':int((z[plain]<=300).sum()),'coast_eligible_le300':int((z[coast]<=300).sum()),'global_land_counts_ge':{str(v):int((z[L]>=v).sum()) for v in [3000,4500,6000]},'water_equal_D':bool(np.array_equal(z[~L],D[~L]))}
res={'status':'design candidate not adopted','K5_sha256':hasharr(K),'K4_to_K5_patch_sha256':sha(patch),'patch_bytes':patch.stat().st_size,'patch_cells':len(ids),'patch_reconstruction_exact':True,'global_edge_count':count,'global_slope_violations':violation,'transition_edges':len(g['a']),'old_transition_violations_diagnostic_only':transition_fail,'bounds_violations':0,'anchor_cells_exact':int(A.sum()),'water_unchanged':True,'stats':stats}
(O/'K5-review.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
terrain=plt.get_cmap('terrain').copy();terrain.set_bad('#c9d9e4');delta=plt.get_cmap('RdBu_r').copy();delta.set_bad('#c9d9e4')
fig,ax=plt.subplots(2,2,figsize=(14,8))
for a,n,z in zip(ax.ravel(),['F source-derived','K4 natural terrain','K5 soft ridge','K5 − K4 m'],[F,K4,K,K.astype(int)-K4]):
 isd=n.startswith('K5 −');im=a.imshow(np.ma.array(z,mask=~L)[::2,::2],extent=(-180,180,-1,1),aspect=100,interpolation='nearest',cmap=delta if isd else terrain,vmin=-1500 if isd else 0,vmax=1500 if isd else 4500);a.set_title(n);a.set_yticks(np.sin(np.radians(np.arange(-60,61,30))),[f'{v}°' for v in range(-60,61,30)]);fig.colorbar(im,ax=a,shrink=.75,label='m')
fig.suptitle('WORLD119 | Fixed-world terrain comparison (candidate only)');fig.tight_layout();fig.savefig(O/'LIVS-WORLD119-K5-global.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(2,3,figsize=(15,8))
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
for row,(name,box) in enumerate([('Gulf & E Mediterranean',(25,65,10,42)),('G01 plateau & foothills',(50,115,7,48))]):
 x0,x1,y0,y1=box;rr=np.where((lat>=y0)&(lat<=y1))[0];cc=np.where((lon>=x0)&(lon<=x1))[0];sl=np.s_[rr[0]:rr[-1]+1,cc[0]:cc[-1]+1]
 for a,n,z in zip(ax[row],['F','K4','K5'],[F,K4,K]):
  im=a.imshow(np.ma.array(z[sl],mask=~L[sl]),interpolation='nearest',cmap=terrain,vmin=0,vmax=4500,aspect='auto');a.set_title(name+' | '+n);a.set_xticks([]);a.set_yticks([]);fig.colorbar(im,ax=a,shrink=.75,label='m')
fig.suptitle('WORLD119 | Regional terrain comparison');fig.tight_layout();fig.savefig(O/'LIVS-WORLD119-K5-regions.png',dpi=135);plt.close(fig)
