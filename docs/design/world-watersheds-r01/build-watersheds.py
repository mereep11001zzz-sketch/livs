#!/usr/bin/env python3
"""LIVS R04 watershed candidate. Diagnostic spill routing, not a water balance or actual rivers."""
import math, json, hashlib, heapq, colorsys
from pathlib import Path
import numpy as np
from scipy import ndimage
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patheffects import withStroke
from PIL import Image
P=Path(__file__).resolve().parent; D=P.parent; R=1250
E=D/'world-elevation-r01'
src=np.load(E/'elevation-candidate.npz'); meta=json.loads((E/'elevation-review.json').read_text())
raw=src['height_m'];land=src['landmask'];ocean=src['oceanmask'];lake=~(land|ocean)
H,W=raw.shape;N=H*W;area=4*math.pi*R*R/N
assert hashlib.sha256(raw.tobytes()).hexdigest()==meta['integer_grid_sha256']=='95440513468b98adff1e760bd03559bb6891e94e68645fde585afb4a484df131'
z=raw.reshape(-1).astype(np.int32);lf=land.ravel()
lon=(np.arange(W)+.5)*360/W-180;lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
def ix(lo,la):return min(H-1,max(0,int((1-math.sin(math.radians(la)))*H/2)))*W+int((lo+180)*W/360)%W
def coord(i):y,x=divmod(int(i),W);return [round(float(lon[x]),5),round(float(lat[y]),5)]
def adjacent(mask):
    b=np.roll(mask,1,1)|np.roll(mask,-1,1)
    b[1:]|=mask[:-1];b[:-1]|=mask[1:];return b
sea_seed=land&adjacent(ocean);lake_seed=land&adjacent(lake)&~sea_seed
seed=sea_seed|lake_seed
# Every inland water surface is unassigned; all touching shoreline cells are terminal candidates.
# Connected inland-water IDs are merged for reporting, but no guessed lake elevation or overflow.
def wrap_labels(mask):
    labels,n=ndimage.label(mask);parent=np.arange(n+1,dtype=np.int32)
    def root(x):
        while x!=parent[x]:parent[x]=parent[parent[x]];x=parent[x]
        return x
    for a,b in zip(labels[:,0],labels[:,-1]):
        if a and b:parent[root(a)]=root(b)
    return np.array([root(i) for i in range(n+1)],np.int32)[labels]
lakes=wrap_labels(lake)
# Minimum possible maximum elevation to a known sea boundary or unassigned-water edge.
# Keep original grid immutable. Seed coastal cell at its own altitude.
fill=np.full(N,-1,np.int32); parent=np.full(N,-1,np.int32); rank=np.full(N,-1,np.int32)
seedids=np.flatnonzero(seed.ravel());fill[seedids]=z[seedids];heap=[(int(z[i]),int(i)) for i in seedids];heapq.heapify(heap)
order=np.empty(int(land.sum()),np.int32);k=0
def nb4(i):
    y,x=divmod(i,W)
    yield i-1 if x else i+W-1
    yield i+1 if x<W-1 else i-W+1
    if y:yield i-W
    if y<H-1:yield i+W
def nb(i):
    yield from nb4(i)
    y,x=divmod(i,W)
    # Diagonal moves must have both intervening orthogonal cells on land.
    left=i-1 if x else i+W-1;right=i+1 if x<W-1 else i-W+1
    if y:
        if lf[left] and lf[i-W]:yield left-W
        if lf[right] and lf[i-W]:yield right-W
    if y<H-1:
        if lf[left] and lf[i+W]:yield left+W
        if lf[right] and lf[i+W]:yield right+W
while heap:
    h,i=heapq.heappop(heap);rank[i]=k;order[k]=i;k+=1
    for j in nb(i):
        if lf[j] and fill[j]<0:
            a=max(h,int(z[j]));fill[j]=a;parent[j]=i;heapq.heappush(heap,(a,j))
