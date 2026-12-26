import json,gzip,csv,hashlib,math,ast,os
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
O=Path(os.getenv('LIVS_W105_OUT',str(Path(__file__).resolve().parent))); C=Path(os.getenv('LIVS_PROJECT_DESIGN','/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design')); D=Path(os.getenv('LIVS_W101_DESIGN','/tmp/livs-w101-nature/docs/design')); W104=Path(os.getenv('LIVS_W104_DIR','/tmp/livs-w104-terrain'))
A=4*np.pi*1250**2/(1500*3000); Af=A/4; H,W=1500,3000
sha=lambda a:hashlib.sha256(a).hexdigest()
r=json.load(open(C/'world-borders-r01/atlas-review.json'));ref=np.load(O/'reference-raster.npz');src=ref['source']; core=ref['source_warped_core']; filled=ref['source_filled_same_land'];codes=r['reference_coverage']['codes'];ix={v:i for i,v in enumerate(codes)}
assert sha(core.tobytes())==r['source_core_hash'] and sha(filled.tobytes())==r['source_filled_hash'];assert sha((O/'r03-landmask-reference.json').read_bytes())==r['reference_coverage']['r03_land_rle_hash']
geo=json.load(open(C/'world-borders-r01/earth-country-geometry-reference.json'));assert sha((C/'world-borders-r01/earth-country-geometry-reference.json').read_bytes())==r['reference_coverage']['geometry_hash'];names={x['properties']['code']:x['properties']['name'] for x in geo['features']}
atlas=np.load(C/'world-borders-r01/atlas-candidate.npz')['territorial_index'];eff=np.load(C/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];assert sha(atlas.tobytes())==r['grid_hash'];w71r=json.load(open(C/'world-minashiro-r01/island-review.json'));assert sha(eff.tobytes())==w71r['candidate_hashes']['atlas'];index=r['id_grid_index']
res=np.load(D/'world-resources-r01/resources-candidate.npz');L=res['landmask']
srcs=[D/'world-resources-r01/resources-candidate.npz',D/'world-elevation-r01/elevation-candidate.npz',D/'world-water-terrain-r01/elevation-candidate.npz',D/'world-climate-fronts-r01/balanced/climate-candidate.npz',D/'world-water-network-r01/seasonal-water.npz',D/'world-soil-r01/soil-candidate.npz'];m=json.load(open(Path(os.getenv('LIVS_W101_MANIFEST',str(D.parent.parent/'recovery-manifest.json')))));refhash={a['path'][12:]:a['npz_sha256'] for a in m['verified']};assert all(sha(p.read_bytes())==refhash[str(p.relative_to(D))] for p in srcs)
orig=np.zeros((H,W),bool)
for y,runs in enumerate(json.load(open(O/'r03-landmask-reference.json'))['rows']):
 for aa,bb in runs:orig[y,aa:bb]=True
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2;xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1;ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2));sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W;warp=src[sy,sx]
# Exact authored cut definitions extracted from fixed R03 generator; no geographic changes.
tree=ast.parse((O/'earth-hybrid-fixed.py').read_text());cuts={}
for p in tree.body:
 if isinstance(p,ast.Assign) and len(p.targets)==1 and isinstance(p.targets[0],ast.Name) and p.targets[0].id in ['central_cut','suez_cut','gibraltar_cut','north_cut','south_cut'] and isinstance(p.value,ast.List):cuts[p.targets[0].id]=ast.literal_eval(p.value)
assert len(cuts)==5
def smooth(p,steps=10):
 p=np.array(p,float);out=[]
 for i in range(len(p)):
  a,b,c,d=p[(i-1)%len(p)],p[i],p[(i+1)%len(p)],p[(i+2)%len(p)]
  for t in np.arange(steps)/steps:out.append((.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)).tolist())
 return out
def poly(points):
 im=Image.new('L',(W,H),0);ImageDraw.Draw(im).polygon([((lo+180)*W/360,(1-np.sin(np.radians(la)))*H/2) for lo,la in points],fill=1);return np.asarray(im,dtype=bool)
