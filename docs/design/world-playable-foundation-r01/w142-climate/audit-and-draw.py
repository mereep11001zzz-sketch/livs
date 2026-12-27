"""Audit actual annual results against W141 freeze; visualize published fixture output only."""
import json,sys,hashlib,math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w142-climate')
w141=json.loads(Path('w141-hydro/coupled-results.json').read_text())['cases']
primary=P/'final-run/coupled-results.json'
candidate=json.loads(primary.read_text())['cases'] if primary.exists() else {}
r0=json.loads((P/'coupled-results.json').read_text())['cases']
# Publication allows explicit R0 evidence while final rerun incomplete, never silently mix.
rows=[];cases={}
for n,o in r0.items():
 x=candidate.get(n,o);variant='R1' if n in candidate else 'R0'
 cases[n]=x
 init=np.array(x['initial_totals']);end=np.array(x['final_totals'])
 res=end-init-np.array([0,0,x['radiation']['SW']-x['radiation']['OLR']])
 rel=np.abs(res)/np.maximum(np.abs(init),1)
 ice=np.array(x['final_ice_mm']);w=np.array(x['final_surface_water_mm']);fi=np.array(x['gross_freeze_mm']);mi=np.array(x['gross_melt_mm'])
 tests=dict(final_closure=bool(np.all(rel<=[1e-10,1e-10,1e-9])),
            max_reported_closure=bool(x['max_dry_relative']<=1e-10 and x['max_water_relative']<=1e-10 and x['max_energy_relative']<=1e-9),
            mass_partition=bool(np.all(ice>=0) and np.all(ice<=w)),
            ice_event_telescoping=bool(np.max(np.abs(fi-mi-ice))<1e-6),
            annual_complete=bool(x['complete']),
            saturation=bool(x['max_saturation_excess_mm']<=.001))
 # W141 exact 56 regression all physical prognostic fields; radiation source exact too.
 if n.startswith('56d'):
  old=w141[n]
  fields=['initial_totals','final_totals','total_E_mm','total_P_mm','final_SST_C','final_land_T_C','final_surface_temperature_C','final_lower_T_C','final_upper_T_C','final_dry_mass_lower','final_water_vapor_lower','final_surface_water_mm']
  delta={k:float(np.max(np.abs(np.asarray(x[k])-np.asarray(old[k])))) for k in fields}
  tests['W141_56_regression']=bool(all(v<=1e-6 for v in delta.values()) and np.max(ice)==0)
 else:delta={}
 a=dict(name=n,variant=variant,tests=tests,final_residual=res.tolist(),final_relative=rel.tolist(),old56_absolute_delta=delta,days=x['steps']*x['dt_s']/86400,annual_E_mm=x['total_E_mm'],annual_P_mm=x['total_P_mm'],final_SST_C=x['final_SST_C'],final_land_T_C=x['final_land_T_C'],max_sea_ice_mm=max(x['max_ice_mm'][:12]),max_land_ice_mm=max(x['max_ice_mm'][12:]),year_end_mean_sea_ice_mm=float(np.mean(ice[:12])),year_end_mean_land_ice_mm=float(np.mean(ice[12:])),gross_sea_melt_mm_mean=float(np.mean(mi[:12])),gross_land_melt_mm_mean=float(np.mean(mi[12:])),ice_over_land_capacity_cells=int(np.sum(ice[12:]>100)),first_sea_ice_day=next((v['day'] for v in x['daily'] if v['iceSea']>0),None),first_land_ice_day=next((v['day'] for v in x['daily'] if v['iceLand']>0),None),R0_R1_full_dict_exact=(x==o if n in candidate else None))
 rows.append(a)