assert k==len(order) and np.all(fill[lf]>=z[lf])
# All strictly downhill routing uses physical center distances (km): latitude spacing and longitude arc.
# On equal-height flats only the earlier, verified parent is used. This rules out cycles.
F=fill.reshape(H,W);Rk=rank.reshape(H,W);route=parent.copy().reshape(H,W)
ids=np.arange(N,dtype=np.int32).reshape(H,W)
best=np.zeros((H,W),np.float32)
ew=2*R*np.arcsin(np.cos(np.radians(lat))*math.sin(math.pi/W));ns=R*np.abs(np.diff(np.radians(lat)))
for shift,axis,metric in [(1,1,ew[:,None]),(-1,1,ew[:,None]),(1,0,np.r_[1,ns][:,None]),(-1,0,np.r_[ns,1][:,None])]:
    nh=np.roll(F,shift,axis); nr=np.roll(Rk,shift,axis); ni=np.roll(ids,shift,axis)
    score=(F-nh)/metric;valid=land&~seed&(nr>=0)&(nr<Rk)&(F>nh)
    if axis==0:
        if shift==1:valid[0]=False
        else:valid[-1]=False
    better=valid&(score>best)
    route[better]=ni[better];best[better]=score[better]
# Compare diagonal slopes against the cardinal choices using spherical short-arc distance.
for sy in [1,-1]:
    for sx in [1,-1]:
        nh=np.roll(F,(sy,sx),(0,1));nr=np.roll(Rk,(sy,sx),(0,1));ni=np.roll(ids,(sy,sx),(0,1))
        other_lat=np.roll(lat,sy)
        A=np.radians(lat);B=np.radians(other_lat);dl=2*math.pi/W
        metric=2*R*np.arcsin(np.sqrt(np.clip(np.sin((A-B)/2)**2+np.cos(A)*np.cos(B)*math.sin(dl/2)**2,0,1)))
        score=(F-nh)/np.maximum(metric[:,None],1e-9)
        valid=land&~seed&(nr>=0)&(nr<Rk)&(F>nh)&np.roll(land,sy,0)&np.roll(land,sx,1)
        if sy==1:valid[0]=False
        else:valid[-1]=False
        better=valid&(score>best);route[better]=ni[better];best[better]=score[better]
to=route.ravel();interior=order[to[order]>=0]
assert np.all(rank[to[interior]]<rank[interior]);assert np.all(fill[to[interior]]<=fill[interior])
assert np.all(to[seedids]==-1) and len(interior)+len(seedids)==len(order)
# Assign terminal outlet IDs: coastal land-cell flat index+1; inland component IDs above N.
out=np.zeros(N,np.int32);out[np.flatnonzero(sea_seed.ravel())]=np.flatnonzero(sea_seed.ravel())+1
for i in np.flatnonzero(lake_seed.ravel()):
    neighbors=[int(lakes.flat[j]) for j in nb4(int(i)) if lakes.flat[j]>0]
    assert neighbors;out[i]=N+min(neighbors)
# Trace in topological order; count unit runoff potential only (each equal-area cell one unit).
acc=np.zeros(N,np.int32);acc[lf]=1
for i in order:
    j=to[i]
    if j>=0:out[i]=out[j]
for i in reversed(order):
    j=to[i]
    if j>=0:acc[j]+=acc[i]
assert np.all(out[lf]>0) and int(acc[seedids].sum())==int(lf.sum())
key,counts=np.unique(out[lf],return_counts=True)
basin_count=dict(zip(key.tolist(),counts.tolist()))
sea_keys=key[key<=N];lake_keys=key[key>N];top=sorted(sea_keys.tolist(),key=lambda x:basin_count[x],reverse=True)
# Independently validate every assigned outlet by reconstructing group counts from terminal contributions.
terminal={}
for i in seedids:terminal[int(out[i])]=terminal.get(int(out[i]),0)+int(acc[i])
assert terminal==basin_count
# Potential storage depressions, not predicted lakes. No flood volume used as water storage in runtime.
delta=np.zeros(N,np.int32);delta[lf]=fill[lf]-z[lf]
dep=wrap_labels(delta.reshape(H,W)>0);dep_ids,dep_counts=np.unique(dep[dep>0],return_counts=True)
dep_large=dep_ids[dep_counts*area>=1000]
dep_candidates=[]
for j in dep_large:
    cells=np.flatnonzero(dep.ravel()==j);lowest=int(cells[np.argmin(z[cells])]);dep_candidates.append({'id':int(j),'area_km2':round(len(cells)*area,1),'max_raise_m':int(delta[cells].max()),'low_cell':coord(lowest),'low_m':int(z[lowest]),'diagnostic_level_at_low_m':int(fill[lowest])})
