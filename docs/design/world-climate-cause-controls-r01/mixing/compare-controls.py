#!/usr/bin/env python3
"""WORLD110 matched 2×2 factorial analysis; no political-region-specific tuning."""
import numpy as np,json,hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);shared=Path(sys.argv[2]);fixed=Path(sys.argv[3]);out=p/'comparison';out.mkdir(exist_ok=True)
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
hasharr=lambda x:hashlib.sha256(np.asarray(x).tobytes()).hexdigest()
ref=np.load(fixed);names=['baseline-replay','diffusion-zero','monsoon-zero','both-zero']
reviews={k:json.loads((p/k/'review.json').read_text()) for k in names}
base=reviews[names[0]]; fixed_review=json.loads((shared/'L-review.json').read_text())
# Same height, topology, historic W58 screen, source paths, ocean decoded array hash.
for k,r in reviews.items():
 assert r['native_height_sha256']==fixed_review['native_height_sha256']
 assert r['native_land_cells']==fixed_review['native_land_cells'] and r['native_ocean_cells']==fixed_review['native_ocean_cells']
 assert r['proposed_corridors']==base['proposed_corridors']
 for n in ['elevation-candidate.npz','island-patch.npz','terrain-C-patch.npz','combined-land-topology.npz','territorial-allocation-candidate.npz','preferred_height_input','old_W58']:
  assert r['source_hashes'][n]==fixed_review['source_hashes'][n],(k,n)
 assert r['source_hashes']['current_ocean_candidate']==base['source_hashes']['current_ocean_candidate']
 assert len(r['mass_checks'])==12 and max(r['maximum_atmosphere_residual_mm_cell'],r['maximum_land_residual_mm_cell'],r['maximum_precip_partition_residual_mm_cell'])<1e-6
