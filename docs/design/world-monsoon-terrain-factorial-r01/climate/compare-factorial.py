#!/usr/bin/env python3
"""WORLD111 frozen terrain×wind factorial, compare exact native/coarse states; preserve one baseline."""
import numpy as np, json,hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);s=Path(sys.argv[2]);fixed=Path(sys.argv[3]);dpatch=Path(sys.argv[4]);out=p/'comparison';out.mkdir(exist_ok=True)
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
hasharr=lambda x:hashlib.sha256(np.asarray(x).tobytes()).hexdigest()
frozen=json.loads((p/'design-freeze.json').read_text());assert frozen['runner_sha256']==sha(p/'build-factorial-climate.py')
ref=np.load(fixed);base=json.loads((s/'L-review.json').read_text());assert sha(fixed)==frozen['baseline_exact_w110_sha']==base['output_sha256']
names=['L','W','D','DW'];reviews={'L':base,**{k:json.loads((p/k/'review.json').read_text()) for k in names[1:]}}
lhash=base['native_height_sha256'];dhash=reviews['D']['native_height_sha256'];assert dhash==reviews['DW']['native_height_sha256'] and dhash!=lhash and reviews['W']['native_height_sha256']==lhash
for n,q in reviews.items():
 assert q['native_land_cells']==base['native_land_cells'] and q['native_ocean_cells']==base['native_ocean_cells'] and q['native_inland_cells']==base['native_inland_cells']
 assert len(q['mass_checks'])==12 and max(q['maximum_atmosphere_residual_mm_cell'],q['maximum_land_residual_mm_cell'],q['maximum_precip_partition_residual_mm_cell'])<1e-6
 for key in ['elevation-candidate.npz','island-patch.npz','terrain-C-patch.npz','combined-land-topology.npz','territorial-allocation-candidate.npz','preferred_height_input','old_W58']:
  assert q['source_hashes'][key]==base['source_hashes'][key],(n,key)
 if n!='L':
  if n in ['D','DW']:assert q['source_hashes']['candidate_height_input_1']==sha(dpatch)
  assert q['source_hashes']['current_ocean_candidate']==reviews['W']['source_hashes']['current_ocean_candidate']
  assert q['controls']==dict(diffusion=.035,monsoon_scale=1.,oro_scale=1.,ocean_evap_scale=1.,wind_mode=('old' if n=='D' else 'thermal-directed'))
  assert q['wind_gate_diagnostics']
