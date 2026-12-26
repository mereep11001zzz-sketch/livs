#!/usr/bin/env python3
"""Independent W112 layer budgets and fixed-climate comparisons; save compact computed diagnostics."""
import json,sys,hashlib,numpy as np
from pathlib import Path
p=Path(sys.argv[1]);s=Path(sys.argv[2]);control=Path(sys.argv[3]);dpatch=Path(sys.argv[4]);out=p/'comparison';out.mkdir(exist_ok=True)
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
ah=lambda a:hashlib.sha256(np.asarray(a).tobytes()).hexdigest()
freeze=json.loads((p/'design-freeze.json').read_text());assert sha(p/'build-layered-climate.py')==freeze['runner_sha256']
assert sha(control)==freeze['D_control_sha']
base=np.load(control);D=json.loads((control.parent/'review.json').read_text())
assert D['output_sha256']==sha(control)
names=['D','G','GL'];rev={'D':D,**{k:json.loads((p/k/'review.json').read_text()) for k in names[1:]}}
localsha='f515e5f162ea477822327db7a79102a1a256b2486f5f94c555697293d32acc58';assert rev['GL']['source_hashes']['local_module']==localsha
assert 'local_module' not in rev['G']['source_hashes']
for n in ['G','GL']:
 q=rev[n];assert q['native_height_sha256']==D['native_height_sha256']
 for k in ['elevation-candidate.npz','island-patch.npz','terrain-C-patch.npz','combined-land-topology.npz','territorial-allocation-candidate.npz','preferred_height_input','candidate_height_input_1','old_W58','current_ocean_candidate']:
  assert q['source_hashes'][k]==D['source_hashes'][k],(n,k)
 assert q['proposed_corridors']==D['proposed_corridors']
 assert q['controls']==dict(diffusion=.035,monsoon_scale=1.,oro_scale=1.,ocean_evap_scale=1.,wind_mode='old',layer_mode=n)
 assert q['source_hashes']['W111_D_control']==sha(control)
 assert len(q['mass_checks'])==12 and max(abs(q['maximum_atmosphere_residual_mm_cell']),abs(q['maximum_land_residual_mm_cell']),abs(q['maximum_precip_partition_residual_mm_cell']))<1e-6
 assert all(k['passed'] for k in q['layer_summary']['synthetic_tests'])
