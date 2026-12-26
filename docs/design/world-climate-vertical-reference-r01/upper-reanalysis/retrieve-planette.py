import icechunk as ic,zarr,numpy as np,json,csv,datetime as dt,sys,os,hashlib,time
from pathlib import Path
p=Path(__file__).parent
snapshot='6YE1Z5DKSY64170PDQ6G'
storage=ic.s3_storage(bucket='planette-era5',prefix='ERA5_ic/month',region='us-east-2',anonymous=True)
repo=ic.Repository.open(storage=storage)
session=repo.readonly_session(snapshot_id=snapshot)
g=zarr.open_group(store=session.store,mode='r')['pressure/0p25latx0p25lon']
sites=json.loads((p/'sites.json').read_text())
lat,lon,lev,t=[g[k][:] for k in ('lat','lon','pressure_level','time')]
dates=np.array([dt.date(1940,1,1)+dt.timedelta(days=int(i)) for i in t])
year=int(sys.argv[1]) if len(sys.argv)>1 else 2001
idx=np.array([i for i,d in enumerate(dates) if d.year==year])
assert len(idx)==12 and len(set(i//30 for i in idx))==1,(year,idx)
rows=np.array([np.argmin(abs(lat-s['earth_lon_lat'][1])) for s in sites])
cols=np.array([np.argmin(abs((lon-s['earth_lon_lat'][0]+180)%360-180)) for s in sites])
meta={'snapshot':snapshot,'group':'pressure/0p25latx0p25lon','source':'https://github.com/PlanetteAI/planette_era5_archive','dates':[str(dates[i]) for i in idx],'time_indices':idx.tolist(),'time_chunk':int(idx[0])//30,'grid':[{'id':s['id'],'earth_lon_lat':s['earth_lon_lat'],'source_lon_lat':[float(lon[c]),float(lat[r])],'indices':[int(r),int(c)]} for s,r,c in zip(sites,rows,cols)]}
(p/f'metadata-{year}.json').write_text(json.dumps(meta,indent=2))
for k,level in [('u',850),('v',850),('u',500),('v',500),('t',850),('q',850),('t',500),('q',500),('u',700),('v',700),('t',700)]:
 out=p/f'{year}-{k}{level}.npy'
 if out.exists(): continue
 j=np.flatnonzero(lev==level).item(); print('start',k,level,idx[0],idx[-1],flush=True)
 # select all site points from one chunk: only necessary 12-month data returned,
 # preserving exact decoded float32 values from source.
 a=g[k][int(idx[0]):int(idx[-1])+1,j,:,:]
 z=a[:,rows,cols]; assert z.shape==(12,len(sites)) and np.isfinite(z).all(),(k,level,z.shape)
 np.save(out,z); print('ok',k,level,z.shape,hashlib.sha256(z.tobytes()).hexdigest(),flush=True)
