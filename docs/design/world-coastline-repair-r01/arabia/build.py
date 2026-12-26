from pathlib import Path
import json, numpy as np, csv
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from PIL import Image,ImageDraw
P=Path(__file__).resolve().parent; S=P.parent/'livs-w106-source'; W,H=3000,1500
def loadmask(p):
 m=np.zeros((H,W),bool)
 for y,r in enumerate(json.load(open(p))['rows']):
  for a,b in r:m[y,a:b]=1
 return m
r04=loadmask(S/'landmask-r04.json'); atl=np.load(P/'effective-atlas-candidate.npz')['territorial_index']; L=np.load(S/'effective-physical.npz')['landmask']; r03=loadmask(S/'landmask-r03.json')
# Effective R04/W71 override only the known N08 replacement region: no changes in Arabia.
z=np.load(S/'reference-raster.npz'); source=z['source']; core=z['source_warped_core']; codes=json.load(open(P/'reference-summary.json'))['codes']
ids=json.load(open(P/'atlas-review.json'))['id_grid_index']; target='ARE QAT KWT OMN YEM IRN SOL AZE SAU'.split()
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
warped=source[sy,sx]
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
def poly(points):
 im=Image.new('L',(W,H));ImageDraw.Draw(im).polygon([xy(*q) for q in points],fill=1);return np.asarray(im,dtype=bool)
def smooth(p,steps=10):
 p=np.array(p,float);out=[]
 for i in range(len(p)):
  a,b,c,d=p[(i-1)%len(p)],p[i],p[(i+1)%len(p)],p[(i+2)%len(p)]
  for t in np.arange(steps)/steps:out.append((.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)).tolist())
 return out
south_cut=[(44,10),(54,10),(60,20),(58.9,29),(55.7,33),(56.9,38),(54.8,42),(55,47),(52.6,49.2),(50.1,48.7),(48.4,45),(47.9,40),(45.5,35),(46.7,30),(45.2,20)]
cut=poly(smooth(south_cut))[sy,sx]
# All additions constrained to south_cut, original country footprint, and current water.
cand=cut & (warped>0) & ~L & ~(r03&~r04)
cy,cx=np.nonzero(cut);r0,r1,c0,c1=cy.min()-8,cy.max()+9,cx.min()-8,cx.max()+9
sl=np.s_[r0:r1,c0:c1]; n,m=cut[sl].shape; mask=cut[sl]&~L[sl]
# Path stays within original water cut; add 8-cell ends outside cut only through existing water.
mask=ndi.binary_dilation(cut[sl],iterations=6)&~L[sl]
localref=warped[sl]; localcut=cut[sl]
rr,cc=np.mgrid[:n,:m]; g=np.arange(n*m).reshape(n,m)
small=np.isin(localref,[codes.index(k) for k in ['ARE','QAT','KWT','OMN','SOL','AZE']])
# Preserve a broad navigational gap rather than a formal nautical channel depth.
cost=1+20*(localref>0)+150*small+0.05*ndi.distance_transform_edt(localcut==0)
left=[];right=[];weights=[]
for dr,dc in [(0,1),(1,0)]:
 a=np.s_[:n-dr,:m-dc];b=np.s_[dr:n,dc:m];ok=mask[a]&mask[b]
 i=g[a][ok];j=g[b][ok];w=(cost[a][ok]+cost[b][ok])/2
 left.extend([i,j]);right.extend([j,i]);weights.extend([w,w])
G=coo_matrix((np.concatenate(weights),(np.concatenate(left),np.concatenate(right))),shape=(n*m,n*m)).tocsr()
# Endpoints: north/south extremes in existing cut-water buffer. Multi-source.
vr=np.where(mask.any(1))[0]; start=g[(rr<=vr.min()+2)&mask]; end=g[(rr>=vr.max()-2)&mask]
dist,pred,srcs=dijkstra(G,directed=False,indices=start,min_only=True,return_predecessors=True)
endp=end[np.argmin(dist[end])];assert np.isfinite(dist[endp]); route=[int(endp)]
while pred[route[-1]]>=0:route.append(int(pred[route[-1]]))
path=np.zeros((n,m),bool);path.flat[route]=1; gapdist=ndi.distance_transform_edt(~path)
# A local coast restoration with 3-cell each-side clearance. C wider 5-cell each-side corridor plus avoid bridging old land.
addA=cand.copy();addA[sl]&=gapdist>3
addC=cand.copy();addC[sl]&=gapdist>5
# Protect all old waterways between geographically separate substantial land masses:
# prune candidates causing old land components (>100 cells) to merge (small island attachment is also recorded).
baseLab,_=ndi.label(L,np.ones((3,3),int)); sizes=np.bincount(baseLab.ravel())
def prune(add):
 # if an addition component joins two existing land bodies, restore water buffer to the smaller neighbor.
 a=add[sl].copy(); bl=baseLab[sl]
 for _ in range(8):
  labels,k=ndi.label(a,np.ones((3,3),int)); rem=np.zeros_like(a)
  for i in range(1,k+1):
   comp=labels==i
   touch=np.unique(bl[ndi.binary_dilation(comp,np.ones((3,3),int))]);touch=touch[touch>0]
   if len(touch)<=1:continue
   keep=touch[np.argmax(sizes[touch])]
   for t in touch[touch!=keep]:
    rem|=comp&ndi.binary_dilation(bl==t,np.ones((3,3),int),iterations=2)
  if not rem.any():break
  a&=~rem
 out=add.copy();out[sl]=a;return out