# Native exact D geometry, unchanged world topology.
old=np.load(s/'elevation-candidate.npz');oldland=old['landmask'];h=old['height_m']
i=np.load(s/'island-patch.npz');a,b,c,d=i['crop'];oldland[a:b,c:d]=i['landmask'];h[a:b,c:d]=i['height_m']
z=np.load(s/'terrain-C-patch.npz');h[z['rows'],z['cols']]=z['height_m'];z=np.load(s/'L-from-C-height-patch.npz');h.ravel()[z['cell_id']]=z['height_m']
z=np.load(dpatch);h.ravel()[z['cell_id']]=z['height_m'];assert ah(h)==D['native_height_sha256']
land=np.load(s/'combined-land-topology.npz')['landmask'];r,c=np.where(land&~oldland);assert len(r)==31755;cy,cx=r//5,c//5
owner=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'];code=owner[r,c]
country_codes=[('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]
bp=base['precip'];mask=base['land_fraction'];area=4*np.pi*1250**2/(300*600)
natP=[];globalP=[];layer_nat=[];reports={};independent={};local_maps={}
layerfields=['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','upper_q_initial','low_q_final','upper_q_final','up_frac','down_frac','original_orographic_uplift','local_lift','local_lee','local_cooling','u_upper','v_upper']
for k in names:
 f=control if k=='D' else p/k/'climate-candidate.npz';q=rev[k];assert sha(f)==q['output_sha256']
 z=np.load(f);assert len(z.files)==21 and set(z.files)==set(base.files)
 for key in ['land_fraction','ocean_fraction','inland_fraction']:assert np.array_equal(z[key],base[key])
 if k=='G':
  for key in ['temperature','land_temperature','sea_temperature','wind_e','wind_n']:assert np.array_equal(z[key],base[key])
 if k=='GL':assert np.array_equal(z['sea_temperature'],base['sea_temperature']) and (z['land_temperature']<=base['land_temperature']+1e-12).all()
 pp=z['precip'];ap=pp.sum(0);nat=pp[:,cy,cx];natP.append(nat);globalP.append(ap)
 rq={}
 lay=None
 if k!='D':
  path=p/k/'layer-diagnostics.npz';assert sha(path)==q['layer_summary']['full_layer_npz_sha256']
  lay={a:v for a,v in np.load(path).items()};assert set(lay)==set(layerfields)
  assert all(v.shape==(4,300,600) and np.isfinite(v).all() for v in lay.values())
  for n in ['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','upper_q_initial','low_q_final','upper_q_final','up_frac','down_frac','original_orographic_uplift','local_lift','local_lee']:assert lay[n].min()>=-1e-9
  for n in ['up_frac','down_frac']:assert lay[n].max()<=.24+1e-12
  for n in ['local_lift','local_lee']:assert lay[n].max()<=.13+1e-12
  assert lay['local_cooling'].max()<=1e-12
  if k=='G':assert not any(lay[n].any()for n in ['local_lift','local_lee','local_cooling'])
  else:assert any(lay[n].any()for n in ['local_lift','local_lee','local_cooling'])
  assert np.array_equal(lay['low_q_final'][:-1],lay['low_q_initial'][1:]) and np.array_equal(lay['upper_q_final'][:-1],lay['upper_q_initial'][1:])
  closure=lay['low_cond']+lay['upper_cond']-lay['upper_reevap']-pp;assert np.abs(closure).max()<1e-8
  independent[k]={'gridwise_surface_rain_origin_max_residual_mm':float(np.abs(closure).max()),'four_season_independent_sums':[],'min_max_arrays':{n:[float(lay[n].min()),float(lay[n].max())]for n in layerfields},'layer_decoded_array_hashes':{n:{'shape':list(lay[n].shape),'dtype':str(lay[n].dtype),'sha256':ah(lay[n])}for n in layerfields},'climate_decoded_array_hashes':{n:{'shape':list(z[n].shape),'dtype':str(z[n].dtype),'sha256':ah(z[n])}for n in z.files}}
  for j in range(4):
   sum_=lambda n:float(lay[n][j].sum())
   el=float(z['land_E'][j].sum());eo=float(z['ocean_E'][j].sum());li=sum_('low_q_initial');lf=sum_('low_q_final');ui=sum_('upper_q_initial');uf=sum_('upper_q_final');up=sum_('up');down=sum_('down');lc=sum_('low_cond');uc=sum_('upper_cond');re=sum_('upper_reevap')
   lr=eo+el-up+down-lc+re-(lf-li);ur=up-down-uc-(uf-ui);pr=float(pp[j].sum())-lc-uc+re
   assert max(abs(lr),abs(ur),abs(pr))<1e-6
   independent[k]['four_season_independent_sums'].append(dict(season=j,low_initial=li,low_final=lf,upper_initial=ui,upper_final=uf,evap_ocean=eo,evap_land=el,up=up,down=down,low_cond=lc,upper_cond=uc,upper_reevap=re,low_residual=lr,upper_residual=ur,rain_origin_residual=pr))
  layer_nat.append(np.stack([lay[n][:,cy,cx] for n in layerfields]))
  local_maps[k]={n:lay[n].mean(0).astype('f4') for n in ['local_lift','local_lee','local_cooling']}
 for name,co in country_codes:
  sel=code==co;orig=bp[:,cy[sel],cx[sel]];cur=nat[:,sel]
  rq[name]={'cells':int(sel.sum()),'annual_precip_mm':float(cur.sum(0).mean()),'D_annual_precip_mm':float(orig.sum(0).mean()),'delta_mm':float((cur-orig).sum(0).mean()),'season_precip_mm':cur.mean(1).tolist(),'runoff_mm_model_season':(z['runoff'][:,cy[sel],cx[sel]]/mask[cy[sel],cx[sel]]).mean(1).tolist()}
  if lay:
   rq[name]['layer_grid_column_diagnostics_season_mean']={n:lay[n][:,cy[sel],cx[sel]].mean(1).tolist() for n in layerfields}
   rq[name]['upper_origin_surface_rain_fraction']=float((lay['upper_cond'][:,cy[sel],cx[sel]]-lay['upper_reevap'][:,cy[sel],cx[sel]]).sum()/max(cur.sum(),1e-12))
 reports[k]={'output_sha256':q['output_sha256'],'old_region_pass':q['new_region_pass'],'old_contrast_pass':q['new_contrast_pass'],'failed_regions':[dict(id=v['id'],values=v['values'],failed=[a for a,b in v['checks'].items() if not b])for v in q['new_regions'] if not v['passed']],'failed_contrasts':[v for v in q['new_contrasts'] if not v['passed']],'max_atmosphere_residual':q['maximum_atmosphere_residual_mm_cell'],'max_land_residual':q['maximum_land_residual_mm_cell'],'global_precip_km3_model_year':float(ap.sum()*area/1e6),'global_land_precip_mm_model_year':float((ap*mask).sum()/mask.sum()),'global_land_runoff_km3_model_year':float((z['runoff_land_mm']*mask).sum()*area/1e6),'country':rq,'layer_summary':q.get('layer_summary')}
# Retain exact compact precipitation samples; layer regional sample diagnostic exact float64.
pout=out/'climate-comparison.npz';np.savez_compressed(pout,case=np.array(names),rows=r.astype('i2'),cols=c.astype('i2'),territory_reference_or_existing=code,height_D_m=h[r,c],precip_mm_model_season_native_coarse=np.stack(natP),global_annual_precip_mm_float32=np.stack(globalP).astype('f4'))
# For layer diagnostics use common coarse cells unique in restored terrain, avoid 25x redundant repeating values.
native_index=cy*600+cx;_,ix=np.unique(native_index,return_index=True);ix=np.sort(ix)
layer_out=out/'layer-comparison-samples.npz'
np.savez_compressed(layer_out,case=np.array(['G','GL']),fields=np.array(layerfields),rows=cy[ix].astype('i2'),cols=cx[ix].astype('i2'),seasonal_sample_float64=np.stack(layer_nat)[:,:,:,ix])
report={'status':'D fixed control vs G global two layer and GL local coupling, no adoption. Same D terrain, W109 L ocean arrays, same lower G D thermal/wind, same W57 paths. G/GL full 21 climate fields and 17 exact layer diagnostic fields stored separately in working output; compact samples only for review.','design_freeze':freeze,'D_control_sha256':sha(control),'local_module_sha256':localsha,'case_reports':reports,'independent_layer_mass_checks':independent,'compact_climate_file_sha256':sha(pout),'compact_climate_file_bytes':pout.stat().st_size,'compact_layer_sample_sha256':sha(layer_out),'compact_layer_sample_bytes':layer_out.stat().st_size}
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for k in ['G','GL']:
 (out/(k+'-review.json')).write_text(json.dumps(rev[k],ensure_ascii=False,indent=2)+'\n')
lines=['# WORLD112｜全球二層水蒸気 G / 局地微地形・海風結合 GL 比較','','W111 D 地形・W109 L海洋補正を固定した全球300×600・3モデル年×4季×128ステップの保守的な数値試作。事前固定 design-freeze.json、追加機構は全域共通。既存Dの21配列を対照として保持、Gでは旧Dの下層T/風5配列が完全一致。GLでは未解像の地形上昇・下降を交換率に、風上海面との熱差による局地冷却を陸温に追加、通常熱差風を一回補正。局地雨量の直接指定・国別マスク・水源追加なし。従来地形性凝結は上昇交換へ移し二重計上しない。局地モジュールf515e5f162ea...は独立検証済み。','','二層は大気圧・モーメンタムを解いた完全気象モデルではない。1km上層・6°C低下と交換率は既存設計尺度を参照した簡略化。水量はmm/model seasonの格子柱値、ゲーム時刻へ換算しない。上層凝結のうち下層湿度不足へ戻る量は雲滴蒸発代理、海域別蒸発源の追跡とは別。 NOAA循環・WAM2layers・2L-DRMは設計の考え方の参考のみ、既存モデルの再現とは主張しない。','','|ケース|旧17地点|旧5対比|ARE年降水|QAT|KWT|OMN|PSX|','|---|---:|---:|---:|---:|---:|---:|---:|']
for k in names:
 q=reports[k];lines.append('|'+ '|'.join([k,str(q['old_region_pass'])+'/17',str(q['old_contrast_pass'])+'/5']+[f"{q['country'][n]['annual_precip_mm']:.1f}" for n,_ in country_codes])+'|')
lines+=['','原本Dから各気候の変化、低/上の交換量・残差・初期/終期貯留・凝結・再蒸発量、上層由来地表降水の範囲、実データの独立4季質量計算はreview.json、12季詳細はG/GL-review.json。合格判定は旧17/5＋W110凍結新地域30ゲート、D局地構造と水/生態比較も必要。気候正式採用なし。','','再現: W112_LAYER_MODE=G または GL（GLのみW112_LOCAL_MODULE=local_model.py） python build-layered-climate.py W58 SHARED OUT L_OCEAN_NPZ OLD_W58_NPZ SHARED/L-from-C-height-patch.npz D-from-L-height-patch.npz。D対照固定のW112_D_CONTROLは既定ローカルパス、任意に同SHAの再取得先を指定可能。出力前局地モジュールSHA照合必須。compare-layered.py RUN_FOLDER SHARED D_CLIMATE_NPZ D_PATCH。全気候21配列と層別17配列の完全ローカル成果は再現できるため未採用案を重複保存せず、compact climateとlayer sampleを保存。']
(out/'README.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'cases':{k:{'17':q['old_region_pass'],'5':q['old_contrast_pass'],'failed':[v['id'] for v in q['failed_regions']],'countries':{n:round(v['annual_precip_mm'],3) for n,v in q['country'].items()},'layer_summary':q['layer_summary']} for k,q in reports.items()},'compact_bytes':[report['compact_climate_file_bytes'],report['compact_layer_sample_bytes']]},ensure_ascii=False))