cm={k:poly(smooth(v) if k in ['north_cut','south_cut'] else v)[sy,sx] for k,v in cuts.items()};allcut=np.logical_or.reduce(list(cm.values()))
source_stats=[]
for k,code in enumerate(codes):
 if k==0:continue
 a=warp==k;n=int(a.sum());orig_cells=int((a&orig).sum()); stats={'code':code,'geometry_name':names.get(code),'source_raster_cells':int((src==k).sum()),'warped_cells_before_land_mask':n,'R03_land_overlap_cells':orig_cells,'R03_land_overlap_pct':100*orig_cells/n if n else None,'R03_lost_cells':n-orig_cells,'lost_by_authored_cut_cells':int((a&~orig&allcut).sum()),'lost_outside_cuts_cells':int((a&~orig&~allcut).sum()),'cut_breakdown_lost':{name:int((a&~orig&v).sum()) for name,v in cm.items()},'R04_core_cells':int((core==k).sum()),'R04_filled_cells':int((filled==k).sum())}
 source_stats.append(stats)
lookup={q['code']:q for q in source_stats};jur=[]
for t in r['territories']:
 codes_here=[x['code'] for x in t['reference_footprints'] if x['code']!='NONE'];coverage=[lookup[k]['R03_land_overlap_pct'] for k in codes_here if lookup[k]['R03_land_overlap_pct'] is not None]
 jur.append({'country_id':t['id'],'cell_count_raw':t['cell_count'],'area_km2_raw':t['land_area_km2'],'source_reference_codes':codes_here,'source_overlap_min_pct':min(coverage) if coverage else None,'source_overlap_max_pct':max(coverage) if coverage else None,'source_coverage_not_country_area_fraction':True,'note':'split/merge references share source-denominator, new islands may have no reference; W71 local changes not back-substituted'})
assert len(jur)==172
low=sorted([q for q in source_stats if q['R03_land_overlap_pct'] is not None and q['R03_land_overlap_pct']<75],key=lambda x:x['R03_land_overlap_pct']);low_jur=sorted([q for q in jur if q['source_overlap_min_pct'] is not None and q['source_overlap_min_pct']<75],key=lambda x:x['source_overlap_min_pct'])
# P063 geometric alternatives (no cell assigned): translated outline fit on existing land, and conflicts.
I=ix['ISR']; X=ix['PSX']; q=lookup['ISR'];assert q['warped_cells_before_land_mask']==185 and q['R03_land_overlap_cells']==1 and q['cut_breakdown_lost']['suez_cut']==184
p063=atlas==index.index('P063');y,x=np.where(p063);assert len(y)==1;cy,cx=int(y[0]),int(x[0]);coords={'lon':float((cx+.5)*360/W-180),'lat':float(np.degrees(np.arcsin(1-2*(cy+.5)/H)))}
groups={c:np.where(warp==ix[c]) for c in ['ISR','PSX','LBN','JOR','SYR','EGY']}
def candidate(dy,dx,codes):
 return {c:int(L[y+dy,x+dx].sum()) for c,(y,x) in groups.items() if c in codes}
shifts=[]
# Illustrative local rigid re-anchor within +/-30 cells; not a territorial proposal.
for dy in range(-30,31):
 for dx in range(-30,31):
  v=candidate(dy,dx,['ISR','PSX','LBN','JOR','SYR']);shifts.append((v['ISR']+v['PSX'],v['ISR'],v['PSX'],-abs(dy)-abs(dx),dy,dx,v))
best=max(shifts,key=lambda x:x[:4]); _,_,_,_,dy,dx,v=best
bestconf={}
for c in ['ISR','PSX']:
 ys,xs=groups[c];yy1=ys+dy;xx1=xs+dx;vals,cnt=np.unique(atlas[yy1[L[yy1,xx1]],xx1[L[yy1,xx1]]],return_counts=True);bestconf[c]={index[i]:int(j) for i,j in zip(vals,cnt)}
