#!/usr/bin/env python3
"""Independent seasonal water-mass readback; no new simulation. Totals year1/2 are production ledger only; year3 also exact arrays."""
import argparse,pathlib,numpy as np,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('cases',nargs='+');a=p.parse_args()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lookup(m,k):return m[k]
eps=1e-6
result={}
for spec in a.cases:
 name,path=spec.split(':',1);d=pathlib.Path(path);r=json.loads((d/'review.json').read_text());x=np.load(d/'climate-candidate.npz');z=np.load(d/'layer-diagnostics.npz')
 ck={'climate_sha':sha(d/'climate-candidate.npz')==r['output_sha256'],'layers_sha':sha(d/'layer-diagnostics.npz')==r['layer_summary']['full_layer_npz_sha256']}
 moist=['up','down','low_cond','upper_cond','upper_reevap','low_q_initial','upper_q_initial','low_q_final','upper_q_final']
 keys=moist+['u_upper','v_upper','up_frac','down_frac','original_orographic_uplift','local_lift','local_lee','local_cooling']
 ck['array_shapes_finite']=all(z[k].shape==(4,300,600) and np.isfinite(z[k]).all() for k in keys)
 ck['array_all_moisture_nonnegative']=all(float(z[k].min())>=-1e-9 for k in moist)
 ck['transfer_fraction_range']=all(float(z[k].min())>=0 and float(z[k].max())<=1 for k in ['up_frac','down_frac'])
 ck['reevap_bound']=bool(np.all(z['upper_reevap']<=z['upper_cond']+1e-9))
 rainpt=max(float(np.abs(z['low_cond']+z['upper_cond']-z['upper_reevap']-x['precip']).max()),0.)
 ck['precip_origin_each_cell']=rainpt<1e-9
 if name=='C':ck['C_no_reevap_exact']=bool(np.count_nonzero(z['upper_reevap'])==0 and all(q['sums']['upper_reevap']==0 for q in r['mass_checks']))
 ck['array_season_boundary_exact']=all(np.array_equal(z[f'{k}_q_final'][:-1],z[f'{k}_q_initial'][1:]) for k in ['low','upper'])
 rows=[];prev=None
 for m in r['mass_checks']:
  s=m['sums'];yr=m['year'];j=m['season'];li=m['lower_initial_mm_cell_sum'];lf=m['lower_final_mm_cell_sum'];ui=m['upper_initial_mm_cell_sum'];uf=m['upper_final_mm_cell_sum']
  E=s['ocean_E']+s['land_E'];lo=li+E+s['down']+s['upper_reevap']-s['up']-s['low_cond']-lf;up=ui+s['up']-s['down']-s['upper_cond']-uf;total=li+ui+E-s['P']-lf-uf;rain=s['low_cond']+s['upper_cond']-s['upper_reevap']-s['P']
  residual={'lower':lo,'upper':up,'combined':total,'rain':rain,'combined_minus_layer_sum':total-lo-up}
  tests={'ledger_nonnegative':min(li,lf,ui,uf,*s.values())>=-1e-9,'ledger_mass':max(map(abs,residual.values()))<eps,'history_continuity':prev==[li,ui] if prev else li==0 and ui==0,'producer_step_minima':min(m['min_low_store'],m['min_upper_store'],m['min_storage'])>=-1e-9,'producer_step_operator_residual':max(m[k] for k in ['max_per_step_horizontal_mass_residual','max_per_step_vertical_exchange_residual','max_per_step_surface_rain_residual','max_per_step_atmosphere_residual'])<eps,'producer_step_fraction_bounds':max(m['max_low_horizontal_outflow_fraction'],m['max_upper_horizontal_outflow_fraction'],m['min_max_up_fraction'][1],m['min_max_down_fraction'][1])<=1 and min(m['min_max_up_fraction'][0],m['min_max_down_fraction'][0])>=0}
  prev=[lf,uf];raw=None
  if yr==3:
   arr={k:float(z[k][j].sum()) for k in moist};arr.update({k:float(x[k][j].sum()) for k in ['ocean_E','land_E']});arr['P']=float(x['precip'][j].sum())
   refs={**{k:s[k] for k in ['up','down','low_cond','upper_cond','upper_reevap','ocean_E','land_E','P']},'low_q_initial':li,'low_q_final':lf,'upper_q_initial':ui,'upper_q_final':uf}
   diff=max(abs(v-refs[k]) for k,v in arr.items())
   raw={'array_ledger_difference':diff,'lower':arr['low_q_initial']+arr['ocean_E']+arr['land_E']+arr['down']+arr['upper_reevap']-arr['up']-arr['low_cond']-arr['low_q_final'],'upper':arr['upper_q_initial']+arr['up']-arr['down']-arr['upper_cond']-arr['upper_q_final'],'exchange_cancel':(arr['down']-arr['up'])+(arr['up']-arr['down'])}
   tests['exact_arrays_totals_agree']=diff<eps;tests['array_layer_mass']=max(map(abs,raw.values()))<eps
  rows.append(dict(year=yr,season=j,ledger_recomputed_residual_mm_cell=residual,tests=tests,year3_exact_array_recompute=raw))
 ck['full_12_rows']=len(rows)==12 and [(m['year'],m['season']) for m in rows]==[(i,j) for i in (1,2,3) for j in range(4)]
 ck['all_rows']=all(all(m['tests'].values()) for m in rows)
 result[name]={'checks':ck,'all_checked_pass':all(ck.values()),'rows':rows,'max_grid_cell_rain_residual_mm':rainpt,'array_minmax':{k:[float(z[k].min()),float(z[k].max())] for k in keys},'not_independently_verified':['first two model years exact grid values (not saved; totals only)','all stepwise transfer donor storage constraint (no per-step donor arrays; producer fraction and minima records checked)','atmospheric dynamical realism (illustrative moisture layers only)']}
 print(name,ck)
a.out.write_text(json.dumps(result,indent=2)+'\n')
