#!/usr/bin/env python3
"""W113 exact controlled-layer comparison with independently replayed global ledgers."""
import numpy as np,json,hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);s=Path(sys.argv[2]);Dpath=Path(sys.argv[3]);Gdir=Path(sys.argv[4]);dp=Path(sys.argv[5]);out=p/'comparison';out.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
ah=lambda a:hashlib.sha256(np.asarray(a).tobytes()).hexdigest()
freeze=json.loads((p/'design-freeze.json').read_text());assert sha(p/'build-layer-ablation.py')==freeze['runner_sha256'];assert sha(Dpath)==freeze['D_control_sha']
D=np.load(Dpath);G=np.load(Gdir/'climate-candidate.npz');gl=np.load(Gdir/'layer-diagnostics.npz')
assert sha(Gdir/'climate-candidate.npz')==freeze['G_climate_sha'] and sha(Gdir/'layer-diagnostics.npz')==freeze['G_layer_sha']
names=['D','G','U','X','C'];rn={'D':json.loads((Dpath.parent/'review.json').read_text()),'G':json.loads((Gdir/'review.json').read_text()),**{k:json.loads((p/k/'review.json').read_text())for k in names[2:]}}
g=rn['G'];d=rn['D'];assert g['native_height_sha256']==d['native_height_sha256']
for k in names[2:]:
 q=rn[k];assert q['controls']==dict(diffusion=.035,monsoon_scale=1.,oro_scale=1.,ocean_evap_scale=1.,wind_mode='old',layer_mode='G',treatment=k)
 assert q['native_height_sha256']==g['native_height_sha256'] and q['native_land_cells']==g['native_land_cells'] and q['native_ocean_cells']==g['native_ocean_cells']
 assert q['source_hashes']==g['source_hashes'],(k,q['source_hashes'],g['source_hashes'])
 assert q['proposed_corridors']==g['proposed_corridors']
 assert len(q['mass_checks'])==12 and max(abs(q['maximum_atmosphere_residual_mm_cell']),abs(q['maximum_land_residual_mm_cell']),abs(q['maximum_precip_partition_residual_mm_cell']))<1e-6
 assert all(t['passed']for t in q['layer_summary']['synthetic_tests'])
