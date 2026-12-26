#!/usr/bin/env python3
"""Exact fixed-field checks across ablations; no model simulation or score-threshold change."""
import argparse,pathlib,numpy as np,json
p=argparse.ArgumentParser();p.add_argument('--base',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('cases',nargs='+');a=p.parse_args()
b=np.load(a.base/'climate-candidate.npz');g=np.load(a.base/'layer-diagnostics.npz');report={}
for spec in a.cases:
 name,path=spec.split(':',1);d=pathlib.Path(path);z=np.load(d/'climate-candidate.npz');x=np.load(d/'layer-diagnostics.npz')
 checks={k+'_exact_G':bool(np.array_equal(b[k],z[k])) for k in ('temperature','land_temperature','sea_temperature','wind_e','wind_n','land_fraction','ocean_fraction','inland_fraction','ocean_E')}
 checks.update({k+'_exact_G':bool(np.array_equal(g[k],x[k])) for k in ('original_orographic_uplift','local_lift','local_lee','local_cooling')})
 if name=='U':
  checks.update(U_upper_wind_exact_lower=bool(np.array_equal(x['u_upper'],z['wind_e']) and np.array_equal(x['v_upper'],z['wind_n'])),U_both_exchange_exact_G=bool(np.array_equal(x['up_frac'],g['up_frac']) and np.array_equal(x['down_frac'],g['down_frac'])))
 elif name=='X':
  checks.update(X_both_winds_exact_G=bool(np.array_equal(x['u_upper'],g['u_upper']) and np.array_equal(x['v_upper'],g['v_upper'])),X_both_exchange_const_0035=bool(np.all(x['up_frac']==.035) and np.all(x['down_frac']==.035)))
 elif name=='C':
  checks.update(C_both_winds_exact_G=bool(np.array_equal(x['u_upper'],g['u_upper']) and np.array_equal(x['v_upper'],g['v_upper'])),C_both_exchange_exact_G=bool(np.array_equal(x['up_frac'],g['up_frac']) and np.array_equal(x['down_frac'],g['down_frac'])),C_reevap_exact_zero=not bool(np.count_nonzero(x['upper_reevap'])))
 report[name]={'checks':checks,'all_checks_pass':all(checks.values()),'scope':'U replaces full horizontal operator including cap and diffusion, not just velocity vector. Exact low/upper transfer operator arrays not persisted; source assignment reviewed. X only vertical exchange policy; C condensation convention; full per-step fields not persisted.'}
 print(name,checks)
a.out.write_text(json.dumps(report,indent=2)+'\n')
