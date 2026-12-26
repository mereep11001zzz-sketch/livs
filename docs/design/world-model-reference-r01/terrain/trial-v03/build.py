import numpy as np, json, csv, math, hashlib, heapq, subprocess
from pathlib import Path
from scipy import ndimage as nd
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib import font_manager
D=Path('/tmp/livs-w101-nature/docs/design');C=Path('/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design');O=Path('/tmp/livs-w103-terrain/trial-v03')
REV='dfdb08593ba1fd0f22d278876f67952019c9668c';R=1250.;F=2;H=1500;W=3000;A=4*np.pi*R*R/(H*W);Af=A/(F*F)
sha=lambda a:hashlib.sha256(a).hexdigest(); np_sha=lambda a:sha(a.tobytes())
paths=[C/'world-minashiro-r01/effective-atlas-candidate.npz',C/'world-minashiro-r01/island-patch.npz',C/'world-borders-r01/atlas-review.json',C/'world-cities-r01/urban-centers.tsv',C/'world-cities-r01/countries.tsv',D/'world-elevation-r01/elevation-candidate.npz',D/'world-water-terrain-r01/elevation-candidate.npz',D/'world-geography-structure-r01/zones.json',D/'world-elevation-r01/build-elevation.py']
source={str(p):sha(p.read_bytes()) for p in paths}
mf=json.load(open(D.parent.parent/'recovery-manifest.json')); lookup={a['path'][12:]:a['npz_sha256'] for a in mf['verified']}
for p in paths:
 if C in p.parents:
  b=p.read_bytes();blob=hashlib.sha1(f'blob {len(b)}\x00'.encode()+b).hexdigest();expect=subprocess.check_output(['git','-C',str(C.parent.parent),'ls-tree',REV,'docs/design/'+str(p.relative_to(C))],text=True).split()[2];assert blob==expect
 elif p.suffix=='.npz': assert source[str(p)]==lookup[str(p.relative_to(D))]
index=json.load(open(C/'world-borders-r01/atlas-review.json'))['id_grid_index'];atlas=np.load(paths[0])['territorial_index'];w71=np.load(paths[1]);z=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');raw=np.load(D/'world-elevation-r01/elevation-candidate.npz');h=z['height_m'].copy();land=z['landmask'].copy();sea=z['oceanmask'].copy();sl=tuple(slice(i,j) for i,j in zip(w71['crop'][::2],w71['crop'][1::2]));h[sl]=w71['height_m'];land[sl]=w71['landmask'];sea[sl]=w71['oceanmask']
hubs=list(csv.DictReader(open(C/'world-cities-r01/urban-centers.tsv'),delimiter='\t'));country={a['id']:a for a in csv.DictReader(open(C/'world-cities-r01/countries.tsv'),delimiter='\t')}
lon=(np.arange(W)+.5)*360/W-180;lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
selected=['N08','N06','N12','N15','N18','N21','N25','N28']
for x in hubs:
 if x['country_id'] in selected:
  i,j=divmod(int(x['cell_id']),W);assert atlas[i,j]==index.index(x['country_id']) and land[i,j] and abs(float(x['longitude'])-lon[j])<1e-5 and abs(float(x['latitude'])-lat[i])<1e-5
def repeat(a):return np.repeat(np.repeat(a,F,0),F,1)
def xyz(lon,lat):
 lo,la=np.broadcast_arrays(np.radians(lon),np.radians(lat));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
def nearest_dist(x,mask):
 if not mask.any():return np.full(x.shape[:-1],1e6)
 tree=cKDTree(x[mask]);d=tree.query(x.reshape(-1,3),workers=1)[0].reshape(x.shape[:-1]);return 2*R*np.arcsin(np.minimum(1,d/2))
def adj(m):
 a=np.zeros_like(m);a[1:]|=m[:-1];a[:-1]|=m[1:];a[:,1:]|=m[:,:-1];a[:,:-1]|=m[:,1:];return a
