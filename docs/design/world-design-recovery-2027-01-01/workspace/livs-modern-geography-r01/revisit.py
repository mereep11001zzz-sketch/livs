import csv,json,math,collections as C
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
p=Path(__file__).resolve().parent;b=p.parent
def tab(f):return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def save(f,rs):
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  w=csv.DictWriter(z,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
base=p/'terrain-base';h=np.fromfile(base/'Hstrict-z.bin','<i2').reshape(1500,3000);L=np.fromfile(base/'D-land.bin','u1').reshape(1500,3000).astype(bool);out=np.fromfile(base/'Hstrict-out.bin','<i4').reshape(1500,3000);acc=np.fromfile(base/'Hstrict-acc.bin','<i4').reshape(1500,3000)
H,W=L.shape;R=1250;lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=(np.arange(W)+.5)*2*np.pi/W-np.pi;ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat));N=H*W
cc,n=ndi.label(L);pa=np.arange(n+1)
def root(i):
 while pa[i]!=i:pa[i]=pa[pa[i]];i=pa[i]
 return i
for a,b in zip(cc[:,0],cc[:,-1]):
 if a and b:pa[root(a)]=root(b)
cc=np.array([root(i) for i in range(n+1)])[cc]
polar=cc==cc.flat[int((1-math.sin(math.radians(-85.815)))*750)*W+int((-6+180)*W/360)]
grade=np.zeros((H,W),np.float32);nb=np.zeros((H,W),np.uint8);adj=np.zeros((H,W),np.int32)
for shift,axis,metric in [(1,1,ew[:,None]),(-1,1,ew[:,None]),(1,0,np.r_[1,ns][:,None]),(-1,0,np.r_[ns,1][:,None])]:
 valid=L&np.roll(L,shift,axis)
 if axis==0:
  if shift==1:valid[0]=False
  else:valid[-1]=False
 s=np.abs(h.astype(np.float32)-np.roll(h,shift,axis).astype(np.float32))/(metric*1000);grade[valid]=np.maximum(grade[valid],s[valid]);nb[valid]+=1
 same=valid&(out==np.roll(out,shift,axis));adj[same]=np.maximum(adj[same],np.roll(acc,shift,axis)[same])
strict=L&~polar&(nb>=2)&(h>0)&(h<=1500)&(grade<=.06)&(adj>=20)&(acc<1000)
def v(i):
 y,x=np.divmod(i,W);return np.stack([np.cos(lat[y])*np.cos(lon[x]),np.cos(lat[y])*np.sin(lon[x]),np.sin(lat[y])],axis=-1)
def get(i):
 if strict.ravel()[i]:return i,0.,'retains_old_coordinate'
 cand=np.flatnonzero((strict&(cc==cc.ravel()[i])&(out==out.ravel()[i])).ravel())
 if len(cand):
  di=np.linalg.norm(v(cand)-v(np.array([i]))[0],axis=1);ix=int(np.argmin(di));km=float(2*R*np.arcsin(min(1,di[ix]/2)))
  if km<=100:return int(cand[ix]),km,'same_current_basin_25km' if km<=25 else 'same_current_basin_100km'
 cand=np.flatnonzero((strict&(cc==cc.ravel()[i])).ravel())
 if len(cand):
  di=np.linalg.norm(v(cand)-v(np.array([i]))[0],axis=1);ix=int(np.argmin(di));km=float(2*R*np.arcsin(min(1,di[ix]/2)))
  if km<=25:return int(cand[ix]),km,'different_current_basin_same_landmass_25km'
 return -1,None,'unresolved_no_screened_nearby'
res=[]
items=[(x['site_id'],int(x['cell_id']),'previous_siting_failed_T6') for x in tab(p/'previous-life-site-rescreen.tsv') if x['current_like_for_like_T6']=='False']
items += [(x['region_id']+'-ANCHOR',int(x['anchor_cell']),'existing_civilization_anchor') for x in tab(p/'civilization-modern-crosswalk.tsv')]
for id,i,scope in items:
 j,km,rule=get(i)
 res.append(dict(id=id,scope=scope,old_cell=i,current_origin_outlet=int(out.ravel()[i]),proposal_cell=j if j>=0 else '',proposal_outlet=int(out.ravel()[j]) if j>=0 else '',distance_km=round(km,4) if km is not None else '',height_m=int(h.ravel()[j]) if j>=0 else '',current_grade=round(float(grade.ravel()[j]),7) if j>=0 else '',adjacent_flow_proxy=int(adj.ravel()[j]) if j>=0 else '',rule=rule,actual_settlement=False,old_site_preserved=True))
save('life-site-revisit-proposals.tsv',res)
q={'prior_failed_T6':47,'existing_civilization_anchors':17,'total_queries':len(res),'rule_counts':dict(C.Counter(x['rule'] for x in res)),'historical_site_adopted':0}
(p/'life-site-revisit-audit.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n');print(q)