dep_candidates.sort(key=lambda x:x['area_km2'],reverse=True)
# G01 south: sample mountain headwaters, group by terminal sea outlet, require a meaningful area.
# This is a screen for useful candidates, not a final river count or regional boundary.
g=np.array([[59,29],[69,34],[82,32],[93,29],[104,27],[113,31]])
X,Y=np.meshgrid(lon,lat);crest=np.interp(X,g[:,0],g[:,1])
source_mask=land&(X>=59)&(X<=113)&(Y<=crest)&(Y>=crest-7)&(raw>=1000)
group_sources=out.reshape(H,W)[source_mask];gkeys=np.unique(group_sources[group_sources<=N])
cands=[]
for a in gkeys:
    oi=int(a)-1;ox,oy=coord(oi)
    if not (45<=ox<=120 and 0<=oy<=30):continue
    if basin_count[int(a)]*area<5000:continue
    sidx=np.flatnonzero(source_mask.ravel()&(out==a));head=int(sidx[np.argmax(z[sidx])])
    path=[head];i=head
    while to[i]>=0:i=int(to[i]);path.append(i)
    assert i==oi and all(out[j]==a for j in path)
    cands.append({'outlet_id':int(a),'mouth_lon_lat':coord(oi),'head_lon_lat':coord(head),'head_elevation_m':int(z[head]),'area_km2':round(basin_count[int(a)]*area,1),'path_cells':len(path)})
cands.sort(key=lambda x:x['area_km2'],reverse=True)
# Cross-section north low point from WORLD38–39: identify actual 2D diagnostic behavior.
i=ix(82,32+math.degrees(490/R))
assert z[i]==250
lo={'lon_lat':coord(i),'raw_m':int(z[i]),'diagnostic_min_spill_m':int(fill[i]),'required_rise_m':int(delta[i]),'terminal_id':int(out[i]),'terminal_kind':'sea' if out[i]<=N else 'unassigned inland-water edge'}
toplist=[{'outlet_id':i,'mouth_lon_lat':coord(i-1),'area_km2':round(basin_count[i]*area,1)} for i in top[:20]]
# Actual grid connectivity/regression probes are inherited (not modified).
land_total=int(lf.sum());sea_total=int(sum(basin_count[int(i)] for i in sea_keys));lake_total=land_total-sea_total
summary={'status':'geometric diagnostic only, no precipitation, actual stream flow or permanent lakes; C7 bare-bed test only','elevation_grid_sha256':meta['integer_grid_sha256'],'routing':'eight neighbors, diagonals require both intervening cells land; periodic longitude; diagnostic fill not terrain','grid':[W,H],'cell_area_km2':area,'land_cells':land_total,'sea_terminal_cells':sea_total,'inland_water_terminal_cells':lake_total,'sea_outlet_ids':len(sea_keys),'inland_water_terminal_ids':len(lake_keys),'land_unassigned':0,'invalid_order_edges':0,'terminal_accumulation_sum':int(acc[seedids].sum()),'positive_fill_cells':int(np.count_nonzero(delta)),'potential_storage_patches_ge_1000km2':len(dep_large),'largest_storage_patches':dep_candidates[:15],'largest_sea_outlet_basins':toplist,'G01_north_low':lo,'G01_south_candidates':cands[:12],'G01_south_distinct_candidate_count':len(cands),'grid_output_hashes':{name:hashlib.sha256(a.tobytes()).hexdigest() for name,a in [('next_cell',to),('outlet_id',out),('accum_cells',acc),('diagnostic_spill_m',fill)]}}
(P/'watershed-review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
np.savez_compressed(P/'watershed-candidate.npz',next_cell=to.reshape(H,W),outlet_id=out.reshape(H,W),accum_cells=acc.reshape(H,W),diagnostic_spill_m=fill.reshape(H,W))
# Global map: large outlet basins, physical masks exact, smaller basins neutral.
# Use candidate flow-accumulation lines, never depict verified permanent rivers.
ny,nx=900,1800; la2=90-(np.arange(ny)+.5)*180/ny;lo2=-180+(np.arange(nx)+.5)*360/nx
iy=np.clip(((1-np.sin(np.radians(la2)))*H/2).astype(int),0,H-1);jx=((lo2+180)*W/360).astype(int)
sel=np.ix_(iy,jx)
rgb=np.zeros((H,W,3),np.uint8);rgb[:]=[211,229,234];rgb[land]=[230,225,206];rgb[lake]=[107,183,187]
# Major catchments >=15000 km²; colors are categorical, not values.
for i,n in basin_count.items():
    if n*area<15000:continue
    if i>N:c=(201,178,223)
    else:
        hue=((int(i)*0.61803398875)%1)*.62; c=tuple(round(x*255) for x in colorsys.hsv_to_rgb(hue,.26,.87))
    rgb.reshape(-1,3)[out==i]=c
bgrid=out.reshape(H,W)
boundary=(bgrid!=np.roll(bgrid,1,1))&(bgrid>0)&(np.roll(bgrid,1,1)>0);boundary[1:]|=(bgrid[1:]!=bgrid[:-1])&(bgrid[1:]>0)&(bgrid[:-1]>0)
large=np.zeros(N+1+int(lakes.max()),bool)
for i,n in basin_count.items():
    if n*area>=15000:large[i]=True
edges=boundary&large[bgrid]
rgb[edges]=(rgb[edges].astype(np.float32)*.74).astype(np.uint8)
# Main flow corridors threshold; antialias by mild dilation at review resolution for visibility.
upstream=acc.reshape(H,W)*area
channel=land&(upstream>=8000)
river=ndimage.maximum_filter(channel.astype(np.uint8),size=2,mode='wrap').astype(bool)&land
rgb[river]=[42,111,151]
# Large potential storage patches: show muted orange on non-channel land.
storage=np.isin(dep,dep_large)&land&~river;rgb[storage]=[200,145,95]
# C7 bedrock routing is diagnostic, not actual ice runoff. De-emphasize polar area connected to C7.
land_labels=wrap_labels(land);c7=land_labels.flat[ix(-6,-85.815)];polar=land_labels==c7;rgb[polar]=(rgb[polar].astype(float)*.40+np.array([224,230,233])*.60).astype(np.uint8)
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(15,9),facecolor='#f6f3ec')
fig.text(.05,.955,'LIVS  |  全世界の分水界・流域候補 01',size=24,weight='bold',color='#173c47')
fig.text(.05,.917,'標高・水深候補01の地形上で計算  •  水が集まる方向と流出口を確認（降水・流量未算定）',size=13,color='#536b70')
ax=fig.add_axes([.05,.21,.90,.67]);ax.imshow(rgb[sel],extent=[-180,180,-90,90],interpolation='nearest',aspect='equal')
ax.set_xticks(np.arange(-180,181,60));ax.set_yticks(np.arange(-90,91,30));ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.tick_params(labelsize=9);ax.grid(alpha=.17,color='white',linewidth=.7)
for label,x,y in [('C1',68,60),('C2',16,57),('C3',5,10),('C4',-114,53),('C5',-53,-12),('C6',88,-29),('C7',-6,-80)]:
    ax.text(x,y,label,ha='center',va='center',fontsize=12,weight='bold',color='#243339',path_effects=[withStroke(linewidth=3,foreground='#ffffffb0')])