def route(mask,raw,sea_seed,border_seed,lake_seed,lats,lons):
 H,W=mask.shape;N=H*W;m=mask.ravel();h=raw.ravel();seeds=sea_seed|border_seed|lake_seed;assert np.any(seeds);fill=np.full(N,np.inf);to=np.full(N,-2,np.int32);kind=np.zeros(N,np.uint8);rank=np.full(N,-1,np.int32);term=np.full(N,-1,np.int32);heap=[]
 for k in np.flatnonzero(seeds.ravel()):
  fill[k]=h[k];to[k]=-1;kind[k]=1 if sea_seed.ravel()[k] else 2 if border_seed.ravel()[k] else 3;term[k]=k;heapq.heappush(heap,(fill[k],int(k)))
 def neighbors(k):
  y,x=divmod(k,W)
  for dy,dx in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]:
   yy,xx=y+dy,x+dx
   if not(0<=yy<H and 0<=xx<W):continue
   j=yy*W+xx
   if not m[j]:continue
   if dy and dx and not(m[y*W+xx] and m[yy*W+x]):continue
   dlat=math.radians(lats[yy]-lats[y]);dlon=math.radians(lons[xx]-lons[x])
   dist=2*R*math.asin(min(1,math.sqrt(math.sin(dlat/2)**2+math.cos(math.radians(lats[y]))*math.cos(math.radians(lats[yy]))*math.sin(dlon/2)**2)))
   yield j,max(dist,1e-8)
 r=0
 while heap:
  f,k=heapq.heappop(heap)
  if rank[k]>=0:continue
  rank[k]=r;r+=1;y,x=divmod(k,W)
  for j,_dist in neighbors(k):
   if not m[j] or rank[j]>=0:continue
   q=max(f,float(h[j]))
   if q<fill[j]:
    fill[j]=q;to[j]=k;kind[j]=kind[k];term[j]=term[k];heapq.heappush(heap,(q,j))
 assert r==m.sum() and np.all(to[m]>=-1)
 # Choose steepest actual-distance descending D8 neighbour on filled surface;
 # equal-level ties use strict flood rank and never cross a land-water diagonal corner.
 visited=np.flatnonzero(m)[np.argsort(rank[m])]
 for k in visited:
  if to[k]==-1:continue
  options=[((fill[k]-fill[j])/dist,(float(h[k])-float(h[j]))/dist,-rank[j],j) for j,dist in neighbors(k) if rank[j]<rank[k] and fill[j]<=fill[k]]
  assert options
  to[k]=max(options)[-1];kind[k]=kind[to[k]];term[k]=term[to[k]]
 ix=np.flatnonzero(to>=0);assert np.all(rank[ix]>rank[to[ix]]) and np.all(fill[ix]>=fill[to[ix]])
 acc=m.astype(np.int64)
 for k in np.flatnonzero(m)[np.argsort(rank[m])[::-1]]:
  if to[k]>=0:acc[to[k]]+=acc[k]
 assert acc[to==-1].sum()==m.sum()
 raw_up=int(np.count_nonzero(h[ix]<h[to[ix]]));raise_m=fill[m]-h[m]
 return {'next':to.reshape(H,W),'terminal_kind':kind.reshape(H,W),'terminal_idx':term.reshape(H,W),'accum':acc.reshape(H,W),'surface':np.where(m,fill,0).reshape(H,W),'raw_uphill_edges':raw_up,'fillmax':float(raise_m.max()),'fillcells':int(np.count_nonzero(raise_m>1e-7)),'seed_counts':{str(i):int(np.count_nonzero((to==-1)&(kind==i))) for i in [1,2,3]},'catchment_counts':{str(i):int(np.count_nonzero(m&(kind==i))) for i in [1,2,3]}}
