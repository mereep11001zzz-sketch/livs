import numpy as np, json, csv, math, hashlib, subprocess
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib import font_manager
C=Path('/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design');D=Path('/tmp/livs-w101-nature/docs/design');O=Path('/tmp/livs-w102-geography')
ids=['N08','N06','N12','N15','N18','N21','N25','N28']
sha=lambda a:hashlib.sha256(a).hexdigest()
fixed=['world-borders-r01/atlas-candidate.npz','world-borders-r01/atlas-review.json','world-minashiro-r01/island-patch.npz','world-minashiro-r01/nature-patch.npz','world-minashiro-r01/effective-atlas-candidate.npz','world-minashiro-r01/island-review.json','world-minashiro-r01/nature-review.json','world-cities-r01/urban-centers.tsv','world-cities-r01/countries.tsv']
prov={}
for p in fixed:
 f=C/p;b=f.read_bytes();git=hashlib.sha1(f'blob {len(b)}\x00'.encode()+b).hexdigest();expected=subprocess.check_output(['git','-C',str(C.parent.parent),'ls-tree','a66101e','docs/design/'+p],text=True).split()[2];assert git==expected,(p,git,expected);prov[p]={'sha256':sha(b),'git_blob':git,'revision':'a66101ec4055a737f440addcd0ae17aaad8fd29a'}
manifest=json.load(open(D.parent.parent/'recovery-manifest.json')); re={q['path'][12:]:q for q in manifest['verified']}
natural=['world-elevation-r01/elevation-candidate.npz','world-water-terrain-r01/elevation-candidate.npz','world-climate-fronts-r01/balanced/climate-candidate.npz','world-soil-r01/soil-candidate.npz','world-resources-r01/resources-candidate.npz']
for p in natural:
 f=D/p; b=f.read_bytes();r=re[p];assert sha(b)==r['npz_sha256'];prov[p]={'sha256':sha(b),'recovery_baseline':manifest['baseline'],'baseline_evidence':r['baseline_evidence']}