assert reviews['baseline-replay']['controls']==dict(diffusion=.035,monsoon_scale=1.,oro_scale=1.,ocean_evap_scale=1.)
assert reviews['diffusion-zero']['controls']==dict(diffusion=0.,monsoon_scale=1.,oro_scale=1.,ocean_evap_scale=1.)
assert reviews['monsoon-zero']['controls']==dict(diffusion=.035,monsoon_scale=0.,oro_scale=1.,ocean_evap_scale=1.)
assert reviews['both-zero']['controls']==dict(diffusion=0.,monsoon_scale=0.,oro_scale=1.,ocean_evap_scale=1.)
newland=np.load(shared/'combined-land-topology.npz')['landmask'];old=np.load(shared/'elevation-candidate.npz');oldland=old['landmask'];h=old['height_m']
i=np.load(shared/'island-patch.npz');a,b,c,d=i['crop'];oldland[a:b,c:d]=i['landmask'];h[a:b,c:d]=i['height_m'];c=np.load(shared/'terrain-C-patch.npz');h[c['rows'],c['cols']]=c['height_m'];l=np.load(shared/'L-from-C-height-patch.npz');h.ravel()[l['cell_id']]=l['height_m']
assert hasharr(h)==fixed_review['native_height_sha256']
r,c=np.where(newland&~oldland);assert len(r)==31755;cy,cx=r//5,c//5
owner=np.load(shared/'territorial-allocation-candidate.npz')['territorial_index_candidate'];code=owner[r,c]
countries=[('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]
baselineP=ref['precip'];annual0=baselineP.sum(0);mask=ref['land_fraction'];area=4*np.pi*1250**2/(300*600)
P4=[];newP4=[];cases={};baseline_exact={}
for k in names:
 f=p/k/'climate-candidate.npz';z=np.load(f);q=reviews[k];assert sha(f)==q['output_sha256']
 for key in ['land_fraction','ocean_fraction','inland_fraction','temperature','land_temperature','sea_temperature']:
  assert np.array_equal(z[key],ref[key]),(k,key)
 if k=='baseline-replay':
  assert set(z.files)==set(ref.files)
  for key in ref.files:
   x=ref[key];y=z[key];same=np.array_equal(x,y)
   baseline_exact[key]={'equal':bool(same),'fixed_decoded_sha256':hasharr(x),'replay_decoded_sha256':hasharr(y),'max_abs_difference':float(np.abs(x-y).max()) if x.dtype.kind!='b' else float(np.any(x!=y))}
  assert all(v['equal'] for v in baseline_exact.values()),baseline_exact
 # diffusion-only preserves wind when monsoon=1, monsoon-only must change wind.
 if q['controls']['monsoon_scale']==1:
  assert np.array_equal(z['wind_e'],ref['wind_e']) and np.array_equal(z['wind_n'],ref['wind_n'])
 else: assert not np.array_equal(z['wind_n'],ref['wind_n'])
 pp=z['precip'];ap=pp.sum(0);P4.append(ap);nat=pp[:,cy,cx];newP4.append(nat)
 reg={}
 for name,co in countries:
  sel=code==co;assert sel.any()
  orig=baselineP[:,cy[sel],cx[sel]];cur=nat[:,sel]
  groups={}
  for n,sel2 in [('below300m',sel&(h[r,c]<300)),('atleast300m',sel&(h[r,c]>=300))]:
   if sel2.any():
    a0=baselineP[:,cy[sel2],cx[sel2]];a1=nat[:,sel2]
    groups[n]={'cells':int(sel2.sum()),'baseline_annual_mm':float(a0.sum(0).mean()),'candidate_annual_mm':float(a1.sum(0).mean()),'baseline_season_mean_mm':a0.mean(1).tolist(),'candidate_season_mean_mm':a1.mean(1).tolist()}
  reg[name]={'cells':int(sel.sum()),'baseline_annual_mm':float(orig.sum(0).mean()),'annual_mm':float(cur.sum(0).mean()),'delta_mm':float((cur-orig).sum(0).mean()),'relative_delta_pct':float(100*(cur.sum(0).mean()/orig.sum(0).mean()-1)),'season_mean_mm':cur.mean(1).tolist(),'p05_p50_p95_annual_mm':np.percentile(cur.sum(0),[5,50,95]).tolist(),'terrain_groups':groups,'mean_runoff_mm_by_season':(z['runoff'][:,cy[sel],cx[sel]]/mask[cy[sel],cx[sel]]).mean(1).tolist()}
 cases[k]={'controls':q['controls'],'output_sha256':q['output_sha256'],'old17_pass':q['old_region_pass'],'new17_pass':q['new_region_pass'],'old5_contrasts_pass':q['old_contrast_pass'],'new5_contrasts_pass':q['new_contrast_pass'],'failed_regions':[dict(id=v['id'],values=v['values'],failed=[kk for kk,vv in v['checks'].items() if not vv],criteria=v['criteria']) for v in q['new_regions'] if not v['passed']],'failed_contrasts':[v for v in q['new_contrasts'] if not v['passed']],'atmospheric_mass_residual':q['maximum_atmosphere_residual_mm_cell'],'land_mass_residual':q['maximum_land_residual_mm_cell'],'global_precip_total_km3_per_model_year':float(ap.sum()*area/1e6),'global_land_precip_mm_per_model_year':float((ap*mask).sum()/mask.sum()),'global_land_runoff_km3_per_model_year':float((z['runoff_land_mm']*mask).sum()*area/1e6),'country':reg,'full_local_npz':'../'+k+'/climate-candidate.npz'}
newP=np.stack(newP4);gP=np.stack(P4)
interaction={}
for name,co in countries:
 sel=code==co;arr=newP[:,:,sel].mean(2);d=arr[1]-arr[0];m=arr[2]-arr[0];inter=arr[3]-arr[1]-arr[2]+arr[0]
 interaction[name]={'diffusion_zero_minus_baseline_mm_season':d.tolist(),'monsoon_zero_minus_baseline_mm_season':m.tolist(),'interaction_mm_season':inter.tolist(),'diffusion_zero_minus_baseline_mm_year':float(d.sum()),'monsoon_zero_minus_baseline_mm_year':float(m.sum()),'interaction_mm_year':float(inter.sum()),'both_zero_minus_baseline_mm_year':float((arr[3]-arr[0]).sum())}
 # Exact two-factor algebra, not independent additive assumption.
 assert abs(inter.sum()+d.sum()+m.sum()-(arr[3]-arr[0]).sum())<1e-8
compact=out/'controlled-comparison.npz';np.savez_compressed(compact,case=np.array(names),rows=r.astype('i2'),cols=c.astype('i2'),territory_reference_or_existing=code,height_m=h[r,c],precip_mm_model_season_native_coarse=newP,global_annual_precip_mm_float32=gP.astype('f4'))
report={'status':'Controlled matched full atmosphere tests; single controls and combined 2x2. No geography-specific parameter, no adoption, global annual visualization float32 only. Local full arrays retained separately.','fixed_commit':'aa8ecba2129afb25c3882a1d97a33017a1e7f6af','fixed_W109_L_sha256':sha(fixed),'runner_sha256':sha(p/'build-controlled-climate.py'),'baseline_all_exact':all(v['equal'] for v in baseline_exact.values()),'baseline_arrays':baseline_exact,'case_reports':cases,'factorial_interaction':interaction,'compact_npz_sha256':sha(compact),'compact_npz_bytes':compact.stat().st_size}
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for name in names:
 (out/(name+'-review.json')).write_text(json.dumps(reviews[name],ensure_ascii=False,indent=2)+'\n')
l=['# WORLD110｜大気の対称混合・G01季節風の独立比較','','W109固定 aa8ecba2129afb25c3882a1d97a33017a1e7f6af のL地形・W54海洋補正・W57の地理経路・W58の全規則を保持した3モデル年×4季×128ステップの全球再計算。W109コードblob f64c8c928bf1782b745256e750aaab89a2d49837 をパラメータ化し、基準再走、4近傍の対称混合のみ0、G01季節風加算のみ0、両方0を比較。東方季節風・一般風・極域対称混合・2回の移流は維持する。国別降雨目標を計算式に注入しない。L再走21配列の完全一致: '+str(report['baseline_all_exact'])+'。','','|条件|旧17地点|旧5対比|ARE年雨量|QAT|KWT|OMN|PSX|','|---|---:|---:|---:|---:|---:|---:|---:|']
for key in names:
 v=cases[key];l.append('|'+ '|'.join([key,str(v['new17_pass'])+'/17',str(v['new5_contrasts_pass'])+'/5']+[f"{v['country'][n]['annual_mm']:.1f}" for n,_ in countries])+'|')
l+=['','降水単位mm/model year。地形/海流の再比較なし、実際の降水観測値・ゲーム日換算・資源供給・正式自然採用の証拠ではない。単独の感度と交互作用の測定値はreview.jsonに保存。旧判定を破る条件は修正候補とせず、原因感度としてのみ比較する。','','再現: W110_DIFFUSION=.035 W110_MONSOON_SCALE=1 W110_ORO_SCALE=1 W110_OCEAN_EVAP_SCALE=1 python build-controlled-climate.py W58 SHARED OUT L_OCEAN_NPZ OLD_W58_NPZ SHARED/L-from-C-height-patch.npz。対象の環境変数だけ変える。次にpython compare-controls.py RUN_FOLDER SHARED W109_L_CLIMATE_NPZ。各runのレビューと5新国・低地高地の値を保存。','compact NPZには4ケースの新陸31755セルに対応する季節降水（元は300×600粗格子値、float64）及び全世界年降水（可視化float32）を保存。完全気候配列は再現用ローカル成果で、未採用案の巨大重複ファイルをGitに保存しない。']
(out/'README.md').write_text('\n'.join(l)+'\n')
print(json.dumps({'baseline_exact':report['baseline_all_exact'],'cases':{k:{'17':v['new17_pass'],'5':v['new5_contrasts_pass'],'regions':[x['id'] for x in v['failed_regions']],'countries':{n:round(q['annual_mm'],3) for n,q in v['country'].items()}} for k,v in cases.items()},'factorial':interaction,'compact_bytes':report['compact_npz_bytes']},ensure_ascii=False))