# Whole existing P063 and neighboring rows retained in fixed geometry.
nr=[t for t in r['territories'] if t['id'] in ['P063','P064','P069','P082','P128']];ledger=json.load(gzip.open(Path(os.getenv('LIVS_W101_COUNTRY_DIR','/tmp/livs-w101-country'))/'country-ledger.json.gz','rt'));country={a['country_id']:a for a in ledger['rows']}
p63=country['P063'];p63data={'atlas_location':coords,'raw_cell':cy*W+cx,'actual_land_adjacencies':[v for v in r['land_adjacencies'] if 'P063' in v],'reference_geometry_root_cause':'R03 authored Suez cut removed 184/185 warped ISR reference cells; R04 keeps same east Mediterranean land mask; no outside-cut ISR loss. PSX also vanished by cut, not a political decision.','reference_codes_nearby':[lookup[k] for k in ['ISR','PSX','LBN','JOR','SYR','EGY']],'neighbor_territories':nr,'source_frame_cut_points':cuts['suez_cut'],'read_only_translation_screen':{'search_cells_each_axis':30,'best_shift':[dy,dx],'ISR_cells_on_existing_land':v['ISR'],'PSX_cells_on_existing_land':v['PSX'],'land_conflicts_existing_territories':bestconf,'adjacent_group_overlap_after_shift':v,'status':'translation geometry overlap test only; zero boundary edits, not approved relocation'},'downstream_p063_ledger':{'name':p63['name'],'population':p63['people'],'service_utility':p63['service_envelopes']['utility'],'transport':p63['transport'],'food':p63['economy']['food_candidate'],'landuse':p63['economy']['landuse_candidate_km2']},'repair_choices':['A local redesigned seaway preserving maritime continuity and intended independent region geographic room; would change physical coastline and require W51–W65 and W71/atlas W72–W99 dependent revalidation. Must not import literal real borders.','B keep physical geography; re-anchor/re-shape local group after joint regional design. Translation-only best fit conflicts with existing territory; adjust affected jurisdictions with stable ID mapping, not naive overwrite.','C leave deliberate microstate only if user affirmatively accepts, with explicit city-state area/territory and independent supply/transport validation. This does not satisfy the reference shape goal by itself.'],'stable_ID_warning':'build-atlas enumerates active unmatched source labels in sorted order when assigning P###; introducing previously clipped source labels can shift later IDs. Preserve a stable explicit old-to-new fictional ID mapping, history links and all downstream references.'}
# N10 direct W65 common-filter replay: use exact source code before any writes.
p=D/'world-resources-r01/build-resources.py';ns={'__file__':str(p),'__name__':'_read_only_diag'};exec(compile(p.read_text().split('# Broad geological prospect belts')[0],str(p),'exec'),ns)
m=eff==index.index('N10'); M=m.ravel()[ns['ids']]; yi,xi=np.where(m); cy2,cx2=yi//5,xi//5; W59=np.load(D/'world-water-network-r01/seasonal-water.npz');Lf=W59['land_fraction'];w59={k:(W59[k][:,cy2,cx2]/Lf[cy2,cx2]).sum(1)*A/1e6 for k in ['land_P','land_E','runoff','snowfall','melt','net_storage']}
assert np.max(abs(w59['land_P']-w59['land_E']-w59['runoff']-w59['net_storage']))<1e-8;assert np.array_equal(ns['rainfed'][M],res['rainfed'][m].astype(bool))
t=country['N10'];landuse=json.load(open(C/'world-land-use-r01/country-land-use-candidates.json'));l10=next(x for x in landuse if x['country_id']=='N10');v10={k:int((res[k][m]>0).sum()) for k in ['rainfed','water_limited','irrigation_context','forest_potential','grazing_potential','agricultural_settlement_context','waterbody_near','drainage_near','coast_near','water_overlay']}
n10={'native_land_cells':int(m.sum()),'land_area_km2':float(m.sum()*A),'resource_context_cells':v10,'resource_filter_counts':{'terrain_pass':int((ns['terrain']&M).sum()),'thermal_pass':int((ns['thermal']&M).sum()),'warm_ge_15_C':int(((ns['warm']>=15)&M).sum()),'at_least_two_growing_intervals':int(((ns['grow'].sum(0)>=2)&M).sum()),'moisture_satisfaction_ge_0_75':int(((ns['actual']>=.75)&M).sum()),'dry_intervals_le_1':int(((ns['dry']<=1)&M).sum()),'rainfed_replay_exact':True},'water_satisfaction_min_median_max':np.quantile(ns['actual'][M],[0,.5,1]).tolist(),'seasonal_mean_temperature_C':ns['T'][:,M].mean(1).tolist(),'seasonal_mean_precip_mm_model_interval':ns['rain'][:,M].mean(1).tolist(),'W59_local_landsurface_generated_water_km3_model_interval':{k:v.tolist() for k,v in w59.items()},'model_year_generated_runoff_proxy_km3':float(w59['runoff'].sum()),'land_use':l10,'food_envelope':t['economy']['food_candidate'],'14day_water_demand_L':t['service_envelopes']['utility']['water_L_14d'],'population_candidate':t['people'],'conclusion':'Food/land candidate limitation caused by warm-crop thermal criterion and conditional forest context, not proof of hydrological scarcity. Cold-season species, forest cover/history and imports need independent review. River context and model-generated runoff not supply.'}
# N08 R4 national and per-island gross proxy. W65 raw cannot substitute for W71 local patch.
review=json.load(open(W104/'R4-review.json'));q=next(x for x in review['records'] if x['id']=='N08');p=np.load(W104/'N08-R4-detail.npz');assert sha((W104/'N08-R4-detail.npz').read_bytes())==q['npz_sha256'];n=np.load(C/'world-minashiro-r01/nature-patch.npz');p71=np.load(C/'world-minashiro-r01/island-patch.npz');yy0,yy1,xx0,xx1=p['crop_native'];sy0,sy1,sx0,sx1=p71['crop'];island_components=np.repeat(np.repeat(p71['island_component'][yy0-sy0:yy1-sy0,xx0-sx0:xx1-sx0],2,0),2,1);mask=p['mask'];assert np.all(island_components[mask]>0);assert mask.sum()==4*5345
nextcell=p['diagnostic_next_cell'].ravel();tmask=nextcell==-1;kind=p['diagnostic_terminal_kind'].ravel();term=p['diagnostic_terminal_idx'].ravel();assert np.all(island_components.ravel()[mask.ravel()]==island_components.ravel()[term[mask.ravel()]])
generated=p['runoff'].reshape(4,-1).astype(float);routed=p['routed_accumulated_runoff_mm_cell'].reshape(4,-1).astype(float);islands=[]
for x in w71r['new_islands']:
 k=x['component'];im=(island_components==k)&mask;mi=im.ravel();assert im.sum()==4*x['cells']
 gen=(generated[:,mi].sum(1)*Af/1e6);ex={str(k2):(routed[:,mi&tmask&(kind==k2)].sum(1)*Af/1e6).tolist() for k2 in [1,2,3]};assert np.max(abs(sum(np.array(v) for v in ex.values())-gen))<1e-5
 islands.append({'island_component':k,'native_cells':x['cells'],'area_km2':float(im.sum()*Af),'gross_reference_runoff_km3_model_interval':gen.tolist(),'gross_reference_model_year_runoff_km3':float(gen.sum()),'terminal_runoff_km3_by_class_and_interval':ex})
