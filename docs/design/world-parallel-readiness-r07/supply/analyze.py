"""Post-process actual candidate outputs without supplying any real world water."""
from pathlib import Path
import csv, json, hashlib, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
def T(n):return list(csv.DictReader((D/n).open(),delimiter="\t"))
def dump(n,x):(D/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
r=T("monthly.tsv");a=T("annual.tsv");f=T("cell-forcing.tsv")
groups=sorted({x["group"] for x in r}); cases=sorted({x["case"] for x in r})
def get(g,c,y):return sorted((x for x in r if x["group"]==g and x["case"]==c and int(x["year"])==y),key=lambda x:int(x["month"]))
def ar(g,c,y,k):return np.array([float(x[k]) for x in get(g,c,y)])
def row(g,c,y):return next(x for x in a if x["group"]==g and x["case"]==c and int(x["year"])==y)
def L(x,y):return float(np.abs(x-y).sum())
diags=[];packets=[]
for g in groups:
    curves={c:ar(g,c,2,'runoff_mm') for c in cases}
    u,v,w=[curves[c] for c in ('cell-6h','cell-3h','cell-1.5h')]
    a5=row(g,'cell-3h',5)
    denom=max(float(np.abs(w).sum()),1e-12)
    d0,d1=L(u,v),L(v,w)
    mb=lambda c,y,k:float(row(g,c,y)[k])
    diags.append(dict(group=g,coarse_cells=int(get(g,'cell-3h',2)[0]['cell_count']),annual_runoff_m3_y2=mb('cell-3h',2,'annual_runoff_m3'),annual_runoff_m3_y5=mb('cell-3h',5,'annual_runoff_m3'),storage_drift_mm_y5=mb('cell-3h',5,'storage_drift_mm'),max_cell_storage_drift_mm_y5=mb('cell-3h',5,'max_cell_storage_drift_mm'),max_snow_mm_y5=float(ar(g,'cell-3h',5,'snow_max_mm').max()),periodic_y5=a5['periodic']=='True',difference_6h_3h_mm=d0,difference_3h_1p5h_mm=d1,relative_3h_1p5h=d1/denom,nontrivial_convergence=bool(d0>1e-8 and d1<d0),same_timestep_spatial_delta_mm=L(v,curves['mean-3h']),humidity_sensitivity_mm=L(v,curves['humid-3h']),sublimation_sensitivity_mm=L(v,curves['no-sub-3h']),sublimation_mm_y5=mb('cell-3h',5,'sublimation_mm'),minimum_surface_temperature_C_y5=float(ar(g,'cell-3h',5,'surface_T_mean_C').min()),actual_eligible_m3=0))
    for x in get(g,'cell-3h',5):
        packets.append(dict(source_id='R07-B:'+g,month=int(x['month']),candidate_m3=float(x['runoff_m3']),actual_eligible_m3=0,qualified_source=False,actual_supply=False,missing_evidence=['qualified actual atmospheric forcing','snow/soil validation','groundwater/subsurface','river routing','environmental flow','rights','treatment','delivery']))
dump('seasonal-diagnostics.json',diags);dump('SOURCE-TO-SUPPLY.json',packets)
# Exercise exact original formulas independently, without re-running data preparation.
src=(D/'run.py').read_text();exec(src[src.index('LF='):src.index('# Independent published numerical example')])
tests=[]
def check(name,value,ref,tol):
    err=abs(float(value)-float(ref));tests.append(dict(name=name,value=float(value),reference=float(ref),error=err,tolerance=tol,passed=err<=tol))
m=np.array([10.]);check('latent plateau temperature',state(np.array([LF*5]),m)[0][0],0,1e-12)
check('latent plateau liquid mass',state(np.array([LF*5]),m)[1][0],5,1e-12)
for temp in (-20.,8.):
    check('enthalpy state roundtrip '+str(temp),state(ent(np.array([temp]),m),m)[0][0],temp,1e-10)
for k,air in enumerate((-20.,0.,20.)):
    st=(np.array([10.]),np.array([-CI*10]),np.array([120.]),ent(np.array([-4.]),np.array([120.]),CS))
    result,o=step(st,np.array([air]),np.array([1.]),np.array([.1]),np.array([100.]),np.array([230.]),10800,.65)
    check('step water balance '+str(air),o['water_res'][0],0,1e-9)
    check('step energy balance '+str(air),o['energy_res'][0],0,1e-5)
dump('phase-controls.json',tests)
assert len(packets)==60 and all(x['actual_eligible_m3']==0 for x in packets)
maxval=lambda k:max(abs(float(x[k])) for x in r)
summary=dict(track='B',status='diagnostic only; no source qualification',prior='ba583ae8c607a09d6a3080865109488a8b67265d',months=len(r),annual_rows=len(a),cell_forcing_rows=len(f),groups=len(groups),cases=len(cases),phase_controls_passed=sum(x['passed'] for x in tests),phase_controls=len(tests),reference_checks_passed=sum(x['passed'] for x in json.loads((D/'REFERENCE-CHECKS.json').read_text())),reference_checks=2,periodic_y5=sum(x['periodic_y5'] for x in diags),nontrivial_timestep_convergence=sum(x['nontrivial_convergence'] for x in diags),max_water_balance_mm=maxval('monthly_water_res_mm'),max_energy_balance_Jm2=maxval('monthly_energy_res_Jm2'),max_step_water_balance_mm=maxval('max_step_water_res_mm'),max_step_energy_balance_Jm2=maxval('max_step_energy_res_Jm2'),source_packets=len(packets),qualified_sources=0,actual_eligible_m3=0,production_authorization=False,F06_qualified=False)
dump('TRACK-SUMMARY.json',summary)
fig,axes=plt.subplots(2,3,figsize=(13,7),layout='constrained')
for g,ax in zip(groups,axes.flat):
    for c,style in [('cell-3h','-'),('mean-3h','--'),('humid-3h',':')]:
        ax.plot(range(1,13),ar(g,c,5,'runoff_mm'),style,label=c)
    ax2=ax.twinx();ax2.plot(range(1,13),ar(g,'cell-3h',5,'snow_mm'),color='gray',alpha=.45,label='snow');ax2.set_ylabel('Snow (mm)')
    ax.set(title=g,xlabel='Month (365-day calendar)',ylabel='Runoff (mm)');ax.grid(alpha=.2)
axes.flat[-1].axis('off');axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(),loc='center');fig.suptitle('R07 B: fifth-year candidate runoff and snow; no source qualification')
fig.savefig(D/'r07-water.png',dpi=140)
with (D.parents[1]/'parallel-r04/supply/periodic-country-monthly.tsv').open() as fh:
    need=sorted([x for x in csv.DictReader(fh,delimiter='\t') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);assert len(dem)==12
cap=[]
for c in ('cell-3h','mean-3h','humid-3h'):
    qs=ar('N03-LOCAL-UNION',c,5,'runoff_m3')
    for frac in (.3,.75,1.):
        net=dem-qs*frac;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
        cap.append(dict(case=c,year=5,capture_fraction=frac,annual_inflow_m3=float((qs*frac).sum()),annual_demand_m3=float(dem.sum()),annual_shortage_lower_m3=gap,min_cyclic_capacity_m3=cyc,actual_eligible_m3=0,actual_supply=False))
with (D/'N03-capacity-sensitivity.tsv').open('w') as fh:
    w=csv.DictWriter(fh,fieldnames=cap[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(cap)