refinement={}
for mode in [56,365]:
 k1=f'{mode}d_MUSCL_3600';k2=f'{mode}d_MUSCL_1800'
 if k1 not in cases or k2 not in cases:continue
 a,b=cases[k1],cases[k2]
 relative={k:abs(a[k]-b[k])/max(abs(b[k]),1e-30) for k in ['total_E_mm','total_P_mm']}
 ts=np.hstack([np.array(a[k])-np.array(b[k]) for k in ['final_surface_temperature_C','final_lower_T_C','final_upper_T_C']])
 trms=float(np.sqrt(np.mean(ts**2)))
 refinement[mode]=dict(EP_relative=relative,T_rms_C=trms,passed=bool(a['complete'] and b['complete'] and max(relative.values())<.05 and trms<1))
j=dict(scope='Synthetic finite freshwater slab; never a world or 177-country climate validation.',freeze_sha256=hashlib.sha256((P/'design-freeze.json').read_bytes()).hexdigest(),R0_sha256=hashlib.sha256((P/'coupled-ice-r0.py').read_bytes()).hexdigest(),R1_sha256=hashlib.sha256((P/'coupled-ice.py').read_bytes()).hexdigest(),case_rows=rows,time_refinement=refinement,R1_complete_cases=list(candidate))
(P/'audit.json').write_text(json.dumps(j,indent=2,allow_nan=False))
# Draw annual actual data, same calendar x range and mark old stop. Do not graph guessed values.
fig,axes=plt.subplots(2,2,figsize=(12,8))
colors={'56d_no_horizontal':'#999999','56d_MUSCL_3600':'#35b8ab','56d_MUSCL_1800':'#147d85','365d_MUSCL_3600':'#466dbe','365d_MUSCL_1800':'#253e85','365d_holdout_reversed_6000':'#e18d2d','365d_holdout_cold_1000':'#a74b83'}
labels={'56d_no_horizontal':'56d no transport','56d_MUSCL_3600':'56d 3600s','56d_MUSCL_1800':'56d 1800s','365d_MUSCL_3600':'365d 3600s','365d_MUSCL_1800':'365d 1800s','365d_holdout_reversed_6000':'365d reversed, 6m','365d_holdout_cold_1000':'365d cold, 1m'}
for n,r in cases.items():
 d=r['daily'];x=[v['day']/r['physics_days']*56 for v in d]
 for ax,k,scale in zip(axes.flat,['SST','landT','iceSea','iceLand'],[1,1,1,1]):
  ax.plot(x,[v[k]*scale for v in d],color=colors[n],label=labels[n],linestyle='--' if '1800' in n else '-',linewidth=1.5)
for ax,ttl,unit in zip(axes.flat,['Mean ocean slab temperature','Mean land surface temperature','Mean ocean-cell ice','Mean land-cell ice'],['C','C','mm water-equivalent','mm water-equivalent']):
 ax.set_title(ttl,fontweight='bold');ax.set_ylabel(unit);ax.set_xlabel('LIVS calendar day (56 days/year)');ax.grid(True,alpha=.24);ax.set_xlim(0,56)
 for day in (14,28,42):ax.axvline(day,color='gray',alpha=.35,lw=.8)
 ax.axvline(243.08333/365*56,color='#d23d33',ls=':',lw=1.7)
axes[0,0].annotate('W141 liquid-only stop',xy=(37.3,0),xytext=(25,4),arrowprops={'arrowstyle':'->','color':'#d23d33'},color='#ad3829',fontsize=9)
h,l=axes[0,0].get_legend_handles_labels();fig.legend(h,l,loc='lower center',ncol=4,fontsize=9)
fig.suptitle('LIVS WORLD142 | latent heat prevents artificial phase stop',fontsize=16,fontweight='bold')
fig.text(.5,.923,'Actual synthetic finite-ring solver; freshwater phase only • not realistic climate / no adoption',ha='center',fontsize=10)
fig.tight_layout(rect=(0,.1,1,.91));fig.savefig(P/'LIVS-WORLD142-ice-comparison.png',dpi=150)
print(json.dumps({'rows':[{k:v for k,v in x.items() if k not in ('old56_absolute_delta','final_residual','final_relative')} for x in rows],'refinement':refinement},indent=2))