def limit_slope(z,mask,locked,lats,lons,grade=.55):
 # Physical neighbour limits for this 2x local diagnostic resolution; not an actual cliff rule.
 hh,ww=mask.shape; a=z.astype(np.int32).ravel().copy(); mf=mask.ravel(); lock=locked.ravel()
 dx=np.floor(2*R*np.arcsin(np.cos(np.radians(lats))*np.sin(np.radians(lons[1]-lons[0])/2))*1000*grade).astype(int)
 dy=np.floor(R*np.abs(np.diff(np.radians(lats)))*1000*grade).astype(int)
 heap=[(int(a[k]),int(k)) for k in np.flatnonzero(mf)];heapq.heapify(heap)
 while heap:
  v,k=heapq.heappop(heap)
  if v!=a[k]:continue
  y,x=divmod(k,ww)
  adjj=([(k-ww,dy[y-1])] if y else [])+([(k+ww,dy[y])] if y<hh-1 else [])+([(k-1,dx[y])] if x else [])+([(k+1,dx[y])] if x<ww-1 else [])
  for j,d in adjj:
   if mf[j] and a[j]>v+d:
    assert not lock[j],(j,a[j],v+d)
    a[j]=v+d;heapq.heappush(heap,(int(a[j]),j))
 return a.reshape(hh,ww).astype(np.int16)
def quant(a):return {k:round(float(v),3) for k,v in zip(['min','p50','p90','p99','max'],np.quantile(a,[0,.5,.9,.99,1]))}
def metrics(z,m,lats,lons):
 M=z.astype(float);dy=R*np.abs(np.diff(np.radians(lats)))[:,None];dx=2*R*np.arcsin(np.cos(np.radians(lats))*np.sin(np.radians(lons[1]-lons[0])/2))[:,None]
 v=np.r_[(np.abs(np.diff(M,axis=0))/dy/1000)[m[1:]&m[:-1]],(np.abs(np.diff(M,axis=1))/dx/1000)[m[:,1:]&m[:,:-1]]]
 return {'elevation_m':quant(z[m]),'elevation_mean_m':round(float(z[m].mean()),3),'above_500m_pct':round(float((z[m]>500).mean()*100),3),'above_1500m_pct':round(float((z[m]>1500).mean()*100),3),'slope_percent':quant(v*100)}