for j,c in enumerate(cands[:3]):
    x,y=c['mouth_lon_lat'];ax.scatter([x],[y],s=45,facecolor='#f6f3ec',edgecolor='#17465b',linewidth=1.5,zorder=5)
    ax.annotate(f'G{j+1}',(x,y),xytext=(0,-12-8*(j%2)),textcoords='offset points',fontsize=10,ha='center',color='#134861',weight='bold',path_effects=[withStroke(linewidth=2,foreground='white')])
x,y=lo['lon_lat'];ax.scatter([x],[y],s=35,marker='D',color='#b9703e',edgecolor='white',zorder=6)
ax.text(-176,-86,'C7：基盤面の診断のみ。氷床流域は別検証',fontsize=9,color='#173c47',bbox=dict(fc='#f6f3ece8',ec='none',pad=3))
from matplotlib.patches import Patch
handles=[Patch(fc='#adc8a9',label='色の違い：独立大流域（15,000km²以上）'),Patch(fc='#e6e1ce',label='小流域'),Patch(fc='#2a6f97',label='集水経路候補'),Patch(fc='#c8915f',label='貯留低地候補'),Patch(fc='#6bb7bb',label='既存内陸水域'),Patch(fc='#c9b2df',label='内陸水域に終端する大流域')]
fig.legend(handles=handles,ncol=3,loc='lower left',bbox_to_anchor=(.049,.085),frameon=False,fontsize=11,columnspacing=2)
fig.text(.05,.038,'G1〜G3はG01南側の独立流出口候補。格子・広域地形による直線的な流域境界は未修正。河川・湖水位・国境は未確定。',fontsize=10,color='#536b70')
p=P/'LIVS-WORLD-WATERSHEDS-01.png';fig.savefig(p,dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
print(json.dumps({k:v for k,v in summary.items() if k not in ['largest_storage_patches','largest_sea_outlet_basins','grid_output_hashes']},ensure_ascii=False))

