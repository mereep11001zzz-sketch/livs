from pathlib import Path
import csv,json,hashlib,math
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r07/supply'
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
m=T(D/'monthly.tsv');a=T(D/'annual.tsv');prior=T(P/'monthly.tsv');route=json.loads((D/'ROUTING-CHECKS.json').read_text())
groups=list(dict.fromkeys(r['group'] for r in m))
def ar(g,case,y,k,old=False):
 data=prior if old else m; key='case';rr=sorted([x for x in data if x['group']==g and x[key]==case and int(x['year'])==y],key=lambda x:int(x['month']));return np.array([float(x[k]) for x in rr])
def annual(g,c,y):
 return next(x for x in a if x['group']==g and x['case']==c and int(x['year'])==y)
diag=[]
for g in groups:
 x=ar(g,'R07-exact-3h',2,'runoff_mm');old=ar(g,'cell-3h',2,'runoff_mm',True); xx=ar(g,'R07-exact-3h',1,'runoff_mm');oo=ar(g,'cell-3h',1,'runoff_mm',True)
 c=ar(g,'coupled-3h',2,'runoff_mm');h=ar(g,'coupled-1.5h',2,'runoff_mm');oldh=ar(g,'cell-1.5h',2,'runoff_mm',True)
 last=annual(g,'coupled-3h',10);five=annual(g,'coupled-3h',5);syn=annual(g,'synthetic-3h',4)
 d=abs(c-h).sum();old_d=abs(old-oldh).sum()
 diag.append(dict(group=g,matched_R07_monthly_max_abs=max(float(abs(x-old).max()),float(abs(xx-oo).max())),coupled_vs_original_month_L1_mm=float(abs(c-old).sum()),R07_timestep_L1_mm=float(old_d),coupled_timestep_L1_mm=float(d),coupled_timestep_improved=bool(old_d>1e-8 and d<old_d),coupled_5year_runoff_m3=float(five['annual_runoff_m3']),coupled_10year_runoff_m3=float(last['annual_runoff_m3']),coupled_5year_max_cell_drift_mm=float(five['max_cell_storage_drift_mm']),coupled_10year_max_cell_drift_mm=float(last['max_cell_storage_drift_mm']),coupled_10year_periodic=last['periodic']=='True',synthetic_4year_periodic=syn['periodic']=='True',synthetic_4year_runoff_m3=float(syn['annual_runoff_m3']),actual_eligible_m3=0))
dump('DIAGNOSTIC-COMPARISON.json',diag)
# Controls on original and revised phase model; exact runoff re-evaluation is separate.
src=(D/'run.py').read_text()
old=(P/'run.py').read_text()
exec(old[old.index('LF='):old.index('# Independent published numerical example')])
oldstep=step
exec(src[src.index('def sat_water'):src.index('# Source values')])
ctrl=[]
for air in [-40.,-10.,0.,10.,30.]:
 for amount in [0.,10.]:
  st=(np.array([amount]),np.array([-CI*amount]),np.array([120.]),ent(np.array([-4.]),np.array([120.]),CS))
  result,o=coupled(st,np.array([air]),np.array([1.]),np.array([.1]),np.array([100.]),np.array([230.]),10800,.65)
  mr=float(abs(o['water_res'][0]));er=float(abs(o['energy_res'][0]));cold=float(o['cold_res'][0]);nonnegative=bool(result[0][0]>=0 and result[2][0]>=0)
  ctrl.append(dict(air_C=air,snow_mm=amount,mass_res_mm=mr,heat_res_Jm2=er,cold_res_Jm2=cold,nonnegative=nonnegative,pass_=bool(mr<1e-9 and er<1e-5 and cold<1e-4 and nonnegative)))
dump('PHASE-CONTROLS.json',ctrl)
packets=[]
for r in m:
 if r['case']=='coupled-3h' and int(r['year'])==10:packets.append(dict(source_id='R08-B:'+r['group'],month=int(r['month']),candidate_m3=float(r['runoff_m3']),actual_eligible_m3=0,qualified_source=False,actual_supply=False,missing_evidence=['qualified atmosphere','validated energy/mass process','periodicity where required','hydrologic route travel/storage/capacity','rights','environmental flows','treatment','delivery']))
dump('SOURCE-TO-SUPPLY.json',packets)
mv=lambda key:max(abs(float(r[key])) for r in m)
summary=dict(track='B',status='diagnostic only; no qualified climate or supply',prior='7debb74d845655526dad1217186092802f7f00af',months=len(m),annual_rows=len(a),matched_R07_groups=sum(d['matched_R07_monthly_max_abs']<1e-9 for d in diag),matched_R07_total=len(diag),phase_controls_passed=sum(x['pass_'] for x in ctrl),phase_controls=len(ctrl),coupled_timestep_improved=sum(x['coupled_timestep_improved'] for x in diag),coupled_timestep_total=len(diag),tenyear_periodic=sum(d['coupled_10year_periodic'] for d in diag),synthetic_periodic=sum(d['synthetic_4year_periodic'] for d in diag),max_water_balance_mm=mv('monthly_water_mm'),max_energy_balance_Jm2=mv('monthly_energy_Jm2'),max_cold_nonlinear_res_Jm2=mv('max_cold_nonlinear_res_Jm2'),route_rows=route['rows'],route_max_mass_rel=route['maximum_mass_rel'],route_max_solver_rel=route['maximum_solver_rel'],route_negative_controls=route['missing_discharge_negative_rows'],route_max_monthly_bridge_rel=route['maximum_monthly_bridge_rel'],source_packets=len(packets),qualified_sources=0,actual_eligible_m3=0,production_authorization=False,F06_qualified=False)
dump('TRACK-SUMMARY.json',summary)
fig,axs=plt.subplots(2,3,figsize=(13,7),layout='constrained')
for g,ax in zip(groups,axs.flat):
 for case,y,style in [('R07-exact-3h',2,'--'),('coupled-3h',10,'-'),('synthetic-3h',4,':')]:
  ax.plot(range(1,13),ar(g,case,y,'runoff_mm'),style,label=case)
 ax.set(title=g,ylabel='Candidate runoff (mm)',xlabel='Month');ax.grid(alpha=.2)
axs.flat[-1].axis('off');axs.flat[-1].legend(*axs.flat[0].get_legend_handles_labels(),loc='center')
fig.suptitle('R08-B — matched forcing vs manufactured contrast; no supply qualification')
fig.savefig(D/'r08-water.png',dpi=140)
need=sorted([x for x in T(R/'parallel-r04/supply/periodic-country-monthly.tsv') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);assert len(dem)==12
cap=[]
for case,year in [('R07-exact-3h',2),('coupled-3h',10),('synthetic-3h',4)]:
 q=ar('N03-LOCAL-UNION',case,year,'runoff_m3')
 for f in (.30,.75,1.):
  net=dem-f*q;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
  cap.append(dict(case=case,year=year,capture_fraction=f,demand_m3=float(dem.sum()),candidate_inflow_m3=float(f*q.sum()),annual_gap_lower_m3=gap,cyclic_capacity_m3=cyc,actual_eligible_m3=0))
dump('N03-CAPACITY-SENSITIVITY.json',cap)