reports=[];panels=[]
for id in ['N08','N12']:
 M=atlas==index.index(id);yi,xi=np.where(M);y0,y1,x0,x1=int(yi.min()-3),int(yi.max()+4),int(xi.min()-3),int(xi.max()+4);sl=(slice(y0,y1),slice(x0,x1));native=M[sl]
 m=repeat(native);base=repeat(h[sl]).astype(float);allland=repeat(land[sl]);ocean=repeat(sea[sl]);water=~(allland|ocean)
 lons=(np.arange(x0*F,x1*F)+.5)*360/(W*F)-180;lats=np.degrees(np.arcsin(1-2*(np.arange(y0*F,y1*F)+.5)/(H*F)));X,Y=np.meshgrid(lons,lats);geo=xyz(X,Y)
 coast=m&adj(ocean);border=m&adj(allland&~m);lake=m&adj(water);boundary=m&adj(~m)
 native_boundary=native&adj(~native);lock=repeat(native_boundary);shore_dist=nearest_dist(geo,coast|lake);seam_dist=nearest_dist(geo,border)
 # Source boundary lock is a compatibility seam, not a geologic boundary.
 shore_taper=np.sin(np.pi/2*np.clip(shore_dist/11,0,1))**1.4
 seam_taper=np.sin(np.pi/2*np.clip(seam_dist/18,0,1))**1.5
 hlock=np.zeros(m.shape,bool);hub_dims=[]
 selected_hubs=[]
 for q in hubs:
  if q['country_id']!=id:continue
  i,j=divmod(int(q['cell_id']),W);dy,dx=(i-y0)*F,(j-x0)*F;hlock[dy:dy+F,dx:dx+F]=True;selected_hubs.append((q,dy,dx))
 hub_taper=np.sin(np.pi/2*np.clip(nearest_dist(geo,hlock)/8,0,1))**1.4
 if id=='N08':
  component_full=np.zeros((H,W),np.int16);p=w71['crop'];component_full[p[0]:p[1],p[2]:p[3]]=w71['island_component'];comp=repeat(component_full[sl]);comp[~m]=0; counts={int(k):int((comp==k).sum()) for k in np.unique(comp[m])};order=sorted(counts,key=lambda k:-counts[k]);amps=[3500,2040,1150,125,125,125]
 else:
  native_comp,n=nd.label(native);comp=repeat(native_comp);counts={int(k):int((comp==k).sum()) for k in np.unique(comp[m])};order=sorted(counts,key=lambda k:-counts[k]);amps=[2240,1000,300]
 delta=np.zeros_like(base);ridgemask=np.zeros_like(m);ridge_params=[]
 for k,amp in zip(order,amps):
  cm=comp==k;yy,xx=np.where(cm);n=len(yy)
  # Inland medial ridgeline per latitude band; normalized profile combines several relief bands.
  # Select maximal native interior row distance; suppress abrupt row-to-row jitter.
  # Physical coast-distance and seam-distance derive from actual source boundaries.
  d=nd.distance_transform_edt(cm);rr=np.arange(yy.min(),yy.max()+1);cols=[]
  for i in rr:
   if cm[i].any():cols.append(np.argmax(d[i]))
   else:cols.append(np.nan)
  cols=np.asarray(cols,float);ok=~np.isnan(cols);cols=np.interp(rr,rr[ok],cols[ok]);cols=nd.gaussian_filter1d(cols,2.2)
  cc=np.rint(cols).astype(int);valid=cm[rr,cc]
  for j,i in enumerate(rr):
   if not valid[j]:
    near=np.flatnonzero(cm[i]);cc[j]=int(near[np.argmin(abs(near-cc[j]))]) if len(near) else cc[j]
  local=np.zeros_like(m);local[rr,cc]=cm[rr,cc];ridgemask|=local
  rdist=nearest_dist(geo,local)
  yn=(Y-lats[rr].min())/max(1e-9,lats[rr].max()-lats[rr].min())
  if id=='N08' and k==order[0]:
   profile=.30+.54*np.exp(-.5*((yn-.63)/.13)**2)+.17*np.exp(-.5*((yn-.25)/.16)**2)
  elif id=='N12' and k==order[0]:
   profile=.30+.68*np.exp(-.5*((yn-.23)/.18)**2)+.22*np.exp(-.5*((yn-.71)/.14)**2)
  else:profile=.42+.58*np.exp(-.5*((yn-.5)/.26)**2)
  width=13 if id=='N08' else 18; width=max(4,min(width, float(np.max(rdist[cm]))*.8))
  ridge=np.exp(-.5*(rdist/width)**2)
  # Non-periodic across the political border, continuous inside; multi-scale valley channels.
  folds=.84+.10*np.cos(np.radians(X*43+Y*31))+.06*np.cos(np.radians(X*91-Y*51))
  upper=(.16+.84*ridge)*profile*folds*amp
  delta[cm]=upper[cm]
  ridge_params.append({'component':k,'fine_cells':n,'design_uplift_scale_m':amp,'ridge_seed_count':int(local.sum()),'ridge_width_km':width})
 delta*=shore_taper*seam_taper*hub_taper;lock|=hlock;delta[lock|~m]=0
 preliminary=np.rint(base+delta).astype(np.int16)
 r0=route(m,preliminary,coast,border,lake,lats,lons)
 # Shape local drainage-aligned grooves only where raised terrain exists. This is a geometric proxy.
 rawcarve=np.minimum(delta*.35,np.maximum(0,np.log2(np.maximum(1,r0['accum'])/16))*30)
 carve=nd.gaussian_filter(rawcarve.astype(float),.85);carve=np.minimum(carve,delta*.35);carve[lock|~m]=0
 candidate=np.rint(base+delta-carve).astype(np.int16);candidate[lock|~m]=base[lock|~m].astype(np.int16)
 before_slope_limit=candidate.copy()
 candidate=limit_slope(candidate,m,lock,lats,lons)
 assert np.all(candidate[m]>=base[m]) and np.array_equal(candidate[lock],base[lock])
 pruned=int(np.count_nonzero(before_slope_limit!=candidate));max_pruned=int(np.max(before_slope_limit.astype(int)-candidate.astype(int)))
 r=route(m,candidate,coast,border,lake,lats,lons);rb=route(m,base,coast,border,lake,lats,lons)
 assert np.array_equal(candidate[~m],base[~m]) and np.array_equal(candidate[lock],base[lock]) and np.all(candidate[m]>0)
 assert m.sum()==native.sum()*F*F and np.array_equal(m.reshape(native.shape[0],F,native.shape[1],F).all((1,3)),native)
 for q,dy,dx in selected_hubs:
  assert np.all(candidate[dy:dy+F,dx:dx+F]==base[dy:dy+F,dx:dx+F]);hub_dims.append({'hub_id':q['hub_id'],'source_lon':float(q['longitude']),'source_lat':float(q['latitude']),'native_height_unchanged_m':int(base[dy,dx])})
 de=candidate-base;assert np.count_nonzero(de[~m])==0
 # Candidate is a new detail layer; original rasters never changed.
 p=O/f'{id}-detail-candidate.npz';np.savez_compressed(p,crop_native=np.array([y0,y1,x0,x1]),subdivision=np.int16(F),mask=m,baseline_repeated_m=base.astype(np.int16),candidate_m=candidate,height_delta_m=de.astype(np.int16),locked_mask=lock,ridge_seed_mask=ridgemask,coast_seed=coast,border_seed=border,lake_seed=lake,diagnostic_next_cell=r['next'],diagnostic_terminal_kind=r['terminal_kind'],diagnostic_terminal_idx=r['terminal_idx'],diagnostic_accum_cells=r['accum'],diagnostic_fill_surface_m=r['surface'].astype(np.float32))
 bmetrics=metrics(base,m,lats,lons);cm=metrics(candidate,m,lats,lons); assert cm['slope_percent']['max']<=55.001
 maxp=np.unravel_index(np.argmax(np.where(m,candidate,-32768)),candidate.shape);oldmax=raw['height_m'][M].max()
 summary={'id':id,'country_name':country[id]['country_ja'],'crop_native':[y0,y1,x0,x1],'native_cells':int(native.sum()),'fine_land_cells':int(m.sum()),'fine_cell_area_km2':Af,'native_area_km2':float(native.sum()*A),'candidate_area_km2':float(m.sum()*Af),'W51_source_max_m':int(oldmax),'before':bmetrics,'candidate':cm,'highest_candidate_lonlat':[float(lons[maxp[1]]),float(lats[maxp[0]])],'modified_cells':int(np.count_nonzero(de)),'slope_limit_pct_diagnostic':55,'slope_relaxation_affected_cells':pruned,'slope_relaxation_max_lowering_m':max_pruned,'locked_parent_boundary_cells':int(repeat(native_boundary).sum()),'locked_detail_cells':int(lock.sum()),'max_uplift_m':int(de.max()),'route_baseline':{q:rb[q] for q in ['raw_uphill_edges','fillmax','fillcells','seed_counts','catchment_counts']},'route_candidate':{q:r[q] for q in ['raw_uphill_edges','fillmax','fillcells','seed_counts','catchment_counts']},'route_all_cells_assigned_no_cycles_no_filled_uphill':True,'route_method':'D8 geographic steepest descent of priority-filled diagnostic height; diagonal requires both intervening cells land, flat ties by flood rank','accumulation_conserved':True,'route_terminal_kind_legend':{'1':'ocean contact','2':'cross-border handoff unresolved, not sea','3':'existing inland water contact'},'preserved_hubs':hub_dims,'ridge_parameters':ridge_params,'container_sha256':sha(p.read_bytes()),'detail_height_sha256':np_sha(candidate),'status':'design candidate; real erosion/river discharge, biome climate feedback and border-region continuity not solved'}
 reports.append(summary);panels.append((summary,m,base,candidate,r,allland,lons,lats,maxp))
 print(id,summary['before'],summary['candidate'],summary['route_candidate'])