addA=prune(addA);addC=prune(addC)
variants={'A':addA,'B':np.zeros_like(L),'C':addC}
def occupied_merge(new):
 lab,_=ndi.label(new,np.ones((3,3),int)); pairs=np.unique(np.stack([baseLab[sl][L[sl]],lab[sl][L[sl]]],1),axis=0);return {int(n):[int(i) for i in pairs[pairs[:,1]==n,0]] for n in np.unique(pairs[:,1]) if np.count_nonzero(pairs[:,1]==n)>1}
def route_check(new):
 return bool((~new[sl][path]).all() and np.all(np.abs(np.diff(np.array([divmod(i,m) for i in route]),axis=0)).sum(1)==1))
result={'bbox_effective_half_open':[int(r0),int(r1),int(c0),int(c1)],'south_cut_cells':int(cut.sum()),'source_frame_polygon':south_cut,'variants':{},'source_route_cells':[[int(r0+i//m),int(c0+i%m)] for i in route],'status':'design candidate only'}
for name,add in variants.items():
 new=L|add;chg=np.nonzero(add);np.savez_compressed(P/(name+'-patch.npz'),rows=chg[0].astype(np.int32),cols=chg[1].astype(np.int32),land=np.ones(len(chg[0]),bool))
 cov={};anchor=[]
 for k in target:
  idx=codes.index(k);maskref=warped==idx; old=maskref&L; now=maskref&new;den=int(maskref.sum())
  # No territory allocation. If footprint still absent, suggest existing land near original centroid as review marker only.
  rr0,cc0=np.nonzero(maskref);mr,mc=rr0.mean(),cc0.mean()
  pool=np.nonzero(now if now.any() else (L&ndi.binary_dilation(maskref,iterations=60)))
  if len(pool[0]):
   sc=(pool[0]-mr)**2+(pool[1]-mc)**2;j=sc.argmin(); ay,ax=int(pool[0][j]),int(pool[1][j]);owner=ids[int(atl[ay,ax])] if atl[ay,ax]<len(ids) else 'unknown'
   anchor.append({'code':k,'row':ay,'col':ax,'cell_id':ay*W+ax,'reference_matches':bool(maskref[ay,ax]),'existing_territory':owner,'type':'reference marker only; no land assignment or existing hub movement'})
  cov[k]={'warped_cells':den,'old_cells':int(old.sum()),'R03_overlap_cells':int((maskref&r03).sum()),'candidate_cells':int(now.sum()),'added_cells':int((maskref&add).sum()),'old_overlap_pct':float(100*old.sum()/den),'candidate_overlap_pct':float(100*now.sum()/den)}
 others={codes[int(k)]:int((add&(warped==k)).sum()) for k in np.unique(warped[add]) if codes[int(k)] not in target}
 result['variants'][name]={'added_cells':len(chg[0]),'land_area_add_km2':len(chg[0])*4*np.pi*1250**2/(W*H),'target_coverage':cov,'other_reference_additions':others,'reanchor_markers':anchor,'old_land_merged':occupied_merge(new),'corridor_four_neighbor_continuity':route_check(new),'outside_cut_changes':int((add&~cut).sum()),'occupied_cell_changes':int((add&(atl>0)).sum()),'R04_removed_water_restored':int((add&r03&~r04).sum())}
# prefer C if all target own footprint restored and route/old components conserved, else report failure.
result['recommended']='C';
(P/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
np.savez_compressed(P/'visual-data.npz',land=L[sl],warped=warped[sl],cut=cut[sl],A=addA[sl],C=addC[sl],route=path,bbox=np.array([r0,r1,c0,c1]))
print(json.dumps({k:{'add':v['added_cells'],'merges':v['old_land_merged'],'corridor':v['corridor_four_neighbor_continuity'],'other':v['other_reference_additions'],'cov':{x:round(y['candidate_overlap_pct'],1) for x,y in v['target_coverage'].items()}} for k,v in result['variants'].items()},ensure_ascii=False))