old=np.load(s/'elevation-candidate.npz');oldland=old['landmask'];h=old['height_m']
i=np.load(s/'island-patch.npz');a,b,c,e=i['crop'];oldland[a:b,c:e]=i['landmask'];h[a:b,c:e]=i['height_m']
z=np.load(s/'terrain-C-patch.npz');h[z['rows'],z['cols']]=z['height_m'];z=np.load(s/'L-from-C-height-patch.npz');h.ravel()[z['cell_id']]=z['height_m'];z=np.load(dp);h.ravel()[z['cell_id']]=z['height_m'];assert ah(h)==d['native_height_sha256']
land=np.load(s/'combined-land-topology.npz')['landmask'];r,c=np.where(land&~oldland);assert len(r)==31755;cy,cx=r//5,c//5
owner=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'];code=owner[r,c];regcodes=[('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]
unique=np.unique(cy*600+cx);uy,ux=np.divmod(unique,600)
P0=D['precip'];PG=G['precip'];mask=G['land_fraction'];area=4*np.pi*1250**2/(300*600)
laynames=['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','upper_q_initial','low_q_final','upper_q_final','up_frac','down_frac','original_orographic_uplift','local_lift','local_lee','local_cooling','u_upper','v_upper']
cases={};ind={};annual=[];native=[];layer_sample=[]
for k in names:
 f=Dpath if k=='D' else Gdir/'climate-candidate.npz' if k=='G' else p/k/'climate-candidate.npz';z=np.load(f);rv=rn[k];assert sha(f)==rv['output_sha256'];assert set(z.files)==set(D.files) and len(z.files)==21
 for key in ['land_fraction','ocean_fraction','inland_fraction','temperature','land_temperature','sea_temperature','wind_e','wind_n']:assert np.array_equal(z[key],D[key]),(k,key)
 P=z['precip'];ap=P.sum(0);nat=P[:,cy,cx];annual.append(ap);native.append(nat)
 layer=None
 if k!='D':
  path=Gdir/'layer-diagnostics.npz' if k=='G' else p/k/'layer-diagnostics.npz';assert sha(path)==rv['layer_summary']['full_layer_npz_sha256'];layer={n:v for n,v in np.load(path).items()}
  assert set(layer)==set(laynames) and all(a.shape==(4,300,600) and np.isfinite(a).all() for a in layer.values())
  for n in ['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','upper_q_initial','low_q_final','upper_q_final','up_frac','down_frac','original_orographic_uplift']:assert layer[n].min()>=-1e-9
  assert layer['up_frac'].max()<=.24 and layer['down_frac'].max()<=.24
  for n in ['local_lift','local_lee','local_cooling']:assert not np.any(layer[n])
  if k=='U':
   assert np.array_equal(layer['u_upper'],z['wind_e']) and np.array_equal(layer['v_upper'],z['wind_n'])
   for n in ['up_frac','down_frac','original_orographic_uplift']:assert np.array_equal(layer[n],gl[n])
  if k=='X':
   assert np.all(layer['up_frac']==.035) and np.all(layer['down_frac']==.035)
   for n in ['u_upper','v_upper','original_orographic_uplift']:assert np.array_equal(layer[n],gl[n])
  if k=='C':
   assert not layer['upper_reevap'].any()
   for n in ['u_upper','v_upper','up_frac','down_frac','original_orographic_uplift']:assert np.array_equal(layer[n],gl[n])
  assert np.array_equal(layer['low_q_final'][:-1],layer['low_q_initial'][1:]) and np.array_equal(layer['upper_q_final'][:-1],layer['upper_q_initial'][1:])
  residual=layer['low_cond']+layer['upper_cond']-layer['upper_reevap']-P
  assert np.abs(residual).max()<1e-8
  ind[k]={'layer_hashes':{n:{'shape':a.shape,'dtype':str(a.dtype),'decoded_sha256':ah(a)}for n,a in layer.items()},'climate_hashes':{n:{'shape':z[n].shape,'dtype':str(z[n].dtype),'decoded_sha256':ah(z[n])}for n in z.files},'rain_origin_grid_max_abs_mm':float(np.abs(residual).max()),'four_season_independent_global_checks':[]}
  for j in range(4):
   sm=lambda n:float(layer[n][j].sum());eo=float(z['ocean_E'][j].sum());el=float(z['land_E'][j].sum());up=sm('up');down=sm('down');lc=sm('low_cond');uc=sm('upper_cond');re=sm('upper_reevap');li=sm('low_q_initial');lf=sm('low_q_final');ui=sm('upper_q_initial');uf=sm('upper_q_final');lr=eo+el-up+down-lc+re-(lf-li);ur=up-down-uc-(uf-ui);pr=float(P[j].sum())-lc-uc+re
   assert max(abs(lr),abs(ur),abs(pr))<1e-6
   ind[k]['four_season_independent_global_checks'].append(dict(season=j,lower_initial=li,lower_final=lf,upper_initial=ui,upper_final=uf,ocean_E=eo,land_E=el,up=up,down=down,low_cond=lc,upper_cond=uc,upper_reevap=re,low_residual=lr,upper_residual=ur,rain_origin_residual=pr))
  layer_sample.append(np.stack([layer[n][:,uy,ux] for n in laynames]))
 reg={}
 for name,co in regcodes:
  sel=code==co;assert sel.any();cur=nat[:,sel];oldP=P0[:,cy[sel],cx[sel]];oldG=PG[:,cy[sel],cx[sel]]
  vals={'cells':int(sel.sum()),'annual_mm':float(cur.sum(0).mean()),'D_annual_mm':float(oldP.sum(0).mean()),'G_annual_mm':float(oldG.sum(0).mean()),'delta_D_mm':float((cur-oldP).sum(0).mean()),'delta_G_mm':float((cur-oldG).sum(0).mean()),'season_mean_mm':cur.mean(1).tolist(),'runoff_mm_model_season':(z['runoff'][:,cy[sel],cx[sel]]/mask[cy[sel],cx[sel]]).mean(1).tolist()}
  if layer:
   vals['upper_surface_origin_fraction']=float((layer['upper_cond'][:,cy[sel],cx[sel]]-layer['upper_reevap'][:,cy[sel],cx[sel]]).sum()/max(cur.sum(),1e-12))
   vals['layer_grid_column_mean_seasons']={n:layer[n][:,cy[sel],cx[sel]].mean(1).tolist()for n in laynames}
  reg[name]=vals
 detail={n:sum(v['sums'].get(n,0.)for v in rv['mass_checks'][8:]) for n in ['P','ocean_P','land_P','inland_P','ocean_E','land_E','runoff','up','down','low_cond','upper_cond','upper_reevap']}
 cases[k]={'climate_sha256':rv['output_sha256'],'controls':rv.get('controls',{}),'old17_pass':rv['new_region_pass'],'old5_pass':rv['new_contrast_pass'],'failed_regions':[dict(id=v['id'],values=v['values'],failed=[a for a,b in v['checks'].items()if not b],criteria=v['criteria'])for v in rv['new_regions']if not v['passed']],'failed_contrasts':[v for v in rv['new_contrasts']if not v['passed']],'max_atmosphere_residual':rv['maximum_atmosphere_residual_mm_cell'],'max_land_residual':rv['maximum_land_residual_mm_cell'],'global_precip_km3_year':float(ap.sum()*area/1e6),'global_land_precip_mm_year':float((ap*mask).sum()/mask.sum()),'global_runoff_km3_year':float((z['runoff_land_mm']*mask).sum()*area/1e6),'year3_global_mm_cell_sums':detail,'countries':reg,'layer_summary':rv.get('layer_summary')}
