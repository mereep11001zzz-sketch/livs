"""Join observed IGRA profiles to NASA station-location ground references and existing model layers.
Pressure-level observations are not directly equivalent to the model upper proxy."""
import csv,json,pathlib,sys,numpy as np,hashlib,math
stations=pathlib.Path(sys.argv[1]);upper=pathlib.Path(sys.argv[2]);mapping=pathlib.Path(sys.argv[3]);out=pathlib.Path(sys.argv[4]);cases={x.split(':',1)[0]:pathlib.Path(x.split(':',1)[1]) for x in sys.argv[5:]}
S={r['station_id']:r for r in json.load(open(stations))};Q={r['id'].removeprefix('IGRA-'):r for r in json.load(open(mapping))['sites'] if r['source_set']=='station'};L=list(csv.DictReader(open(upper)));idx={(r['station_id'],r['season'],int(r['utc_hour']),int(r['pressure_hPa']),r['variable']):r for r in L};seasons=['MAM','JJA','SON','DJF'];variables=['U_ms','V_ms','T_C','RH_pct','q_gkg','vapour_Pa'];defobs=lambda r:bool(r and r['coverage_15_of_20_all_3_months']=='True' and r['mean'] not in ('','None','nan'))
def angle(a,b):
 if a is None or b is None or np.linalg.norm(a)<=.1 or np.linalg.norm(b)<=.1:return None
 return float(np.degrees(np.arccos(np.clip(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)),-1,1))))
data=[]
for station,s in S.items():
 for season in seasons:
  for hour in (0,12):
   rec={'station_id':station,'label':s['label'],'season':season,'utc_hour':hour,'earth_lon_lat':s['earth_lon_lat'],'NASA_surface':s.get('seasonal',{}).get(season) if s.get('seasonal') else None,'levels':{},'observed_shear_850_500':None,'livs_point_usable':Q[station]['point_usable'],'livs_coarse_cell_id':Q[station]['coarse_cell_id'],'model_diagnostic':[]}
   for pressure in (925,850,700,500):
    row={}
    for v in variables:
     r=idx.get((station,season,hour,pressure,v))
     row[v]={'value':float(r['mean']) if defobs(r) else None,'mean_if_incomplete':float(r['mean']) if r and r['mean'] not in ('','None','nan') else None,'valid_year_min':int(r['min_valid_year_count']) if r else 0,'samples':int(r['sample_count']) if r else 0,'coverage_pass':defobs(r),'unit':r['unit'] if r else None}
    rec['levels'][str(pressure)]=row
   a=rec['levels']['850'];b=rec['levels']['500']
   if all(q['value'] is not None for q in (a['U_ms'],a['V_ms'],b['U_ms'],b['V_ms'])):
    lo=np.array([a['U_ms']['value'],a['V_ms']['value']]);hi=np.array([b['U_ms']['value'],b['V_ms']['value']]);rec['observed_shear_850_500']={'lower_vector_ms':lo.tolist(),'upper_vector_ms':hi.tolist(),'delta_ms':(hi-lo).tolist(),'direction_difference_deg':angle(lo,hi),'zonal_reversal':bool(lo[0]*hi[0]<0)}
   data.append(rec)
# Model fixed candidates: G upper distinct, U upper same, X and C same upper as G.
for name,base in cases.items():
 z=np.load(base/'climate-candidate.npz');u=z['wind_e'];v=z['wind_n'];f=base/'layer-diagnostics.npz';a=np.load(f) if f.exists() else None;ue=a['u_upper'] if a is not None else None;vn=a['v_upper'] if a is not None else None
 for r in data:
  if not r['livs_point_usable']:continue
  y,x=divmod(r['livs_coarse_cell_id'],600);j=seasons.index(r['season']);lo=np.array([u[j,y,x],v[j,y,x]]);hi=np.array([ue[j,y,x],vn[j,y,x]]) if ue is not None else None
  r['model_diagnostic'].append({'case':name,'lower_vector_model_ms':lo.tolist(),'upper_proxy_vector_model_ms':hi.tolist() if hi is not None else None,'direction_difference_deg':angle(lo,hi),'zonal_reversal':bool(lo[0]*hi[0]<0) if hi is not None else None,'scope':'model proxy +1km is not observed 500hPa; qualitative comparison only'})
n=sum(r['observed_shear_850_500'] is not None for r in data);ns=len({r['station_id'] for r in data if r['observed_shear_850_500'] is not None})
report={'scope':'NASA POWER surface 2001–2020 all times gridded vs IGRA 2001–2020 fixed 00Z/12Z station pressures, coverage >=15 years in each month. Do not merge numeric values across source or assume coincident times. G upper proxy not 500 hPa; use relative sign/shear diagnostic only.','station_surface_SHA256':hashlib.sha256(stations.read_bytes()).hexdigest(),'IGRA_seasonal_SHA256':hashlib.sha256(upper.read_bytes()).hexdigest(),'station_count':len(S),'season_hour_rows':len(data),'observed_shear_valid_rows':n,'observed_shear_stations':ns,'data':data};out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in report.items() if k!='data'})
