import pathlib,json,numpy as np,hashlib
b=pathlib.Path('w118-recovered/terrain-base');h=json.load(open('w120-terrain/hub-screen-ledger.json'));o=pathlib.Path('w120-ecology')
K=np.fromfile(b/'K5-z.bin','<i2').reshape(1500,3000);F=np.fromfile(b/'F-z.bin','<i2').reshape(K.shape);L=np.fromfile(b/'D-land.bin','u1').reshape(K.shape).astype(bool); m=np.zeros(K.size,bool);m[[q['cell_id'] for q in h]]=True;m=m.reshape(K.shape)
p=np.load('/tmp/livs-w118-terrain/protected-anchor-manifest.npz');protect=np.unpackbits(p['polar_mask_packed'])[:K.size].reshape(K.shape).astype(bool)
for n in ['L_cell_id','D_cell_id','peak_cell_id']:protect.ravel()[p[n]]=True
frozen=[]
for q in h:
 r,c=divmod(q['cell_id'],3000);z=int(K[r,c]); rr,cc0=np.mgrid[max(0,r-3):min(1500,r+4),c-3:c+4];cc=cc0%3000;sel=L[rr,cc]&~m[rr,cc]; k=K[rr[sel],cc[sel]];f=F[rr[sel],cc[sel]]
 grads=[]
 for dr,dc in [(0,1),(0,-1),(1,0),(-1,0)]:
  rx=r+dr;cx=(c+dc)%3000
  if rx<0 or rx>=1500 or not L[rx,cx]:continue
  la=np.arcsin(1-2*(r+.5)/1500);lb=np.arcsin(1-2*(rx+.5)/1500);dist=2500000*np.arcsin(np.sqrt(np.sin((la-lb)/2)**2+np.cos(la)*np.cos(lb)*np.sin(dc*np.pi/3000)**2))
  grads.append(abs(z-int(K[rx,cx]))*100/dist)
 assert np.allclose(grads,q['card_exit_pct'],rtol=1e-8,atol=1e-8)
 check=False
 if len(k)>=8 and grads:
  a=np.percentile(k,[10,50,90]);b0=np.percentile(f,[10,50,90]);check=max(a[0]-z,z-a[2])>=100 and max(b0[0]-z,z-b0[2])>=100 and np.sign(z-a[1])==np.sign(z-b0[1]) and abs(z-a[1])>=120 and abs(z-b0[1])>=120 and (min(grads)>3 or (max(grads)>12 and np.median(grads)>6)) and not protect[r,c]
 assert bool(check)==q['screened'],q
 if check:frozen.append({'hub_id':q['hub_id'],'cell_id':q['cell_id'],'method':q['mixed_method']})
assert len(frozen)==100
(o/'screen-independent.json').write_text(json.dumps({'source_site_count':397,'eligible_count':len(frozen),'frozen_selection':frozen,'screen_role':'Numeric outlier screen, not proof of naturally inconsistent altitude; only compare non-adopted geometry.'},indent=2)+'\n')
print('screen exact',len(frozen))