pout=out/'climate-comparison.npz';np.savez_compressed(pout,case=np.array(names),rows=r.astype('i2'),cols=c.astype('i2'),territory_reference_or_existing=code,height_D_m=h[r,c],precip_mm_model_season_native_coarse=np.stack(native),global_annual_precip_mm_float32=np.stack(annual).astype('f4'))
lout=out/'layer-comparison-samples.npz';np.savez_compressed(lout,case=np.array(['G','U','X','C']),fields=np.array(laynames),rows=uy.astype('i2'),cols=ux.astype('i2'),seasonal_sample_float64=np.stack(layer_sample))
report={'status':'Three single-factor interventions around exact W112 G; keep D/G reference outputs, no retuning or acceptance. Mass and variable isolation checked. C is unified-column condensation bundle retaining G orographic exchange; not full D restoration.','freeze':freeze,'case_reports':cases,'independent_layer_checks':ind,'compact_files':{str(f.name):{'sha256':sha(f),'bytes':f.stat().st_size}for f in [pout,lout]}}
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for k in names[2:]:
 (out/(k+'-review.json')).write_text(json.dumps(rn[k],ensure_ascii=False,indent=2)+'\n')
lines=['# WORLD113｜二層モデルGの上層風・鉛直交換・凝結の独立比較','','W112固定 G とW111 Dをそのまま基準として、上層輸送だけを下層風と共通化するU、鉛直交換だけを背景0.035に固定するX、二層の凝結/再蒸発だけを総水分による共通凝結Cに変更する3条件を全球3モデル年×4季×128ステップで実計算した。国別目標や局地補正を加えず、D地形・L海洋補正・下層気温と風・W57経路を維持。D/Gは既存保存成果をそのまま比較し再走しない。事前凍結 design-freeze.json。','','CではGの元凝結式（直接地形性凝結を含めない）を使う。地形性上昇は従来通り層間交換に割り当てるため、直接降水への復元は二重計上になる。共通凝結で両層から水分を同じ比率で除き、再蒸発なし。これは共通飽和／植生項／雲滴再蒸発の処理差をまとめて比較するものであり、再蒸発単独の原因断定ではない。Uも上層風と戻り流の組、Xも動的収束・地形性上昇の組を比較する。','','|候補|旧17地点|旧5対比|ARE年降水|QAT|KWT|OMN|PSX|','|---|---:|---:|---:|---:|---:|---:|---:|']
for k in names:
 q=cases[k];lines.append('|'+ '|'.join([k,str(q['old17_pass'])+'/17',str(q['old5_pass'])+'/5']+[f"{q['countries'][n]['annual_mm']:.1f}" for n,_ in regcodes])+'|')
lines+=['','年降水単位mm/model year。数値水収支を満たすこと、旧気候域を維持、新5地理参考の固定条件・生態を満たすことを別々に判断する。単一因子の効果が方向を示しても、大気モデル採用は意味しない。全配列のデコードハッシュ、12季層別残差、4季独立再照合と変数分離をreview.jsonに保存。','','再現: W113_TREATMENT=U/X/C python build-layer-ablation.py W58 SHARED OUT L_OCEAN_NPZ OLD_W58_NPZ SHARED/L-from-C-height-patch.npz D_PATCH。既存D SHAをW112_D_CONTROLで照合。compare-layer-ablation.py RUN_FOLDER SHARED D_CLIMATE_NPZ G_FOLDER D_PATCH。compact climate は5条件の新陸セル季節降水float64、全球年降水float32可視化。compact layerは4候補G/U/X/Cの17配列を1527個の重複なし復元地理粗格子でfloat64保存。正式未採用の全気候・層別巨大ファイルは作業側でのみ保持。']
(out/'README.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'cases':{k:{'17':q['old17_pass'],'5':q['old5_pass'],'failed':[v['id']for v in q['failed_regions']],'annual_P':{n:round(v['annual_mm'],3)for n,v in q['countries'].items()},'global_sums':q['year3_global_mm_cell_sums']}for k,q in cases.items()},'compact_bytes':report['compact_files']},ensure_ascii=False))

