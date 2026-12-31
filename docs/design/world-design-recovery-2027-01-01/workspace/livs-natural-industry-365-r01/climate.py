import importlib.util, pathlib, numpy as np, csv, json, sys
P=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('ice','w142-climate/coupled-ice.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
dt=int(sys.argv[1]);s=m.initialise();base=m.totals(s);maxres=np.zeros(3);rows=[];last=np.zeros(4);failure=None
for i in range(3*365*86400//dt):
 saved={k:v.copy() if isinstance(v,np.ndarray) else v for k,v in s.items()}
 try:q=m.step(s,dt,365*m.DAY,5,-3)
 except (RuntimeError,AssertionError) as e:s=saved;failure={'day':s['time']/m.DAY,'reason':str(e)};break
 z=m.totals(s);res=z-base-np.array([0.,0.,s['SW']-s['OLR']]);maxres=np.maximum(maxres,np.abs(res)/np.maximum(np.abs(base),1))
 if s['time']%(m.DAY*30)==0 or s['time']%(365*m.DAY)==0:
  ts,l,ice=m.phase(s['W'],s['HS'],m.CB); vals=np.array([s['ev'].mean(),s['rain'].mean(),s['melt'].mean(),(s['SW']-s['OLR'])/m.N]);d=s['time']/m.DAY
  row=dict(dt_s=dt,day=d,year_end=d%365==0,SST=float(ts[m.sea].mean()),land_T=float(ts[m.land].mean()),ice_sea_mm=float(ice[m.sea].mean()),ice_land_mm=float(ice[m.land].mean()),E_cumulative_mm=vals[0],P_cumulative_mm=vals[1],melt_cumulative_mm=vals[2],net_radiation_cumulative_Jm2=vals[3],max_water_residual=maxres[1],max_energy_residual=maxres[2]);rows.append(row)
  if row['year_end']:print(row,flush=True)
  with (P/f'climate-{dt}.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(P/f'climate-{dt}.json').write_text(json.dumps({'dt_s':dt,'completed_days':s['time']/m.DAY,'failure':failure,'max_relative_residual':maxres.tolist(),'year_ends':sum(r['year_end'] for r in rows),'status':'diagnostic_not_climate_approval'},indent=2))
