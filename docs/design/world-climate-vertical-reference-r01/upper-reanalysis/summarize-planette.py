import json,csv,datetime,calendar,hashlib
from pathlib import Path
import numpy as np
p=Path(__file__).parent; year=2001
meta=json.loads((p/f'metadata-{year}.json').read_text())
files=sorted(p.glob('2001-*.npy'))
fields={f.stem.split('-')[1]:np.load(f) for f in files}
must=[v+str(l) for v in 'uvtq' for l in [850,500]]
assert set(must)<=set(fields),set(must)-set(fields)
for k,a in fields.items():
 assert a.shape==(12,23) and a.dtype==np.float32 and np.isfinite(a).all()
 if k.startswith('q'):assert a.min()>=0 and a.max()<0.05
 if k.startswith('t'):assert 150<a.min()<a.max()<350
 if k[0] in 'uv':assert abs(a).max()<150
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
meta['raw_files']={f.name:{'sha256':sha(f),'array_sha256':hashlib.sha256(fields[f.stem.split('-')[1]].tobytes()).hexdigest(),'size':f.stat().st_size} for f in files}
meta['season_method']='Calendar-year samples; within-year DJF uses Jan,Feb,Dec 2001, not a contiguous season. Day-weighted means. Only one year; no climatological normals or model acceptance.'
meta['units']={'u':'m/s positive east','v':'m/s positive north','t':'K','q':'kg/kg'}
meta['missing_level']='q700 not provided by source; not interpolated'
meta['source_limit']='Nearest single 0.25° ERA5 cell to fixed W113 sites, not country average; pressure layers may cross terrain. Monthly decoded float32 samples exactly as source; no anomaly correction or tuning. No surface-pressure screening, so low levels over high terrain are context only.'
meta['sources']=['https://github.com/PlanetteAI/planette_era5_archive','https://registry.opendata.aws/planette_era5_reanalysis/','https://doi.org/10.1002/qj.3803','https://rda.ucar.edu/datasets/d633000/']
meta['versions']={'icechunk':'2.6.0','zarr':'3.5.0','numpy':np.__version__}
(p/'sample-manifest.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
seasons={'MAM':[3,4,5],'JJA':[6,7,8],'SON':[9,10,11],'DJF-calendar-year':[12,1,2]}
rows=[]
for j,s in enumerate(meta['grid']):
 for season,months in seasons.items():
  ind=np.array(months)-1; weights=[calendar.monthrange(year,m)[1] for m in months]
  d={'site':s['id'],'source_lon':s['source_lon_lat'][0],'source_lat':s['source_lon_lat'][1],'season':season}
  d.update({k:float(np.average(a[ind,j].astype('f8'),weights=weights)) for k,a in fields.items()})
  d.update({'du500_850':d['u500']-d['u850'],'dv500_850':d['v500']-d['v850'],'deltaT500_850':d['t500']-d['t850'],'q500_q850_ratio':d['q500']/d['q850'] if d['q850']>0 else None})
  rows.append(d)
with (p/'seasonal-sample.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(p/'seasonal-sample.json').write_text(json.dumps(rows,indent=2))
print('verified',len(fields),'fields',len(rows),'season-site samples')
for d in rows:
 if d['site'] in ('C1-S','ARE','QAT','KWT','OMN','OMN-DHOFAR','PSX') and d['season'] in ('JJA','DJF-calendar-year'):
  print(d['site'],d['season'],*[round(d[k],3) for k in ['u850','v850','u500','v500','t850','t500','q500_q850_ratio']])