assert abs(sum(x['gross_reference_model_year_runoff_km3'] for x in islands)-sum(q['seasonal_runoff_sensitivity']['reference']['runoff_km3_proxy']))<1e-5
for line in csv.DictReader(open(C/'world-cities-r01/urban-centers.tsv'),delimiter='\t'):
 if line['country_id']!='N08':continue
 iy,ixx=divmod(int(line['cell_id']),W);k=int(p71['island_component'][iy-sy0,ixx-sx0]);x=next(i for i in islands if i['island_component']==k);x.setdefault('hub_candidates',[]).append({'hub_id':line['hub_id'],'name':line['name_ja'] or None,'water_supply_verified':line['water_supply_verified']=='True'})
W71_context={k:int(np.count_nonzero(n[k][n['island_mask']])) for k in ['rainfed','water_limited','irrigation_context','forest_potential','grazing_potential','agricultural_settlement_context','waterbody_near','drainage_near','water_overlay']};t8=country['N08'];n08={'native_cells':5345,'W71_local_nature_context_cells_not_recomputed_for_R4':W71_context,'R4_gross_runoff_sensitivity_km3_model_year':{k:sum(v['runoff_km3_proxy']) for k,v in q['seasonal_runoff_sensitivity'].items()},'R4_reference_terminal_km3_model_year':{k:sum(v) for k,v in q['seasonal_runoff_sensitivity']['reference']['terminal_runoff_km3_proxy'].items()},'R4_island_diagnostic':islands,'14day_water_demand_L':t8['service_envelopes']['utility']['water_L_14d'],'population_candidate':t8['people'],'land_use_W88_not_recomputed_for_R4':next(x for x in landuse if x['country_id']=='N08'),'conclusion':'R4 gross rainfall runoff is generated/infiltration proxy, not source yield. Island connectivity is physically separate; transfer, intake, storage, ecological minimum flow, treatment, capacity/quality and calendar not verified.'}
doc={'status':'read-only regional geographic/supply audit; no formal territorial or service adoption','source_reference_recovered_exact':True,'source_core_hash':r['source_core_hash'],'source_filled_hash':r['source_filled_hash'],'source_land_r03_hash':r['reference_coverage']['r03_land_rle_hash'],'source_overlap_all_features':source_stats,'territory_172_reference_overlap':jur,'low_overlap_lt75_source_codes':low,'low_overlap_lt75_fictional_territories':low_jur,'P063':p63data,'N10':n10,'N08':n08}
(O/'WORLD105-natural-audit.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
with open(O/'source-overlap.csv','w',encoding='utf-8-sig',newline='') as f:
 cols=['code','geometry_name','source_raster_cells','warped_cells_before_land_mask','R03_land_overlap_cells','R03_land_overlap_pct','R03_lost_cells','lost_by_authored_cut_cells','lost_outside_cuts_cells','R04_core_cells','R04_filled_cells'];w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
 for x in source_stats:w.writerow({k:x[k] for k in cols})
with open(O/'country-overlap.csv','w',encoding='utf-8-sig',newline='') as f:
 cols=['country_id','cell_count_raw','area_km2_raw','source_reference_codes','source_overlap_min_pct','source_overlap_max_pct'];w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
 for x in jur:w.writerow({**{k:x[k] for k in cols if k!='source_reference_codes'},'source_reference_codes':'+'.join(x['source_reference_codes'])})
md=['# WORLD105 自然・領域の読取監査','','既存領域・世界地形・原本は未変更。外交・実供給・法的境界は一切採用していない。','', '## P063 イェラド：原因確定','- 元地図参照のISR（実在国の地理ポリゴン；政治的採用なし）は185セル。変換後185、R03作者定義のスエズ拡幅cutに184が含まれ、陸地として生き残るのは1。R04・アトラスも1。','- PSX参照も47セル全て同cutで地理的に消失。その他LBN24、JOR352、SYR4、EGY2421セルを同cutで失う。','- P063の既存領域は4.363km²、人口候補189、都市候補ネリヤ130、陸隣接P082のみ。食料候補面積0・給水実設備未検証。','- 原本のcore/filled復号SHAが両方一致したため、縮小原因は国境処理ではなく、海峡設計と地理参照の不整合。',f"- 既存陸内でISR/PSXの形をそのまま平行移動する幾何試験（±30セル）：最大重なり ISR {v['ISR']}/185、PSX {v['PSX']}/47。既存境界との重複 {bestconf}。領域を割り付けた結果ではない。",'','### 修復候補']+['- '+v for v in p63data['repair_choices']]+['- '+p63data['stable_ID_warning'],'','## 全172候補への波及','参照地理ポリゴンの変換後R03陸地との重なり率を計測。分割・統合国は同一参照分母を共有し、国別領域面積率と混同しない。追加島など参照なしは未定義。',f'75%未満の参照地理 {len(low)}件、少なくとも1参照が75%未満の領域候補 {len(low_jur)}件。全177参照と全172国の対応はCSV/JSON。','','| 参照コード | R03陸重なり | 主なcut損失 |','|---|---:|---|']
for x in low:md.append(f"| {x['code']} | {x['R03_land_overlap_pct']:.1f}% ({x['R03_land_overlap_cells']}/{x['warped_cells_before_land_mask']}) | "+', '.join(f'{k}:{v}' for k,v in x['cut_breakdown_lost'].items() if v)+" |")
md+=['','## エルヴァン（N10）','- 3612陸セルすべて地形適性、すべて生育水分満足度1.0。温暖作物の生育期2区間条件は37セルのみ通過、降水依存候補37、水不足分類0、森林潜在3612。','- W88非森林農地0、森林歴史条件付き64.577km²、目標162.281km²に不足97.704km²。森林潜在は実際の森林被覆でない。寒冷作物の別仕様・実被覆・歴史/権利・貿易が未決。',f"- W59域内発生流出モデル年 {n10['model_year_generated_runoff_proxy_km3']:.3f}km³、水域近傍0、河川文脈27セル。14日水需要候補 {n10['14day_water_demand_L']:,}L と同じ時刻・供給量ではない。水不足/余剰の確定不可。",'','## ミナシロ（N08）','- W71の水域近傍66セル、河川文脈0、局所自然はR4後未再計算。R4は地形・診断流路と固定気候の水収支のみ。','- R4仮流出（モデル年）乾燥/基準/湿潤 '+ ' / '.join(f"{n08['R4_gross_runoff_sensitivity_km3_model_year'][k]:.3f}km³" for k in ['drier','reference','wetter'])+'。海岸・内水を分離。',f"- 14日水需要候補 {n08['14day_water_demand_L']:,}L。モデル年と比較不可。取水・水質・貯水・処理・配水・環境流量・島間移送が未確認。",'','| W71島成分 | 面積km² | R4モデル年仮流出km³ | 都市候補 |','|---:|---:|---:|---|']
for x in islands:md.append(f"| {x['island_component']} | {x['area_km2']:.2f} | {x['gross_reference_model_year_runoff_km3']:.3f} | "+', '.join(z['hub_id'] for z in x.get('hub_candidates',[]))+' |')
md+=['','## 合格扱い','- 元参照ラスタ・W65自然フィルター再現、面積・各モデルの量的照合のみ。現地地理、法的領域、食料自給、実取水、実施設は未合格。']
(O/'WORLD105-natural-audit.md').write_text('\n'.join(md)+'\n')
# Local diagnostic crops only, no boundary redesign.
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name()
fig,ax=plt.subplots(1,3,figsize=(15,6),layout='constrained')
syy,sxx=slice(320,408),slice(1665,1775);base=np.zeros((88,110,3));base[:]=[.81,.88,.91];base[L[syy,sxx]]=[.80,.81,.72]
cols={'ISR':'#d74b39','PSX':'#b173cc','LBN':'#5b93bf','JOR':'#dea249','SYR':'#6c9e64','EGY':'#dcaeb5'}
from matplotlib.colors import to_rgb
a=base.copy()
for c,col in cols.items():a[(warp==ix[c])[syy,sxx]]=to_rgb(col)
ax[0].imshow(a,interpolation='nearest');ax[0].set_title('変換参照の全面（陸マスク前）')
a=base.copy();a[(cm['suez_cut'])[syy,sxx]]=[.92,.68,.66];a[((warp==ix['ISR']) & cm['suez_cut'])[syy,sxx]]=[.82,.18,.16];a[((warp==ix['PSX']) & cm['suez_cut'])[syy,sxx]]=[.57,.28,.70]
ax[1].imshow(a,interpolation='nearest');ax[1].set_title('R03スエズ拡幅cut（失われた参照）')
a=base.copy()
for c,col in cols.items():a[(filled==ix[c])[syy,sxx]]=to_rgb(col)
ax[2].imshow(a,interpolation='nearest');ax[2].scatter([cx-sxx.start],[cy-syy.start],s=80,facecolors='none',edgecolors='#c02725',linewidths=1.5);ax[2].annotate('P063 1セル',(cx-sxx.start,cy-syy.start),xytext=(10,15),textcoords='offset points',bbox=dict(fc='white',ec='none'),arrowprops=dict(arrowstyle='->',color='#a11'));ax[2].set_title('陸マスク後・現アトラス参照')
for a in ax:a.set_xticks([]);a.set_yticks([])
from matplotlib.patches import Patch
fig.legend(handles=[Patch(color=v,label=k+' 地理参照') for k,v in cols.items()],ncol=6,loc='lower center');fig.suptitle('WORLD105｜P063が1セルになった幾何学的原因（境界変更なし）',fontsize=17);fig.savefig(O/'P063-geometry-diagnostic.png',dpi=155,facecolor='#f8fafb');plt.close(fig)
print('low source',[(x['code'],round(x['R03_land_overlap_pct'],2)) for x in low]);print('low countries',len(low_jur),'best translation',p63data['read_only_translation_screen']);print('N10',n10['resource_filter_counts'],'N08 islands',[(z['island_component'],round(z['gross_reference_model_year_runoff_km3'],3)) for z in islands])
