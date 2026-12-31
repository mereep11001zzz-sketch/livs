"""Compare same-duration cases. Never infer regional qualification from low-resolution data."""
from pathlib import Path
import json,csv,numpy as np
P=Path(__file__).resolve().parent;B=P.parent
cases=['TEST15','WARM15','HALF15','COLD15','FINE30','ANNUAL10','ANNUAL_GREY10','ANNUAL_SMALLK10']
rec={}; fields={}
for label in cases:
    f=P/f'{label}-audit.json'
    if not f.exists():
        rec[label]={'status':'not_completed','log':(P/f'{label}.log').read_text()[-4000:] if (P/f'{label}.log').exists() else None}
        continue
    a=json.loads(f.read_text());t=a['transport_metrics'];p=a['periods'][-1]
    rec[label]={'status':'completed','days':a['days_per_run_year'],'H':a['H'],'W':a['W'],'dt_rad':a['physical_dt_seconds'],'dt_transport':a['transport_dtmax'],'init':a['init'],'transport':a['transport_enabled'],'reduced_total_energy_ledger_pass':a['max_step_heat_residual_Jm2']<.01,'water_ledger_pass':a['max_step_water_residual_mm']<1e-7,'salt_ledger_pass':a['max_salt_residual_kg_m2']<1e-8,'dry_mass_ledger_pass':t['max_dry_error']<1e-7,'brine_domain_pass':a['max_salinity_psu']<=80.001,'annual_TOA_pass':abs(p['net_TOA_Wm2'])<=1 if a['days_per_run_year']==365 else None,'global_climate_qualified':False,'period':p,'transport_metrics':t,'dissipation_J_m2':a['dissipation_J_m2'],'mixing_enabled':a['mixing_enabled'],'radiation_mode':a['radiation_mode'],'air_diffusivity_m2s':a['air_diffusivity_m2s']}
    fields[label]=np.load(P/f'{label}-year1.npz')
comp={}
for name,a,b in [('transport_effect','OFF15','WARM15'),('half_time','WARM15','HALF15'),('warm_cold','WARM15','COLD15'),('resolution','WARM15','FINE30'),('radiation_effect','ANNUAL_GREY10','ANNUAL10'),('diffusivity_effect','ANNUAL10','ANNUAL_SMALLK10')]:
    if a not in fields or b not in fields:continue
    q={}
    for key in fields[a].files:
        x=fields[a][key].astype(float);y=fields[b][key].astype(float)
        if y.shape[0]==2*x.shape[0]:y=y.reshape(x.shape[0],2,x.shape[1],2).mean((1,3))
        q[key]={'rms':float(np.sqrt(np.mean((x-y)**2))),'mean_delta':float((y-x).mean())}
    # Retain unweighted masked comparison above; a physical wet-area comparison separately
    # aggregates the finer grid with its actual fractional surface area.
    wa=np.load(P/f'{a}-monthly.npz')['sea'];wb=np.load(P/f'{b}-monthly.npz')['sea']
    xa=fields[a]['sea_C'].astype(float);yb=fields[b]['sea_C'].astype(float)
    if wb.shape[0]==2*wa.shape[0]:
        weights=wb.reshape(wa.shape[0],2,wa.shape[1],2).sum((1,3))
        weighted=(yb*wb).reshape(wa.shape[0],2,wa.shape[1],2).sum((1,3))
        yb=np.divide(weighted,weights,out=np.zeros_like(weighted),where=weights>0);wb=weights/4
    common=np.minimum(wa,wb)
    q['sea_wet_area_weighted_RMS_C']=float(np.sqrt(np.sum((xa-yb)**2*common)/common.sum()))
    for key in ['land_rain_mm','land_runoff_mm']:
        x=rec[a]['period'][key];y=rec[b]['period'][key]
        q[key+'_relative_percent']=100*(y-x)/max(abs(x),1e-12)
    comp[name]=q
# Exact island ground cell source, diagnostic temperature lapse correction inherited from R02.
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
geo=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz')
isles={}
for row in read(B/'livs-minashiro-south-r02/island-drainage-design.tsv'):isles.setdefault(row['island'],[]).append(int(row['cell']))
target={(r['island'],int(r['month'])):r for r in read(B/'livs-minashiro-south-r02/monthly-climate-design.tsv')}
months=[31,28,31,30,31,30,31,31,30,31,30,31]
rows=[]
for label in fields:
    f=np.load(P/f'{label}-monthly.npz');ds=rec[label]['days'];H,W=rec[label]['H'],rec[label]['W'];n=1500//H
    for name,cells in isles.items():
        ix=np.asarray(cells);co=(ix//3000//n)*W+(ix%3000//n);l=f['land'].ravel()[co];z=f['height'].ravel()[co]
        assert np.all(geo['land'].ravel()[ix])
        for i,N in enumerate(months):
            D=min(N,ds-sum(months[:i]))
            if D<=0:break
            T=f['fields'][i,0].ravel()[co]+.006*(l*z-geo['z'].ravel()[ix])
            rain=f['fields'][i,7].ravel()[co]/l
            trg=target[name,i+1]
            rows.append({'case':label,'island':name,'month':i+1,'days_sampled':D,'air_C':float(T.mean()),'rain_mm':float(rain.mean()),'target_month_air_C':float(trg['air_C']),'target_month_rain_mm':float(trg['rain_mm']),'qualified':False})
if rows:
    with (P/'island-screening.tsv').open('w',encoding='utf8',newline='') as file:
        w=csv.DictWriter(file,list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
result={'criteria':'R02/R05 unchanged; 30-day comparisons are not two-year or six-year tests','cases':rec,'matched_comparisons':comp,'global_climate_qualified':False,'annual_5_to_6_RMS':'not_verified','monthly_island_qualified':False,'reduced_ledger_includes_pressure_work_and_resolved_KE_PE':True,'full_physical_energy_qualified':False,'unmeasured_inherited_metrics':['max_heat_error','max_air_mass_flux','max_ice_drift']}
matched_r05={}
for label,v in rec.items():
    if v['status']!='completed' or label in ['TEST15','ANNUAL_GREY10','ANNUAL_SMALLK10']:continue
    oldp=B/'livs-physical-climate-r05'
    old=json.loads((oldp/f'{label}-audit.json').read_text());new=v['period'];prev=old['periods'][-1]
    assert old['days_per_run_year']==v['days'] and old['H']==v['H'] and old['transport_dtmax']==v['dt_transport']
    oldf=np.load(oldp/f'{label}-year1.npz');newf=fields[label]
    differences={k:{'old':prev[k],'new':new[k],'delta':new[k]-prev[k]} for k in ['air_C','sea_C','land_rain_mm','land_runoff_mm','net_TOA_Wm2','sea_ice_m']}
    for k in ['max_air_speed','max_current','max_height']:
        x=old['transport_metrics'][k];y=v['transport_metrics'][k];differences[k]={'old':x,'new':y,'delta':y-x}
    differences['air_map_RMS_C']=float(np.sqrt(np.mean((oldf['air_C'].astype(float)-newf['air_C'])**2)))
    matched_r05[label]=differences
result['R05_to_R06']=matched_r05
(P/'comparison.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'cases':{k:{'status':v['status'],'days':v.get('days'),'air_C':v.get('period',{}).get('air_C'),'toa':v.get('period',{}).get('net_TOA_Wm2')} for k,v in rec.items()},'matched':comp},indent=2))
