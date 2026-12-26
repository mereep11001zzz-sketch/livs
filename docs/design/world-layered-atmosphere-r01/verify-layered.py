"""Read-only global two-layer water/energy-proxy interface audit from saved raw arrays.
Whole-column and per-layer global conservation; no assertion of calibrated atmospheric physics."""
import sys, pathlib, json, hashlib, numpy as np
f=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);errors={};checks={}; rows=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ck(k,v):checks[k]=bool(v);assert checks[k],k
for case in ['G','GL']:
 p=f/case;r=json.load(open(p/'review.json'));z=np.load(p/'climate-candidate.npz');q=np.load(p/'layer-diagnostics.npz')
 # Check actual output arrays, 4 seasons × 300×600, all finite and bounded.
 required='up down low_cond upper_cond upper_reevap low_q_initial upper_q_initial low_q_final upper_q_final u_upper v_upper up_frac down_frac original_orographic_uplift local_lift local_lee local_cooling'.split()
 ck(case+'_required_layer_keys',all(k in q for k in required))
 Q={k:q[k] for k in required};Z={k:z[k] for k in ['precip','land_E','ocean_E','land_fraction','land_temperature','sea_temperature']}
 ck(case+'_shape_finite',all(a.shape==(4,300,600) and np.isfinite(a).all() for a in Q.values()))
 for k in required:
  if k in ('u_upper','v_upper','local_cooling'):continue
  ck(case+'_'+k+'_nonnegative',(Q[k]>=-1e-9).all())
 ck(case+'_transfer_fractions',all(np.all(Q[k]<=.24+1e-12) for k in ('up_frac','down_frac')))
 ck(case+'_local_bounds',all(np.all(Q[k]<=.13+1e-12) for k in ('local_lift','local_lee')) and np.all((Q['local_cooling']<=1e-12)&(Q['local_cooling']>=-4-1e-12)))
 ck(case+'_local_over_ocean_zero',all(np.all(Q[k][:,Z['land_fraction']==0]==0) for k in ('local_lift','local_lee','local_cooling')))
 ck(case+'_evaporation_bounded_by_condensate',(Q['upper_reevap']<=Q['upper_cond']+1e-9).all())
 ck(case+'_rain_origin_per_cell',np.max(np.abs(Q['low_cond']+Q['upper_cond']-Q['upper_reevap']-Z['precip']))<1e-9)
 for k in ['low','upper']:
  ck(case+'_'+k+'_season_storage_continuity',np.array_equal(Q[k+'_q_initial'][1:],Q[k+'_q_final'][:-1]))
 for i in range(4):
  E=float(Z['ocean_E'][i].sum()+Z['land_E'][i].sum());U=float(Q['up'][i].sum());D=float(Q['down'][i].sum());Cl=float(Q['low_cond'][i].sum());Cu=float(Q['upper_cond'][i].sum());V=float(Q['upper_reevap'][i].sum());P=float(Z['precip'][i].sum());dl=float(Q['low_q_final'][i].sum()-Q['low_q_initial'][i].sum());du=float(Q['upper_q_final'][i].sum()-Q['upper_q_initial'][i].sum())
  a=E-U+D-Cl+V-dl;b=U-D-Cu-du;c=E-P-dl-du
  ck(f'{case}_season{i}_layer_mass',max(abs(a),abs(b),abs(c))<1e-6)
  rows.append({'case':case,'season':i,'E':E,'P':P,'up':U,'down':D,'low_cond':Cl,'upper_cond':Cu,'reevap':V,'lower_change':dl,'upper_change':du,'lower_residual':a,'upper_residual':b,'column_residual':c,'net_upper_surface_P_fraction':(Cu-V)/P})
 # Ledger across all three model years (including per-step maxima, not re-execution).
 old=r['mass_checks'];ck(case+'_ledger_12',len(old)==12)
 for n,e in enumerate(old):
  ss=e['sums'];dl=e['lower_final_mm_cell_sum']-e['lower_initial_mm_cell_sum'];du=e['upper_final_mm_cell_sum']-e['upper_initial_mm_cell_sum']
  a=ss['ocean_E']+ss['land_E']-ss['up']+ss['down']-ss['low_cond']+ss['upper_reevap']-dl;b=ss['up']-ss['down']-ss['upper_cond']-du
  ck(f'{case}_ledger{n}_layer_equations',max(abs(a),abs(b))<1e-6 and abs(a-e['low_layer_residual_mm_cell'])<1e-6 and abs(b-e['upper_layer_residual_mm_cell'])<1e-6)
  ck(f'{case}_ledger{n}_step_bounds',min(e['min_low_store'],e['min_upper_store'],e['min_storage'])>=-1e-9 and max(e[k] for k in ['max_per_step_horizontal_mass_residual','max_per_step_vertical_exchange_residual','max_per_step_surface_rain_residual','max_per_step_atmosphere_residual'])<1e-6)
  if n:ck(f'{case}_ledger{n}_continuity',abs(e['lower_initial_mm_cell_sum']-old[n-1]['lower_final_mm_cell_sum'])<1e-6 and abs(e['upper_initial_mm_cell_sum']-old[n-1]['upper_final_mm_cell_sum'])<1e-6)
 if case=='G':
  ck('G_local_zero',all(not np.any(Q[k]) for k in ('local_lift','local_lee','local_cooling')))
  G_temp=Z['land_temperature'].copy();G_upper_winds=[Q['u_upper'].copy(),Q['v_upper'].copy()]
 else:
  # cooling from same native terrain and atmosphere, not a second height lapse.
  ck('GL_local_cooling_matches_thermal_difference',np.max(np.abs(Z['land_temperature']-G_temp-Q['local_cooling']))<1e-12)
  ck('GL_upper_winds_unchanged',all(np.array_equal(v,Q[k]) for v,k in zip(G_upper_winds,['u_upper','v_upper'])))
  ck('GL_local_fields_active',any(np.any(Q[k]) for k in ('local_lift','local_lee','local_cooling')))
json.dump({'checks':checks,'count':len(checks),'all_pass':all(checks.values()),'final_year_ledger_independent':rows},open(out/'independent-layer-qa.json','w'),indent=2);print('Independent check count',len(checks),'all pass',all(checks.values()))
