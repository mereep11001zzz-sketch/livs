#!/usr/bin/env python3
"""NASA POWER 2001–2020 custom climatology raw response retrieval; no simulated replacements."""
import json,hashlib,datetime,urllib.request,urllib.parse,time,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).parent;raw=D/'raw';raw.mkdir(exist_ok=True)
sites=json.loads((D/'sites.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def fetch(s):
 lo,la=s['earth_lon_lat'];params=dict(parameters='T2M,RH2M,PRECTOTCORR,WS10M,WD10M',community='AG',longitude=f'{lo:.6f}',latitude=f'{la:.6f}',format='JSON',start='2001',end='2020')
 url='https://power.larc.nasa.gov/api/temporal/climatology/point?'+urllib.parse.urlencode(params)
 r=dict(id=s['id'],request_url=url,requested_lon_lat=[float(params['longitude']),float(params['latitude'])],retrieved_utc=None,attempts=[])
 for k in range(2):
  t=datetime.datetime.now(datetime.timezone.utc).isoformat()
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'LIVS-climate-reference-research/1.0'})
   with urllib.request.urlopen(req,timeout=30) as f:b=f.read();status=f.status;headers=dict(f.headers)
   x=json.loads(b);assert 'properties' in x and 'parameter' in x['properties'] and 'parameters' in x and 'header' in x
   r.update(status='received',http_status=status,retrieved_utc=t,response_sha256=sha(b),response_bytes=len(b),geometry=x['geometry'],metadata=x['header'],parameter_metadata=x['parameters'],http_content_type=headers.get('Content-Type'),http_date=headers.get('Date'),messages=x.get('messages'),raw_path='raw/'+s['id']+'.json')
   r['attempts'].append({'time_utc':t,'http_status':status})
   (raw/(s['id']+'.json')).write_bytes(b);print(s['id'],'OK',len(b),flush=True);return r
  except Exception as e:
   r['attempts'].append({'time_utc':t,'error':type(e).__name__+': '+str(e)})
   time.sleep(1.5)
 r.update(status='unavailable');print(s['id'],'FAILED',r['attempts'][-1],flush=True);return r
with ThreadPoolExecutor(max_workers=2) as ex:r=list(ex.map(fetch,sites))
(D/'retrieval-manifest.json').write_text(json.dumps(r,indent=2)+'\n')
print('success',sum(v['status']=='received' for v in r),'/',len(r),flush=True)
