#!/usr/bin/env python3
"""Actual output audit; compare the 2x2 factorial G/E/H/EH, D/U external controls."""
import numpy as np, json, hashlib, sys
from pathlib import Path
p=Path(sys.argv[1]);src=Path(sys.argv[2]);out=p/'comparison';out.mkdir(exist_ok=True)
dirs=dict(D=Path('/tmp/livs-w111-climate/D'),G=Path('/tmp/livs-w112-climate/G'),U=Path('/tmp/livs-w113-climate/U'),E=p/'E',H=p/'H',EH=p/'EH')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ah=lambda a:hashlib.sha256(np.asarray(a).tobytes()).hexdigest()
land0=np.load(src/'elevation-candidate.npz')['landmask'];island=np.load(src/'island-patch.npz');a,b,c,d=island['crop'];land0[a:b,c:d]=island['landmask']
land=np.load(src/'combined-land-topology.npz')['landmask'];iy,ix=np.where(land&~land0);cy,cx=iy//5,ix//5;assert len(iy)==31755
owner=np.load(src/'territorial-allocation-candidate.npz')['territorial_index_candidate'];country=owner[iy,ix];unique=np.unique(cy*600+cx);uy,ux=np.divmod(unique,600)
regs=[('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)];cases={};arrays={};ind={};precips=[];annual=[];samples=[];lay_names=['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','upper_q_initial','low_q_final','upper_q_final','up_frac','down_frac','original_orographic_uplift','local_lift','local_lee','local_cooling','u_upper','v_upper']
fields=('temperature','land_temperature','sea_temperature','wind_e','wind_n','land_fraction','ocean_fraction','inland_fraction')
lf0=None
for k,folder in dirs.items():
 r=json.load(open(folder/'review.json'));z=np.load(folder/'climate-candidate.npz');assert sha(folder/'climate-candidate.npz')==r['output_sha256']
 P=z['precip'];lf=z['land_fraction'];assert np.isfinite(P).all() and P.min()>=0
 if lf0 is None:lf0=lf
 assert np.array_equal(lf,lf0)
 hashes={n:{'shape':z[n].shape,'dtype':str(z[n].dtype),'decoded_sha256':ah(z[n])} for n in z.files}
 info={'fields':{n:hashes[n]['decoded_sha256'] for n in fields},'climate_hashes':hashes,'native_height_sha256':r['native_height_sha256'],'climate_file_sha256':r['output_sha256'],'controls':r['controls'],'old17_pass':r['new_region_pass'],'old5_pass':r['new_contrast_pass'],'failed_regions':[v['id'] for v in r['new_regions'] if not v['passed']],'countries':{q['reference']:sum(q['mean_precip_mm']) for q in r['new_countries']},'global_land_P_mean':float((P.sum(0)*lf).sum()/lf.sum()),'global_ocean_P_mean':float((P.sum(0)*z['ocean_fraction']).sum()/z['ocean_fraction'].sum()),'model_years':r['model_years'],'season_steps':r['season_steps'],'new_regions':r['new_regions'],'new_contrasts':r['new_contrasts']}
 assert r['model_years']==3 and r['season_steps']==128 and len(r['mass_checks'])==12
 if k!='D':
  zp=folder/'layer-diagnostics.npz';assert sha(zp)==r['layer_summary']['full_layer_npz_sha256'];v=np.load(zp);layer={n:v[n] for n in lay_names};assert all(a.shape==(4,300,600) and np.isfinite(a).all() for a in layer.values())
  for n in lay_names[:-2]: assert (layer[n]>=-1e-9).all()
  assert layer['up_frac'].max()<=.24 and layer['down_frac'].max()<=.24
  for n in ['local_lift','local_lee','local_cooling']:assert not layer[n].any()
  assert np.array_equal(layer['low_q_final'][:-1],layer['low_q_initial'][1:]) and np.array_equal(layer['upper_q_final'][:-1],layer['upper_q_initial'][1:])
  err=float(np.abs(layer['low_cond']+layer['upper_cond']-layer['upper_reevap']-P).max());assert err<1e-8
  res=[]
  for j in range(4):
   sm=lambda n:float(layer[n][j].sum());eo=float(z['ocean_E'][j].sum());el=float(z['land_E'][j].sum());up,down,lc,uc,re,li,lf,ui,uf=[sm(n) for n in ['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','low_q_final','upper_q_initial','upper_q_final']]
   lr=eo+el-up+down-lc+re-(lf-li);ur=up-down-uc-(uf-ui);pr=float(P[j].sum())-lc-uc+re
   assert max(abs(lr),abs(ur),abs(pr))<1e-6
   res.append(dict(season=j,low_residual=lr,upper_residual=ur,precip_residual=pr))
  info.update(layer_hashes={n:ah(v) for n,v in layer.items()},layer_file_sha256=sha(zp),independent_rain_identity_max_mm=err,independent_year3_season_residuals=res,producer_all_12_seasons_max_residual=max(abs(r['maximum_atmosphere_residual_mm_cell']),abs(r['maximum_land_residual_mm_cell']),abs(r['maximum_precip_partition_residual_mm_cell'])))
  assert info['producer_all_12_seasons_max_residual']<1e-6
  if k in ['G','E','H','EH']:
   samples.append(np.stack([layer[n][:,uy,ux] for n in lay_names]))
 annual.append(P.sum(0).astype('f4'));precips.append(P[:,cy,cx]);cases[k]=info
 if k in ['E','H','EH']: (out/(k+'-review.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
# Strict independent factor-isolation checks (upper change must not alter same-geometry lower calculation).
checks={}
for a,b in [('G','H'),('E','EH')]:
 checks[a+'-'+b]={'same_native_height':cases[a]['native_height_sha256']==cases[b]['native_height_sha256'],**{n:cases[a]['fields'][n]==cases[b]['fields'][n] for n in fields},**{n:cases[a]['layer_hashes'][n]==cases[b]['layer_hashes'][n] for n in ['up_frac','down_frac','original_orographic_uplift']}}
 assert all(checks[a+'-'+b].values()),checks[a+'-'+b]
for a in ['E','H','EH']:
 assert cases[a]['fields']['sea_temperature']==cases['G']['fields']['sea_temperature']
 for n in ['land_fraction','ocean_fraction','inland_fraction']:assert cases[a]['fields'][n]==cases['G']['fields'][n]
assert cases['E']['native_height_sha256']!=cases['G']['native_height_sha256']
assert cases['H']['layer_hashes']['u_upper']!=cases['G']['layer_hashes']['u_upper']
assert cases['EH']['layer_hashes']['u_upper']!=cases['E']['layer_hashes']['u_upper']
factor={}
for name,_ in regs:
 q={k:cases[k]['countries'][name] for k in ['G','E','H','EH']}
 factor[name]={'terrain_E_minus_G':q['E']-q['G'],'upper_H_minus_G':q['H']-q['G'],'combined_EH_minus_G':q['EH']-q['G'],'interaction_EH_minus_E_minus_H_plus_G':q['EH']-q['E']-q['H']+q['G']}
np.savez_compressed(out/'climate-comparison.npz',case=np.array(list(dirs)),rows=iy.astype('i2'),cols=ix.astype('i2'),territory=country,precip_native_coarse=np.stack(precips),global_annual_precip_float32=np.stack(annual))
np.savez_compressed(out/'layer-comparison-samples.npz',case=np.array(['G','E','H','EH']),fields=np.array(lay_names),rows=uy.astype('i2'),cols=ux.astype('i2'),seasonal_sample_float64=np.stack(samples))
report={'scope':'G/E/H/EH design factorial on same immutable masks, D/U external controls. Native full originals retained in scratch; exact per-array and original hashes, compact samples saved. Not final adoption.','cases':cases,'factor_isolation':checks,'country_factorial_effects':factor,'compact_files':{x.name:{'sha256':sha(x),'bytes':x.stat().st_size} for x in [out/'climate-comparison.npz',out/'layer-comparison-samples.npz']}}
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'cases':{k:{'17':v['old17_pass'],'5':v['old5_pass'],'countries':v['countries']}for k,v in cases.items()},'factorial':factor,'compact':report['compact_files']},ensure_ascii=False))
