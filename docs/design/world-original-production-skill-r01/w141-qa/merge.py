from pathlib import Path
import hashlib,json,gzip,collections
P=Path(__file__).resolve().parent;W=P.parent;R=[]
for n in ['baseline','zip','asset','strict-asset','ledger','visual','adapter','body','hydro']:
 f=P/f'lane-{n}.json'
 if not f.exists():R.append({'test':n+' final independent evidence absent','result':'NOT_VERIFIED','detail':'producer/replay ongoing'});continue
 R.extend(json.loads(f.read_text())['results'])
# Retain actual rejected original R0 clock failures as historical, with corrected rerun separate.
for x in json.loads((P/'clock-r0-rejected.json').read_text()):R.append({**x,'test':'REJECTED HISTORICAL R0 '+x['test'],'detail':{'original':x['detail'],'scope':'corrected actual rerun separately recorded'}})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n in ['asset','asset-aligned','asset-r3-strict','ledger','visual','visual/body','visual-d','body','hydro','root']:
 d=W/f'w141-{n}';f=d/'integrity-sha256.txt'
 if not f.exists():f=d/'SHA256SUMS'
 if not f.exists():R.append({'test':n+' final manifest pending','result':'NOT_VERIFIED','detail':None});continue
 for ln in f.read_text().splitlines():
  h,s=ln.split(maxsplit=1);p=d/s.strip().lstrip('*');R.append({'test':n+' final manifest '+s,'result':'PASS' if p.is_file() and sha(p)==h else 'FAIL','detail':None})
d=W/'w141-visual/body';m=d/'map.json'
if m.exists():
 j=json.loads(m.read_text());orig={sha(p):p for p in (W/'w141-body').glob('candidate-*.npz')}
 for group,v in j.items():
  if not isinstance(v,list):continue
  for r in v:
   if not isinstance(r,dict) or 'source_sha256' not in r or 'render_sha256' not in r:continue
   f=d/(r['label']+'.png');ok=r['source_sha256'] in orig and f.is_file() and sha(f)==r['render_sha256'];R.append({'test':'visual source/raster '+r['label'],'result':'PASS' if ok else 'FAIL','detail':None})
# D raster uses preview, compare actual final arrays explicitly and hash separately.
import numpy as np
d=W/'w141-visual-d';b=W/'w141-body'
preview=b/'D-skin-preview.npz';final=b/'candidate-D.npz'
binding=json.loads((d/'final-array-binding.json').read_text())
for k,p in [('preview',preview),('final',final)]:
 R.append({'test':'D '+k+' actual file exact','result':'PASS' if sha(p)==binding[k]['sha256'] else 'FAIL','detail':None})
with np.load(preview) as a,np.load(final) as z:
 for k in ['exterior_v','exterior_f']:
  ah=hashlib.sha256(a[k].tobytes()).hexdigest();zh=hashlib.sha256(z[k].tobytes()).hexdigest()
  R.append({'test':'D preview/final '+k+' exact actual bytes','result':'PASS' if ah==zh==binding['arrays'][k]['sha256'] and a[k].shape==z[k].shape else 'FAIL','detail':None})
for v in json.loads((d/'map.json').read_text()).values():
 for r in v:
  f=d/(r['label']+'.png');R.append({'test':'D actual preview raster '+r['label'],'result':'PASS' if sha(preview)==r['source_sha256'] and sha(f)==r['render_sha256'] else 'FAIL','detail':None})
summary=dict(collections.Counter(x['result'] for x in R));data=json.dumps(dict(summary=summary,results=R,scope='independent limited contracts plus recovered historical pinned evidence; no product adoption'),ensure_ascii=False,indent=2).encode()
with gzip.GzipFile(filename='',mode='wb',fileobj=(P/'crosscheck.json.gz').open('wb'),mtime=0) as f:f.write(data)
assert gzip.decompress((P/'crosscheck.json.gz').read_bytes())==data
(P/'crosscheck-summary.json').write_text(json.dumps(dict(summary=summary,raw_sha256=hashlib.sha256(data).hexdigest(),gzip_sha256=sha(P/'crosscheck.json.gz'),failures=[r for r in R if r['result']=='FAIL'],not_verified=[r for r in R if r['result']=='NOT_VERIFIED']),ensure_ascii=False,indent=2)+'\n');print(summary)