# Same geometry reconstruction, native restored cells and D perturbation.
old=np.load(s/'elevation-candidate.npz');oldland=old['landmask'];h=old['height_m']
i=np.load(s/'island-patch.npz');a,b,c,d=i['crop'];oldland[a:b,c:d]=i['landmask'];h[a:b,c:d]=i['height_m']
z=np.load(s/'terrain-C-patch.npz');h[z['rows'],z['cols']]=z['height_m'];z=np.load(s/'L-from-C-height-patch.npz');h.ravel()[z['cell_id']]=z['height_m'];assert hasharr(h)==lhash
hd=h.copy();dd=np.load(dpatch)
assert dd['cell_id'].ndim==1 and dd['height_m'].shape==dd['cell_id'].shape;hd.ravel()[dd['cell_id']]=dd['height_m'];assert hasharr(hd)==dhash
land=np.load(s/'combined-land-topology.npz')['landmask'];assert (land.ravel()[dd['cell_id']]).all() and (hd[land]>0).all()
r,c=np.where(land&~oldland);assert len(r)==31755;cy,cx=r//5,c//5
owner=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'];codes=owner[r,c]
countries=[('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]
bp=ref['precip'];mask=ref['land_fraction'];cell_area=4*np.pi*1250**2/(300*600)
coarse_h0=np.where(land,h,0).reshape(300,5,600,5).mean((1,3))/np.maximum(mask,1e-12)
coarse_hd=np.where(land,hd,0).reshape(300,5,600,5).mean((1,3))/np.maximum(mask,1e-12)
case_reports={};native_P=[];native_T=[];annual_P=[]
paths={}
for k in names:
 f=fixed if k=='L' else p/k/'climate-candidate.npz';q=reviews[k];assert sha(f)==q['output_sha256'];z=np.load(f)
 for key in ['land_fraction','ocean_fraction','inland_fraction']:assert np.array_equal(z[key],ref[key])
 if k=='W':
  for key in ['temperature','land_temperature','sea_temperature']:assert np.array_equal(z[key],ref[key])
  assert not np.array_equal(z['wind_n'],ref['wind_n'])
 if k=='DW':
  dz=np.load(p/'D'/'climate-candidate.npz')
  for key in ['temperature','land_temperature','sea_temperature']:assert np.array_equal(z[key],dz[key])
  assert not np.array_equal(z['wind_n'],dz['wind_n'])
 pp=z['precip'];ap=pp.sum(0);nat=pp[:,cy,cx];native_P.append(nat);annual_P.append(ap)
 hh=hd if k in ['D','DW'] else h;ch=coarse_hd if k in ['D','DW'] else coarse_h0
 tn=z['land_temperature'][:,cy,cx]-.006*(hh[r,c]-ch[cy,cx]);native_T.append(tn)
 reg={}
 for name,code in countries:
  sel=codes==code;assert sel.any();orig=bp[:,cy[sel],cx[sel]];cur=nat[:,sel]
  groups={}
  # Fixed L altitude strata, so D does not silently change memberships
  for n,sel2 in [('L_below300m',sel&(h[r,c]<300)),('L_atleast300m',sel&(h[r,c]>=300))]:
   if sel2.any():groups[n]={'cells':int(sel2.sum()),'L_annual_precip_mm':float(bp[:,cy[sel2],cx[sel2]].sum(0).mean()),'case_annual_precip_mm':float(nat[:,sel2].sum(0).mean()),'season_precip_mm':nat[:,sel2].mean(1).tolist(),'actual_height_mean_m':float(hh[r[sel2],c[sel2]].mean())}
  reg[name]={'cells':int(sel.sum()),'mean_season_temperature_C':tn[:,sel].mean(1).tolist(),'L_annual_precip_mm':float(orig.sum(0).mean()),'annual_precip_mm':float(cur.sum(0).mean()),'delta_mm':float((cur-orig).sum(0).mean()),'relative_delta_pct':float(100*(cur.sum(0).mean()/orig.sum(0).mean()-1)),'season_precip_mm':cur.mean(1).tolist(),'p05_p50_p95_annual_mm':np.percentile(cur.sum(0),[5,50,95]).tolist(),'terrain_groups_fixed_membership':groups,'runoff_mm_model_season':(z['runoff'][:,cy[sel],cx[sel]]/mask[cy[sel],cx[sel]]).mean(1).tolist()}
 corr=q['proposed_corridors'];paths[k]=corr
 case_reports[k]={'output_sha256':q['output_sha256'],'native_height_sha256':q['native_height_sha256'],'controls':q.get('controls',{'wind_mode':'old'}),'new17_pass':q['new_region_pass'],'new5_pass':q['new_contrast_pass'],'failed_regions':[dict(id=v['id'],values=v['values'],failed=[a for a,b in v['checks'].items() if not b],criteria=v['criteria']) for v in q['new_regions'] if not v['passed']],'failed_contrasts':[v for v in q['new_contrasts'] if not v['passed']],'mass_atmosphere_residual':q['maximum_atmosphere_residual_mm_cell'],'mass_land_residual':q['maximum_land_residual_mm_cell'],'mass_partition_residual':q['maximum_precip_partition_residual_mm_cell'],'global_precip_km3_model_year':float(ap.sum()*cell_area/1e6),'global_land_precip_mm_model_year':float((ap*mask).sum()/mask.sum()),'global_land_runoff_km3_model_year':float((z['runoff_land_mm']*mask).sum()*cell_area/1e6),'countries':reg,'wind_gate_diagnostics':q.get('wind_gate_diagnostics')}
native_P=np.stack(native_P);annual_P=np.stack(annual_P);native_T=np.stack(native_T);inter={}
for name,code in countries:
 sel=codes==code;arr=native_P[:,:,sel].mean(2);wind=arr[1]-arr[0];terrain=arr[2]-arr[0];ix=arr[3]-arr[1]-arr[2]+arr[0]
 inter[name]={'wind_only_minus_L_mm_season':wind.tolist(),'terrain_only_minus_L_mm_season':terrain.tolist(),'interaction_mm_season':ix.tolist(),'wind_only_minus_L_mm_year':float(wind.sum()),'terrain_only_minus_L_mm_year':float(terrain.sum()),'interaction_mm_year':float(ix.sum()),'combined_minus_L_mm_year':float((arr[3]-arr[0]).sum())}
 assert abs((wind+terrain+ix-(arr[3]-arr[0])).sum())<1e-8
pout=out/'factorial-comparison.npz';np.savez_compressed(pout,case=np.array(names),rows=r.astype('i2'),cols=c.astype('i2'),territory_reference_or_existing=codes,height_L_m=h[r,c],height_D_m=hd[r,c],precip_mm_model_season_native_coarse=native_P,land_temperature_C_native_adjusted=native_T.astype('f4'),global_annual_precip_mm_float32=annual_P.astype('f4'))
ov=np.load('/tmp/livs-w109-ocean-work/L-ocean-current-candidate.npz');ocean_decoded={k:hasharr(ov[k]) for k in ov.files};assert ocean_decoded['ocean_air_adjustment']=='f95ae82eecace439129ee1dfe2db691ef6591eb95834ef6850d798544a3ea56d';assert ocean_decoded['land_air_adjustment']=='00cbabd33771481bb04b4a6bcbc1807f9a598fd3039330986fbc5608050a2e2d'
report={'status':'single predeclared terrain×wind candidate 2x2; same W109 L ocean boundary, no post-result tuning. W109 L is byte-identical W110 baseline, not repeated. Climate-only comparison not adopted. D directional subgrid barriers not introduced, native topography averaged to 300x600.','freeze':frozen,'D_patch_sha256':sha(dpatch),'D_changed_native_cells':int((hd!=h).sum()),'D_changed_coarse_height_cells':int((coarse_hd!=coarse_h0).sum()),'equal_land_and_ocean_fractions_all_cases':True,'W54_boundary_decoded_sha256':ocean_decoded,'W57_corridors_same_as_L':{k:paths[k]==paths['L'] for k in names},'case_reports':case_reports,'factorial_interaction':inter,'compact_npz_sha256':sha(pout),'compact_npz_bytes':pout.stat().st_size}
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for k in names:
 (out/(k+'-review.json')).write_text(json.dumps(reviews[k],ensure_ascii=False,indent=2)+'\n')
lines=['# WORLD111｜D地形×W熱差条件付きG01季節風','','W109 L（W110で21配列・NPZとも完全一致再走）から、D（新陸Dhofar候補地形のみ）、W（追加G01季節風の熱差条件のみ）、DW（両者）を独立した全球3モデル年×4季×128ステップで比較。W54のL海洋熱補正は全ケースで固定して初回の要因分離を行う。地形Dの新たな海洋フィードバックは未計算。W57経路同一性はreview参照。地形は元海陸形状を保ち、流体サブグリッド山越え係数を変更しない。','','Wルールは出力前に design-freeze.json を固定。L×(陸温−海温)を旧大陸性長さ110kmでならし、球面方向温度勾配の正成分を既存G01風の方向に投影。強度は元一般熱風尺度3/1.3で非線形に飽和、地域に雨量を指定しない。既存G01の季節・中心・幅・基本方向、東方季節風、一般熱風、極域/水平混合、蒸発、凝結の条件は保持。新案は圧力場の簡略比較で観測気象ではない。','','|条件|旧17|旧5対比|ARE年降水|QAT|KWT|OMN|PSX|','|---|---:|---:|---:|---:|---:|---:|---:|']
for k in names:
 q=case_reports[k];lines.append('|'+ '|'.join([k,str(q['new17_pass'])+'/17',str(q['new5_pass'])+'/5']+[f"{q['countries'][n]['annual_precip_mm']:.1f}" for n,_ in countries])+'|')
lines+=['','単位mm/model year。既存17地点の合否だけで新5地域や土壌・資源・地形・世界の採用を決めない。W110の事前固定新地域30ゲートと別担当のD地形/生態/水収支も照合する。各要因と交互作用は同一セル群でreview.json、mass checkは各ケースレビュー。','',f"地形Dは {report['D_changed_native_cells']} native cells、{report['D_changed_coarse_height_cells']} climate coarse cells変更。全ケース陸海分率一致。", '', '再現: W111_WIND_MODE=oldまたはthermal-directed python build-factorial-climate.py W58 SHARED OUT L_OCEAN_NPZ OLD_W58_NPZ SHARED/L-from-C-height-patch.npz [D-from-L-height-patch.npz]。全W110 control係数は既定値に固定。集計 compare-factorial.py RUN_FOLDER SHARED W109_L_CLIMATE_NPZ D_PATCH。compact NPZに4案新陸の季節降水float64、L/D標高、条件付き局地温度float32及び全球年降水float32。完全気候配列は各候補ローカル再現用で、正式未採用案を重複保存しない。']
(out/'README.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'cases':{k:{'17':q['new17_pass'],'5':q['new5_pass'],'regions':[v['id'] for v in q['failed_regions']],'country_annual_P':{n:round(v['annual_precip_mm'],3) for n,v in q['countries'].items()}} for k,q in case_reports.items()},'interaction':inter,'compact_bytes':report['compact_npz_bytes'],'W57_same':report['W57_corridors_same_as_L']},ensure_ascii=False))

