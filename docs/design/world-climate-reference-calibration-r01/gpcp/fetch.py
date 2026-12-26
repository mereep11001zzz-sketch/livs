import urllib.request,urllib.error,pathlib,json,hashlib
urls=['https://psl.noaa.gov/thredds/fileServer/Datasets/gpcp/precip.mon.ltm.1991-2020.nc','https://downloads.psl.noaa.gov/Datasets/gpcp/precip.mon.ltm.1991-2020.nc','https://www.psl.noaa.gov/thredds/fileServer/Datasets/gpcp/precip.mon.ltm.1991-2020.nc']
res=[]
for u in urls:
 try:
  with urllib.request.urlopen(u,timeout=22) as r:b=r.read(3_000_000);d={'url':u,'status':r.status,'bytes':len(b),'content_type':r.headers.get('content-type'),'head_hex':b[:8].hex()}
  if b.startswith(b'CDF') or b.startswith(b'\x89HDF'):
   pathlib.Path('precip.mon.ltm.1991-2020.nc').write_bytes(b);d['sha256']=hashlib.sha256(b).hexdigest();res.append(d);print(d,flush=True);break
  d['response_preview']=b[:300].decode('utf8','replace');res.append(d);print(d,flush=True)
 except Exception as e:res.append({'url':u,'error':str(e)});print(res[-1],flush=True)
pathlib.Path('retrieval.json').write_text(json.dumps(res,indent=2))
