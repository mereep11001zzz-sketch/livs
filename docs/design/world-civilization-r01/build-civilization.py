#!/usr/bin/env python3
"""WORLD66: fictional civilizational starting regions and geometric early exchange corridor hypotheses.
No historical event, ethnicity, city, navigability, food output or border established."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy import ndimage as ndi,sparse
from scipy.sparse.csgraph import dijkstra
P=Path(__file__).resolve().parent;D=P.parent
r=np.load(D/'world-resources-r01/resources-candidate.npz')
w=np.load(D/'world-water-terrain-r01/routed/watershed-candidate.npz')
e=np.load(D/'world-water-terrain-r01/elevation-candidate.npz')
L=r['landmask'];O=r['oceanmask'];h=e['height_m'];out=w['outlet_id'];H,W=L.shape;R=1250;A=4*np.pi*R*R/L.size
assert np.array_equal(L,e['landmask']) and np.array_equal(O,e['oceanmask'])
assert hashlib.sha256(out.tobytes()).hexdigest()=='50b9de1a2e74f22b63bd1c764af844b2a409e8f94a3c6e2e1ae4181ab28fda69'
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
farm=r['agricultural_settlement_context'].astype(bool);irrig=r['irrigation_context'].astype(bool)
main=r['mainland_reporting']; coast=r['coastal_settlement_context'].astype(bool)
# Actual basin-level selection, distinct hydrologic outlet IDs. Geographic labels descriptive only.
specs=[
('CV01','C1西部・山麓流域',1144908,1,'雨水と水利の複合',None),
('CV02','C1南西・大河川平野',1994070,1,'河川・灌漑候補',None),
('CV03','C1南中央・大河川平野',1622184,1,'雨水農耕と河川',None),
('CV04','C1南東・季節雨流域',1553365,1,'季節雨と水辺',None),
('CV05','C1東部・大河川上中流',803546,1,'農耕と河口交流',None),
('CV06','C2西南・河川沿岸',727557,2,'小流域と沿岸',None),
('CV07','C2南東・内海沿岸',937736,2,'季節水利と内海',None),
('CV08','C3北方へ流れる大河',1099563,3,'流域の農耕・水利',None),
('CV09','C3東部・高地からの河川',2527778,3,'高地・河川',None),
('CV10','C3西部・熱帯沿岸流域',2053399,3,'水辺・森林資源',None),
('CV11','C4中央・大平原河川',1191714,4,'平原の農耕・河川',None),
('CV12','C4東部・沿岸流域',606990,4,'季節水利・海岸交流',None),
('CV13','C5北部・熱帯大河流域',1911978,5,'河川・森林',None),
('CV14','C5南部・平原へ続く流域',3532046,5,'雨水農耕・水利',None),
('CV15','C6南部・季節河川流域',3653192,6,'季節水利・草原',None),
('CV16','C6北部・沿岸流域',2843178,6,'季節水利・沿岸',None),
]
# Core cell is a location example within basin, not extent/actual location of ancient settlement.
support=ndi.uniform_filter(farm.astype(np.float32),9,mode=('nearest','wrap'))
nodes=[]
for id,label,b,c,kind,_ in specs:
 mask=(out==b)&(main==c)&L;valid=mask&farm
 assert valid.any(),(id,b)
 v=np.flatnonzero(valid);i=v[np.argmax(support.ravel()[v])];y,x=divmod(int(i),W)
 nodes.append(dict(id=id,label=label,kind=kind,basin_id=b,continent='C'+str(c),cell_id=int(i),lon_lat=[float(lon[x]),float(lat[y])],height_m=int(h[y,x]),basin_land_km2=round(float((out[L]==b).sum()*A),2),rainfed_water_context_km2=round(float(valid.sum()*A),2),water_limited_near_water_km2=round(float((mask&irrig).sum()*A),2),proven_water_supply=False,settlement_established=False))
# East island: separately represent local island development and maritime exchange, no forced mainland derivation.
yy,xx=np.meshgrid(lat,lon,indexing='ij')
island=(main==0)&L&farm&(xx>125)&(xx<140)&(yy>27)&(yy<44)
assert island.any()
v=np.flatnonzero(island);i=v[np.argmax(support.ravel()[v])];y,x=divmod(int(i),W)
b=int(out[y,x])
nodes.append(dict(id='CV17',label='C1東方・島嶼の水辺',kind='島内の農耕・海上交流',basin_id=b,continent='東方島嶼',cell_id=int(i),lon_lat=[float(lon[x]),float(lat[y])],height_m=int(h[y,x]),basin_land_km2=round(float((out[L]==b).sum()*A),2),rainfed_water_context_km2=round(float(((out==b)&farm&L).sum()*A),2),water_limited_near_water_km2=round(float(((out==b)&irrig&L).sum()*A),2),proven_water_supply=False,settlement_established=False))
assert len({n['basin_id'] for n in nodes})==len(nodes)
# Coarse center samples. Keep water and land separate; 4-neighbor avoids diagonal corner shortcuts.
# Land path cost: length multiplied by provisional rise/height penalties. Not travel hours or verified roads.
# Coastal exploration allows ocean within 8 coarse grid cells of land, not an asserted ancient ship reach.
S=5;HH,WW=H//S,W//S;sy=np.arange(HH)*S+S//2;sx=np.arange(WW)*S+S//2
lc=L[np.ix_(sy,sx)];oc=O[np.ix_(sy,sx)];hc=h[np.ix_(sy,sx)].astype(float)
la=lat[sy];lo=lon[sx];sea=oc&ndi.maximum_filter(lc.astype(np.uint8),size=17,mode=('nearest','wrap')).astype(bool)
landids=np.flatnonzero(lc);nsize=HH*WW
def graph(allow_sea):
 allowed=lc|(sea if allow_sea else False);ii=[];jj=[];dd=[];grid=np.arange(nsize).reshape(HH,WW)
 for dy,dx in [(1,0),(0,1)]:
  nxt=np.roll(grid,(-dy,-dx),(0,1));valid=allowed&np.roll(allowed,(-dy,-dx),(0,1))
  if dy:valid[-1]=False
  wdist=(np.abs(la-np.roll(la,-1))*np.pi*R/180)[:,None]+np.zeros((HH,WW)) if dy else (np.cos(np.radians(la))*np.pi*R/180*360/WW)[:,None]+np.zeros((HH,WW))
  hn=np.roll(hc,(-dy,-dx),(0,1));ln=np.roll(lc,(-dy,-dx),(0,1));both=lc&ln
  # No land connections over high mountain cores; shoreline crossing is just an approach candidate.
  valid &= ~(both&((hc>3500)|(hn>3500)))
  cost=wdist*np.where(both,1+np.abs(hn-hc)/400+np.maximum(hc,hn).clip(0)/2000,1.65)+np.where(lc!=ln,12,0)
  a=grid[valid];b=nxt[valid];c=cost[valid];ii.extend([a,b]);jj.extend([b,a]);dd.extend([c,c])
 return sparse.csr_matrix((np.concatenate(dd),(np.concatenate(ii),np.concatenate(jj))),shape=(nsize,nsize))
graphs={False:graph(False),True:graph(True)}
def snap(n):
 y,x=divmod(n['cell_id'],W);yy0=y//S;xx0=x//S;choices=[]
 for j in range(max(0,yy0-2),min(HH,yy0+3)):
  for k in range(max(0,xx0-2),min(WW,xx0+3)):
   if lc[j,k] and hc[j,k]<3500:choices.append(((sy[j]-y)**2+(sx[k]-x)**2,j*WW+k))
 assert choices,n
 return min(choices)[1]
M={n['id']:n for n in nodes}
for n in nodes:
 n['coarse_cell']=snap(n)
pairs=[('CV01','CV02',False),('CV02','CV03',False),('CV03','CV04',False),('CV04','CV05',False),('CV06','CV07',True),('CV01','CV07',True),('CV07','CV08',True),('CV08','CV09',False),('CV08','CV10',False),('CV11','CV12',False),('CV13','CV14',False),('CV15','CV16',False),('CV05','CV17',True),('CV11','CV13',True)]
routes=[]
for a,b,mixed in pairs:
 start=M[a]['coarse_cell'];end=M[b]['coarse_cell'];ds,pre=dijkstra(graphs[mixed],indices=start,return_predecessors=True)
 if not np.isfinite(ds[end]):
  routes.append(dict(a=a,b=b,mode='coastal' if mixed else 'land',status='no coarse route',points=[]));continue
 path=[end]
 while path[-1]!=start:
  v=int(pre[path[-1]]);assert v>=0 and v not in path;path.append(v)
 path=path[::-1];y,x=np.divmod(path,WW)
 assert (lc[y,x]|(sea[y,x] if mixed else False)).all()
 assert all(abs(i-j)==1 or abs(i-j)==WW or (i//WW==j//WW and abs(i-j)==WW-1) for i,j in zip(path,path[1:]))
 p=np.stack([lo[x],la[y]],1);phi=np.radians(p[:,1]);lam=np.radians(p[:,0]);dist=2*R*np.arcsin(np.sqrt(np.clip(np.sin(np.diff(phi)/2)**2+np.cos(phi[:-1])*np.cos(phi[1:])*np.sin(np.diff(lam)/2)**2,0,1)))
 routes.append(dict(a=a,b=b,mode='coastal' if mixed else 'land',status='geometric candidate',length_km=round(float(dist.sum()),1),sea_cells=int((~lc[y,x]).sum()),points=np.round(p,5).tolist()))
report=dict(status='design candidate only; no established history, settlement, route, nation or people',source_W65='c5aa037c196769f2537287feac19c307c2cf550b',source_hashes={'land':hashlib.sha256(L.tobytes()).hexdigest(),'outlet':hashlib.sha256(out.tobytes()).hexdigest(),'farm_context':hashlib.sha256(farm.tobytes()).hexdigest()},nodes=nodes,routes=routes,route_grid=[WW,HH],route_rule='coarse center sample, 4-neighbor; land >3500m excluded; mixed routes permit only ocean near land in 17x17 coarse window; land distance/rise/height penalty, crossing penalty; neither actual road nor sea navigation',epochs=['独立した地域生活と食料生産','河川・沿岸交流と集落の増加','都市・地域制度の成立','広域交易と政治的結合・分裂','工業・技術・交通の発達','現代の多極的な国・都市'])
(P/'civilization-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for n in nodes:print(n['id'],n['label'],[round(q,1) for q in n['lon_lat']],n['height_m'],n['rainfed_water_context_km2'],n['water_limited_near_water_km2'])
for q in routes:print(q['a'],q['b'],q['status'],q.get('length_km'),q.get('sea_cells'))