# Basic sampling of additional continental European candidates, unchanged.
additional=[]
for id in ['N10','N11','N13','N14']:
 m=atlas==index.index(id);y,x=np.where(m);area=len(y)*A;assert abs(area-float(country[id]['land_km2']))<.00051;hh=h[m];q=[j for j in hubs if j['country_id']==id];assert all(atlas[divmod(int(i['cell_id']),W)]==index.index(id) for i in q)
 additional.append({'id':id,'name_ja':country[id]['country_ja'],'name_en':country[id]['country_en'],'land_area_km2':area,'latitude_minmax':[float(lat[y.max()]),float(lat[y.min()])],'longitude_minmax':[float(lon[x.min()]),float(lon[x.max()])],'height_m':quant(hh),'population_candidate':int(country[id]['population']),'hubs':[{'id':j['hub_id'],'name_ja':j['name_ja'],'lon':float(j['longitude']),'lat':float(j['latitude']),'capital_adopted':False} for j in q]})
assert source=={str(p):sha(p.read_bytes()) for p in paths}
doc={'revision':REV,'status':'separate local terrain detail candidate; no change to global coarse terrain, geography, borders, or original world files','reference_urls':{'Japan GSI Fuji 3776m as real-world scale only':'https://www.gsi.go.jp/WNEW/PRESS-RELEASE/keikaku61003.html','GSI mountain inventory morphology':'https://maps.gsi.go.jp/3d/mountain/mountain.html','Norway NVE survey and Galdhopiggen 2469 as scale only':'https://publikasjoner.nve.no/rapport/2021/rapport2021_31.pdf#page=85','SSB mapping authority geography':'https://www.ssb.no/en/befolkning/artikler-og-publikasjoner/_attachment/225814?_ts=14d005aeb20#page=8'},'source_hashes_before_after_equal':True,'sources':source,'deficit_diagnosis':['W51 600x300 coarse interpolated to 3000x1500; G02 only strengthens ocean trench, not terrestrial arc','142E/37N 450m broad Gaussian is insufficient to form island ridges','G03 old European mountain guide is central/south, no dedicated northern Scandinavian ridge','coast-distance taper at 24km and land shoreline cap 40m suppress narrow islands/peninsulas','W71 changed island outline and routing locally; it did not solve mountain terrain'],'candidate_records':reports,'additional_Europe_no_terrain_change':additional,'original_hubs_checked':37,'changed_hub_native_elevations':0,'limits':['Subcell subdivision 2x2 equal-area cells is local design only; no actual river data or erosion model','Source coast/political boundary/hub parent cells locked to preserve continuity; border handoffs unresolved','55 percent nearest-neighbour diagnostic grid slope cap is a provisional small-scale screening parameter, not a real cliff limit; trial-v01 revealed 140 percent steps on N12 narrow high-latitude subcells','Ridge amplitude and route paths are fictional test parameters, not real summit or river measurements','W58 climate, W64 soils, W65 resource conditions are stale for changed terrain; recalculate local climate/water/soil/resources, then transport/urban suitability before promotion','N12 border-crossing geology must be jointly verified across neighbouring countries; no border clipping accepted as final physical ridge','No marine/cross-border infrastructure verified and no species/biome acceptance']}
(O/'terrain-review.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
md=['# WORLD103 N08/N12 地形不足の診断と局地詳細候補','','地球の実在地形は標高スケール参照のみ。既存LIVS原本の国境・海岸・面積・都市座標・W51/W60世界粗格子は変更なし。','', '## 原因']+['- '+x for x in doc['deficit_diagnosis']]+['','## 候補比較','| 国 | 旧最高標高 | 候補最高標高 | 500m超旧→候補 | 1500m超旧→候補 | 細分面積 | 河川出口仮診断 |','|---|---:|---:|---:|---:|---:|---|']
for q in reports:
 a,b=q['before'],q['candidate'];t=q['route_candidate']['catchment_counts'];md.append(f"| {q['id']} {q['country_name']} | {a['elevation_m']['max']:.0f}m | {b['elevation_m']['max']:.0f}m | {a['above_500m_pct']:.1f}→{b['above_500m_pct']:.1f}% | {a['above_1500m_pct']:.1f}→{b['above_1500m_pct']:.1f}% | {q['candidate_area_km2']:,.2f} km² | 海岸 {t['1']:,}・国境 {t['2']:,}・内水 {t['3']:,}セル |")
md+=['','全セルを海岸/内水/未検証の越境ハンドオフへ分配。充填面の逆勾配・循環・累積損失なし。生標高の逆勾配は貯留/地形調整が必要であり、実河川の合格ではない。','', '### 追加欧州4か国（原本のみ）']
for x in additional:md.append(f"- {x['id']} {x['name_ja']}：面積 {x['land_area_km2']:,.0f} km²、標高 {x['height_m']['min']:.0f}〜{x['height_m']['max']:.0f}m、人口候補 {x['population_candidate']:,}。")
md+=['','## 未確認・採用前の依存']+['- '+x for x in doc['limits']]+['','## 実在資料（標高目安のみ）']+['- '+k+'：'+v for k,v in doc['reference_urls'].items()]
(O/'terrain-review.md').write_text('\n'.join(md)+'\n')
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name()
fig,ax=plt.subplots(2,3,figsize=(14,10),layout='constrained')
for i,(q,m,base,cand,r,ll,lons,lats,maxp) in enumerate(panels):
 norm=Normalize(0,3500);cm=plt.get_cmap('terrain')
 for j,(z,title) in enumerate([(base,'元格子'),(cand,'局地詳細候補')]):
  arr=np.zeros(m.shape+(3,),float);arr[:]=[.78,.87,.92];arr[ll]=[.72,.74,.68];arr[m]=cm(norm(z[m]))[:,:3]
  ax[i,j].imshow(arr,origin='upper',interpolation='nearest');ax[i,j].set_title(f"{q['id']} {q['country_name']} | {title} {z[m].max():.0f}m",fontproperties=font);ax[i,j].set_xticks([]);ax[i,j].set_yticks([])
  if j==1:ax[i,j].scatter(maxp[1],maxp[0],s=20,c='red',edgecolors='white',linewidths=.7)
  ax[i,j].axhline(maxp[0],color='#a83f34',lw=.6,ls='--')
 j=maxp[0];x=np.arange(len(lons));mask=m[j];b=np.where(mask,base[j],np.nan);c=np.where(mask,cand[j],np.nan)
 ax[i,2].plot(lons,b,color='#64748b',label='元格子');ax[i,2].plot(lons,c,color='#b65231',label='詳細候補');ax[i,2].set_ylim(0,3600);ax[i,2].set_xlabel('経度（°）');ax[i,2].set_ylabel('標高（m）');ax[i,2].set_title('赤点の緯線断面');ax[i,2].legend(loc='upper right');ax[i,2].grid(alpha=.25)
fig.suptitle('WORLD103｜元領域を保持した山地・起伏の局地候補（未採用）',fontproperties=font,fontsize=18)
fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0,3500),cmap=plt.get_cmap('terrain')),ax=ax[:,:2].ravel().tolist(),orientation='horizontal',shrink=.8,label='Elevation (m), diagnostic terrain candidate')
fig.savefig(O/'terrain-comparison.png',dpi=155,facecolor='#f8fafb');plt.close(fig)
print('additional Europe',additional)