r=json.load(open(C/'world-borders-r01/atlas-review.json'));index=r['id_grid_index'];old=np.load(C/'world-borders-r01/atlas-candidate.npz')['territorial_index'];atlas=np.load(C/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];assert sha(atlas.tobytes())==json.load(open(C/'world-minashiro-r01/island-review.json'))['candidate_hashes']['atlas']
P=np.load(C/'world-minashiro-r01/island-patch.npz');N=np.load(C/'world-minashiro-r01/nature-patch.npz');y0,y1,x0,x1=P['crop'];sl=(slice(y0,y1),slice(x0,x1));assert np.array_equal(P['crop'],N['crop'])
z0=np.load(D/natural[0]);z=np.load(D/natural[1]);cl=np.load(D/natural[2]);soil=np.load(D/natural[3]);res=np.load(D/natural[4]);h=z['height_m'].copy();L=z['landmask'].copy();h[sl]=P['height_m'];L[sl]=P['landmask'];H,W=h.shape;R=1250;A=4*math.pi*R*R/(H*W)
lon=(np.arange(W)+.5)*360/W-180; lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
base_L=z0['landmask'];base_h=np.where(base_L,z0['height_m'],0).reshape(H//5,5,W//5,5).mean((1,3))/np.maximum(cl['land_fraction'],1e-12)
country={x['id']:x for x in csv.DictReader(open(C/'world-cities-r01/countries.tsv'),delimiter='\t')};hubs=list(csv.DictReader(open(C/'world-cities-r01/urban-centers.tsv'),delimiter='\t'))
patchkeys={'capacity_mm':'soil_capacity_mm','vegetation_potential':'vegetation_potential','water_overlay':'water_overlay','rainfed':'rainfed','water_limited':'water_limited','irrigation_context':'irrigation_context','forest_potential':'forest_potential','grazing_potential':'grazing_potential','agricultural_settlement_context':'agricultural_settlement_context','prospect_bits':'prospect_bits','coast_near':'coast_near','waterbody_near':'waterbody_near','drainage_near':'drainage_near'}
fields=['rainfed','water_limited','irrigation_context','forest_potential','grazing_potential','agricultural_settlement_context','prospect_bits','coast_near','waterbody_near','drainage_near','water_overlay']
def summary(x):return {k:round(float(v),5) for k,v in zip(['min','p10','median','mean','p90','max'],[np.min(x),*np.quantile(x,[.1,.5]),np.mean(x),np.quantile(x,.9),np.max(x)])}
def counts(x): return {str(int(k)):int(v) for k,v in zip(*np.unique(x,return_counts=True))}
def interval(xs):
 q=np.sort(np.unique(xs)); gaps=np.diff(np.r_[q,q[0]+W]);n=int(np.argmax(gaps)); a=int(q[(n+1)%len(q)]);b=int(q[n]);span=int((b-a)%W)+1
 return a,b,span
rows=[]; maps=[]; patch_islands=[]; n08=atlas==index.index('N08')
for id in ids:
 i=index.index(id);m=atlas==i; old_n=int(np.count_nonzero(old==i)); y,x=np.where(m);n=len(y);assert np.all(L[m]); assert old_n==n or id=='N08';a,b,span=interval(x);yl,yu=int(y.min()),int(y.max()); yy=y//5;xx=x//5
 inside=(y>=y0)&(y<y1)&(x>=x0)&(x<x1);zv=h[m];t=cl['temperature'][:,yy,xx].astype(np.float32)-.006*(zv-base_h[yy,xx]).astype(np.float32);p=cl['precip'][:,yy,xx].astype(np.float32)
 if id=='N08': assert inside.all();t=N['temperature_seasonal_C'][:,y-y0,x-x0];p=N['precip_seasonal_mm'][:,y-y0,x-x0]
 else: assert not np.any(inside & (old[y,x]!=atlas[y,x]))
 cap=soil['capacity_mm'][m] if id!='N08' else N['soil_capacity_mm'][y-y0,x-x0]
 veg=soil['vegetation_potential'][m] if id!='N08' else N['vegetation_potential'][y-y0,x-x0]
 context={}
 for f in fields:
  v=res[f][m] if id!='N08' else N[patchkeys[f]][y-y0,x-x0]
  nn=int(np.count_nonzero(v));context[f]={'cells':nn,'km2':round(nn*A,6),'pct_land':round(nn*100/n,5)}
  if f in ['water_overlay','prospect_bits']:context[f]['code_counts']=counts(v)
 hs=[]
 for q in hubs:
  if q['country_id']!=id:continue
  hy,hx=divmod(int(q['cell_id']),W); assert atlas[hy,hx]==i and L[hy,hx];assert abs(float(q['longitude'])-lon[hx])<.00001 and abs(float(q['latitude'])-lat[hy])<.00001
  component=int(P['island_component'][hy-y0,hx-x0]) if id=='N08' else None
  hs.append({'id':q['hub_id'],'name_ja':q['name_ja'] or None,'name_en':q['name_en'] or None,'cell_id':int(q['cell_id']),'lon':float(q['longitude']),'lat':float(q['latitude']),'height_m':int(h[hy,hx]),'island_component':component,'population':int(q['center_population']),'catchment_urban_total':int(q['catchment_urban_total']),'primary':q['primary']=='True','capital_adopted':q['capital_adopted']=='True','water_supply_verified':q['water_supply_verified']=='True','road_or_port_verified':q['road_or_port_verified']=='True','upstream_context_flags':{k:q[k]=='True' for k in ['river_or_lake_context','coastal_context','rainfed_context']}})
 area=n*A;assert abs(area-float(country[id]['land_km2']))<=.00051,(id,area,country[id]['land_km2']);assert len(hs)==int(country[id]['hub_count'])
 row={'id':id,'name_ja':country[id]['country_ja'],'name_en':country[id]['country_en'],'raw_atlas_cells':old_n,'effective_land_cells':n,'area_km2':round(area,6),'area_matches_city_country_ledger':True,'longitude_bounds_centers':[float(lon[a]),float(lon[b])],'longitude_wraps':a>b,'longitude_span_deg':span*360/W,'latitude_bounds_centers':[float(lat[yu]),float(lat[yl])],'height_m':summary(zv),'seasonal_mean_temp_C':[round(float(v),3) for v in t.mean(1)],'seasonal_mean_precip_mm_model_interval':[round(float(v),3) for v in p.mean(1)],'annual_precip_mm_model_year':summary(p.sum(0)),'soil_capacity_mm':summary(cap),'vegetation_code_counts':counts(veg),'resource_context':context,'population_candidate':int(country[id]['population']),'hubs':hs,'scope': 'W71 local nature patch under fixed W58 forcing; no global rerun' if id=='N08' else 'W60 nature elevation; W58 coarse climate + W62 lapse correction; W64 soil/W65 resources; effective W71 atlas'}
 rows.append(row)
 # true data crop, longitude periodic; display native pixel geometry
 mx=np.arange(a-4,a+span+4)%W;my=np.arange(max(0,yl-4),min(H,yu+5)); mask=m[np.ix_(my,mx)];hh=h[np.ix_(my,mx)];ll=L[np.ix_(my,mx)]
 maps.append((row,mx,my,mask,hh,ll))
 if id=='N08':
  for c in json.load(open(C/'world-minashiro-r01/island-review.json'))['new_islands']:
   cid=c['component'];cm=(P['island_component']==cid)&N['island_mask'];cells=int(cm.sum());assert cells==c['cells'];patch_islands.append({**c,'hubs':[v['id'] for v in hs if v['island_component']==cid]})
  assert sum(c['cells'] for c in patch_islands)==n
  assert all(v['island_component']>0 for v in hs)
doc={'status':'regional geography design candidates, not accepted real infrastructure; no new mountain/river geometry generated','base_revision':'a66101ec4055a737f440addcd0ae17aaad8fd29a','native_grid':[H,W],'climate_grid':[H//5,W//5],'equal_area_cell_km2':A,'radius_km':R,'source_provenance':prov,'countries':rows,'N08_islands':patch_islands,'gaps':['国境・主都市候補の正式採用なし','標高はW60粗格子候補、山・谷・河川の詳細造形や実流量未検証','気候はW58比較候補（四季モデル区間・実暦換算不可）','N08全球気候・海流再計算未実施','水・地質・生態・農地は潜在条件であって実供給/埋蔵/耕作/輸送の確認ではない','都市候補の首都採用・給水・道路港の実在確認は未済']}
(O/'geography.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
with open(O/'geography.csv','w',encoding='utf-8-sig',newline='') as f:
 fields0=['id','name_ja','name_en','raw_atlas_cells','effective_land_cells','area_km2','elevation_min_m','elevation_max_m','elevation_mean_m','annual_precip_mean_mm_model_year','water_overlay_pct','drainage_near_pct','rainfed_pct','water_limited_pct','forest_potential_pct','population_candidate','hub_count']
 wr=csv.DictWriter(f,fieldnames=fields0);wr.writeheader()
 for q in rows:
  v={k:q[k] for k in fields0 if k in q};v.update(elevation_min_m=q['height_m']['min'],elevation_max_m=q['height_m']['max'],elevation_mean_m=q['height_m']['mean'],annual_precip_mean_mm_model_year=q['annual_precip_mm_model_year']['mean'],hub_count=len(q['hubs']))
  for k in ['water_overlay','drainage_near','rainfed','water_limited','forest_potential']:v[k+'_pct']=q['resource_context'][k]['pct_land']
  wr.writerow(v)
with open(O/'hubs.csv','w',encoding='utf-8-sig',newline='') as f:
 cols=['country_id','id','name_ja','name_en','cell_id','lon','lat','height_m','island_component','population','catchment_urban_total','primary','capital_adopted','water_supply_verified','road_or_port_verified'];w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
 for q in rows:
  for j in q['hubs']:w.writerow({'country_id':q['id'],**{k:j[k] for k in cols[1:]}})
md=['# WORLD102：8代表国・既存自然原本の実測比較','','固定 a66101e の領域候補・都市候補、WORLD101回収済み自然原本のSHA照合から計測。新たな地形は生成していない。',f'原本格子 {W}×{H}、等面積セル {A:.6f} km²。自然標高はW60とW71局所パッチ。気候はW58 600×300の四季比較候補（W62の標高補正式）、N08のみW71局所気候・自然原本を使用。現地実測や実流量、世界暦の年降水換算ではない。','','| ID・国 | 陸面積 km² | 標高 min–max m | 降水モデル年平均 mm | 降水依存農地候補％ | 森林潜在％ | 拠点 |','|---|---:|---:|---:|---:|---:|---:|']
for q in rows:md.append(f"| {q['id']} {q['name_ja']} | {q['area_km2']:,.0f} | {q['height_m']['min']:.0f}–{q['height_m']['max']:.0f} | {q['annual_precip_mm_model_year']['mean']:.0f} | {q['resource_context']['rainfed']['pct_land']:.1f} | {q['resource_context']['forest_potential']['pct_land']:.1f} | {len(q['hubs'])} |")
md.extend(['','## ミナシロ島嶼と拠点の対応',f"旧領域 {rows[0]['raw_atlas_cells']:,}セル→W71有効領域 {rows[0]['effective_land_cells']:,}セル。W71保存島成分と全3拠点が一致。",'','| 成分 | セル | 面積 km² | 拠点 |','|---:|---:|---:|---|'])
for j in patch_islands:md.append(f"| {j['component']} | {j['cells']:,} | {j['area_km2']:,.2f} | {', '.join(j['hubs']) or 'なし'} |")
md.extend(['','## 国別自然候補'])
for q in rows:
 v=q['resource_context'];md.extend(['',f"### {q['id']} {q['name_ja']}（{q['name_en']}）",f"- 緯度 {q['latitude_bounds_centers'][0]:.2f}〜{q['latitude_bounds_centers'][1]:.2f}°、経度 {q['longitude_bounds_centers'][0]:.2f}〜{q['longitude_bounds_centers'][1]:.2f}°（セル中心）。標高中央値 {q['height_m']['median']:.0f}m。",f"- 四季平均気温 {', '.join(str(x) for x in q['seasonal_mean_temp_C'])}°C、降水 {', '.join(str(x) for x in q['seasonal_mean_precip_mm_model_interval'])}mm/モデル区間。",f"- 河川文脈 {v['drainage_near']['pct_land']:.1f}％、水域近傍 {v['waterbody_near']['pct_land']:.1f}％、水不足潜在 {v['water_limited']['pct_land']:.1f}％、地質調査潜在 {v['prospect_bits']['pct_land']:.1f}％（相互に重なり得る）。",f"- 拠点 {len(q['hubs'])}："+'、'.join(f"{z['id']} {z['name_ja'] or '(名称未定)'} [{z['height_m']}m]" for z in q['hubs'])+"。全拠点有効領域内、実供給/交通・首都採用未確認。"])
md.extend(['','## 未確認の範囲']+['- '+x for x in doc['gaps']]+['','出典SHA・国別分布・拠点座標：geography.json / geography.csv / hubs.csv。'])
(O/'geography.md').write_text('\n'.join(md)+'\n')
# 画像は地図の描き直しではなく、既存格子のそのままの切出し。色は標高。周囲の陸地はグレー。
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name()
fig,axes=plt.subplots(2,4,figsize=(17,10),layout='constrained')
norm=Normalize(vmin=0,vmax=4500);cmap=plt.get_cmap('terrain')
for ax,(q,mx,my,mask,hh,ll) in zip(axes.flat,maps):
 arr=np.zeros(mask.shape+(3,),float);arr[:]=[.80,.89,.93];arr[ll]=[.74,.76,.70];arr[mask]=cmap(norm(hh[mask]))[:,:3]
 ax.imshow(arr,origin='upper',interpolation='nearest'); ax.set_xticks([]);ax.set_yticks([]);ax.set_title(f"{q['id']} {q['name_ja']} | {q['area_km2']:,.0f} km²",fontproperties=font,fontsize=13)
 for j in q['hubs']:
  yy,xx=divmod(j['cell_id'],W); ix=int(np.flatnonzero(mx==xx)[0]);iy=int(np.flatnonzero(my==yy)[0]); ax.scatter(ix,iy,c='#f8bc4e' if j['primary'] else '#fff',s=55 if j['primary'] else 28,edgecolors='#17272a',linewidths=1,zorder=3);ax.annotate(j['id'].split('-')[-1],(ix,iy),xytext=(3,3),textcoords='offset points',fontsize=8,color='#17272a',bbox=dict(boxstyle='round,pad=.1',fc='white',ec='none',alpha=.85))
 ax.text(.01,-.05,f"{q['height_m']['min']:.0f}–{q['height_m']['max']:.0f}m | {len(q['hubs'])} hubs",transform=ax.transAxes,fontsize=10)
fig.suptitle('LIVS WORLD102 | 8 representative country source-grid crops',fontsize=20)
fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),ax=axes.ravel().tolist(),orientation='horizontal',shrink=.6,label='Elevation (m; 4500+ saturated). Each panel auto-scaled; equal-area source grid, not detailed terrain.')
fig.savefig(O/'geography-crops.png',dpi=150,facecolor='#f8fafb');plt.close(fig)
print('countries', len(rows),'hubs',sum(len(q['hubs']) for q in rows),'N08 islands',[(j['component'],j['cells'],j['hubs']) for j in patch_islands])
for q in rows: print(q['id'],q['area_km2'],q['height_m']['min'],q['height_m']['max'],q['annual_precip_mm_model_year']['mean'],len(q['hubs']))
