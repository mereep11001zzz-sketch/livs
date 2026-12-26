#!/usr/bin/env python3
"""W116 independent physical moisture column QA; distinguishes numerical mass from dynamical closure."""
import argparse,pathlib,numpy as np,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('cases',nargs='+');a=p.parse_args()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ash(v):return hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
g=9.80665;res={};tol=1e-5
for spec in a.cases:
 name,path=spec.split(':',1);d=pathlib.Path(path);r=json.loads((d/'review.json').read_text());x=np.load(d/'climate-candidate.npz');z=np.load(d/'physical-column-diagnostics.npz')
 ps=z['surface_pressure_Pa'];pm=z['p_interfaces_Pa'];hi=z['height_interfaces_m'];mass=z['air_mass_kg_m2'];cap=z['capacity_mm'];temp=z['temperature_K'];vp=z['vapour_initial'];vf=z['vapour_final'];qt=z['qsat_kgkg']
 ck={'SHA_climate':sha(d/'climate-candidate.npz')==r['output_sha256'],'SHA_physical_column':sha(d/'physical-column-diagnostics.npz')==r['physical_column_sha256'],'all_array_hashes':all(ash(z[k])==v['decoded_sha256'] and list(z[k].shape)==list(v['shape']) for k,v in r['physical_diagnostic_arrays'].items()),'all_finite':all(np.isfinite(z[k]).all() for k in z.files),'pressure_positive_descending':bool((ps>0).all() and (np.diff(pm,axis=1)<0).all()),'height_ascending':bool((np.diff(hi,axis=1)>0).all()),'mass_capacity_positive':bool((mass>0).all() and (cap>0).all()),'qsat_between_0_and_1':bool((qt>0).all() and (qt<1).all()),'temp_K_positive':bool((temp>0).all()),'year3_vapour_nonnegative':bool((vp>=0).all() and (vf>=0).all()),'year3_end_saturation_cap':bool(np.max(vf/cap)<=1+1e-10),'year3_vapour_boundary_exact':bool(np.array_equal(vf[:-1],vp[1:])),'year3_virga_condensation_bound':bool((z['virga']>=0).all() and (z['virga']<=z['hi_cond']+1e-9).all()),'year3_positive_transfers':all(float(z[k].min())>=-1e-9 for k in ['lo_cond','hi_cond','exchange_up','exchange_down']),'actual_clock':r['model_years']==3 and r['season_steps']==56 and r['controls']['seconds_per_step']==21600}
 massres=float(np.abs(mass.sum(1)-ps*.7/g).max())
 interface_mass=float(np.abs(mass-(pm[:,:-1]-pm[:,1:])/g).max())
 rainres=float(np.abs(z['lo_cond']+z['hi_cond']-z['virga']-x['precip']).max())
 ck.update(active_column_mass_relation=massres<1e-8,layer_mass_pressure_relation=interface_mass<1e-8,cell_rain_origin=rainres<1e-9)
 prev=None;rows=[]
 for m in r['mass_checks']:
  q=m['sums'];j=m['season'];yr=m['year'];A=m['initial_water_mm_cell']+q['ocean_E']+q['land_E']-q['P']-m['final_water_mm_cell'];B=m['initial_land_water_mm_cell']+q['land_P']-q['land_E']-q['runoff']-m['final_land_water_mm_cell'];P=q['P']-q['land_P']-q['ocean_P']-q['inland_P'];R=q['P']-q['lo_cond']-q['hi_cond']+q['virga']
  tests={'column_land_partition_and_rain':max(abs(A),abs(B),abs(P),abs(R))<tol,'season_continuity':prev==[m['initial_water_mm_cell'],m['initial_land_water_mm_cell']] if prev else True,'producer_step_numerical_limits':m['min_storage']>=-1e-9 and m['max_relative_saturation']<=1+1e-10 and max(m['max_per_step_atmosphere_residual'],m['max_per_step_horizontal_mass_residual'],m['max_per_step_land_residual'])<tol}
  prev=[m['final_water_mm_cell'],m['final_land_water_mm_cell']];raw=None
  if yr==3:
   arr={k:float(z[k][j].sum()) for k in ['lo_cond','hi_cond','virga','exchange_up','exchange_down']};arr.update({k:float(x[k][j].sum()) for k in ['land_P','ocean_P','inland_P','ocean_E','land_E','runoff']});arr['P']=float(x['precip'][j].sum())
   qlo0,qhi0=vp[j].sum((1,2));qlo1,qhi1=vf[j].sum((1,2))
   lo=float(qlo0+arr['ocean_E']+arr['land_E']-arr['exchange_up']+arr['exchange_down']-arr['lo_cond']+arr['virga']-qlo1)
   hi0=float(qhi0+arr['exchange_up']-arr['exchange_down']-arr['hi_cond']-qhi1)
   maxdur=max(abs(v-q[k]) for k,v in arr.items());arrbegin=float(vp[j].sum());arrend=float(vf[j].sum())
   tests['all_year3_arrays_match_ledger']=max(maxdur,abs(arrbegin-m['initial_water_mm_cell']),abs(arrend-m['final_water_mm_cell']))<tol
   tests['year3_independent_layer_column']=max(abs(lo),abs(hi0))<tol
   raw={'lower_layer_mass_residual_mm_cell':lo,'upper_layer_mass_residual_mm_cell':hi0,'array_ledger_max_abs':maxdur}
  rows.append({'year':yr,'season':j,'total_column_mass_residual':A,'land_residual':B,'partition_residual':P,'rain_residual':R,'year3_exact_layer_residuals':raw,'tests':tests})
 ck['all_12_ledger_rows']=len(rows)==12 and all(all(q['tests'].values()) for q in rows)
 air=z['prescribed_air_mass_residual_kg_m2'];relative=np.abs(air)/mass.sum(1);airq=[np.percentile(relative[i],[50,95,99,100]).tolist() for i in range(4)]
 res[name]={'checks':ck,'all_numerical_checks_pass':all(ck.values()),'mass_interface_residual_kg_m2':interface_mass,'mass_active_column_residual_kg_m2':massres,'rain_origin_residual_mm':rainres,'rows':rows,'prescribed_dry_air_local_relative_mass_residual':airq,'deliberately_not_acceptance':['local dry-air continuity not solved; nonzero dry-air residual recorded','latent heating diagnostic only, energy closure not solved','stepwise donor arrays and individual layer starts/ends first two model years not saved','inland water evaporation omitted','legacy 128 step W110 gate values not comparable to physical56-day amounts; frozen raw count only']}
 print(name,ck,airq)
a.out.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
