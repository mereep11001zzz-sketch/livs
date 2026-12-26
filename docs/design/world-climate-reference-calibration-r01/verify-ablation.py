"""Independent raw layer checks on three fixed W112 G perturbations. Does not rerun solver."""
import sys,pathlib,json,numpy as np,hashlib
G=pathlib.Path(sys.argv[1]);cl=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3]);check={};summary=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ck(k,v):check[k]=bool(v);assert check[k],k
g=np.load(G/'climate-candidate.npz');gl=np.load(G/'layer-diagnostics.npz')
static=['u_upper','v_upper','up_frac','down_frac','original_orographic_uplift','local_lift','local_lee','local_cooling']
for c in ['U','X','C']:
 f=cl/c;r=json.load(open(f/'review.json'));z=np.load(f/'climate-candidate.npz');a=np.load(f/'layer-diagnostics.npz')
 ck(c+'_raw_climate_sha',sha(f/'climate-candidate.npz')==r['output_sha256'])
 ck(c+'_same_lower_masks',all(np.array_equal(g[k],z[k]) for k in ['temperature','land_temperature','sea_temperature','wind_e','wind_n','land_fraction','ocean_fraction','inland_fraction']))
 ck(c+'_21_output_keys',set(z.files)==set(g.files))
 ck(c+'_17_layer_keys',set(a.files)==set(gl.files))
 A={k:a[k] for k in a.files}
 ck(c+'_finite',all(np.isfinite(v).all() for v in A.values()))
 ck(c+'_nonnegative_stores',all(np.min(A[k])>=-1e-9 for k in ['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','upper_q_initial','low_q_final','upper_q_final']))
 ck(c+'_local_disabled',all(not A[k].any() for k in ['local_lift','local_lee','local_cooling']))
 if c=='U':
  ck('U_upper_equals_lower',np.array_equal(A['u_upper'],z['wind_e']) and np.array_equal(A['v_upper'],z['wind_n']))
  ck('U_other_static_unchanged',all(np.array_equal(A[k],gl[k]) for k in static if k not in ['u_upper','v_upper']))
 elif c=='X':
  ck('X_fixed_exchange',np.all(A['up_frac']==.035) and np.all(A['down_frac']==.035))
  ck('X_other_static_unchanged',all(np.array_equal(A[k],gl[k]) for k in static if k not in ['up_frac','down_frac']))
 else:
  ck('C_other_static_unchanged',all(np.array_equal(A[k],gl[k]) for k in static))
  ck('C_no_reevap_finalyear',not A['upper_reevap'].any())
  ck('C_no_reevap_all12',all(e['sums']['upper_reevap']==0 for e in r['mass_checks']))
 P=z['precip'];ck(c+'_rain_partition_per_cell',np.max(np.abs(A['low_cond']+A['upper_cond']-A['upper_reevap']-P))<1e-9)
 for k in ['low','upper']:ck(c+'_'+k+'_season_continuity',np.array_equal(A[k+'_q_initial'][1:],A[k+'_q_final'][:-1]))
 for j in range(4):
  E=float(z['ocean_E'][j].sum()+z['land_E'][j].sum());U=float(A['up'][j].sum());D=float(A['down'][j].sum());Cl=float(A['low_cond'][j].sum());Cu=float(A['upper_cond'][j].sum());Re=float(A['upper_reevap'][j].sum());dl=float(A['low_q_final'][j].sum()-A['low_q_initial'][j].sum());du=float(A['upper_q_final'][j].sum()-A['upper_q_initial'][j].sum())
  lo=E-U+D-Cl+Re-dl;hi=U-D-Cu-du;col=E-float(P[j].sum())-dl-du
  ck(f'{c}_season{j}_layer_budget',max(abs(lo),abs(hi),abs(col))<1e-6)
 ck(c+'_12_ledger_rows',len(r['mass_checks'])==12)
 for j,e in enumerate(r['mass_checks']):
  s=e['sums'];lo=s['ocean_E']+s['land_E']-s['up']+s['down']-s['low_cond']+s['upper_reevap']-(e['lower_final_mm_cell_sum']-e['lower_initial_mm_cell_sum']);hi=s['up']-s['down']-s['upper_cond']-(e['upper_final_mm_cell_sum']-e['upper_initial_mm_cell_sum'])
  ck(f'{c}_ledger{j}_equations',max(abs(lo),abs(hi))<1e-6)
  ck(f'{c}_ledger{j}_reported_step_bounds',min(e['min_low_store'],e['min_upper_store'],e['min_storage'])>=-1e-9 and max(e[k] for k in ['max_per_step_horizontal_mass_residual','max_per_step_vertical_exchange_residual','max_per_step_surface_rain_residual','max_per_step_atmosphere_residual'])<1e-6)
 summary.append({'case':c,'P_global_mm_cell':float(P.sum()),'old17':r['new_region_pass'],'old5':r['new_contrast_pass'],'upper_surface_fraction':float((A['upper_cond'].sum()-A['upper_reevap'].sum())/P.sum()),'full_raw_SHA256':sha(f/'climate-candidate.npz'),'full_layer_SHA256':sha(f/'layer-diagnostics.npz')})
(out/'independent-ablation-qa.json').write_text(json.dumps({'checks':check,'count':len(check),'all_pass':all(check.values()),'summary':summary},indent=2)+'\n');print('all pass',len(check),summary)
