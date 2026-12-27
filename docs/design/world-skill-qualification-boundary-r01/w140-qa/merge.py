from pathlib import Path
import hashlib,json,gzip,collections
P=Path(__file__).resolve().parent;W=P.parent
b=json.loads((P/'baseline.json').read_text());seen={x['test'] for x in b['results']};R=b['results']
for n in ['body','hydro','asset','ledger','visual','zip']:
 f=P/f'lane-{n}.json'
 if not f.exists():R.append({'test':n+' independent results absent at freeze','result':'NOT_VERIFIED','detail':'producer running'});continue
 for x in json.loads(f.read_text())['results']:
  if x['test'] not in seen:R.append(x);seen.add(x['test'])
for x in json.loads((P/'zip-r0-qa.json').read_text())['results']:
 if x['result']=='FAIL':R.append({**x,'test':'REJECTED HISTORICAL R0 '+x['test'],'detail':{'original':x['detail'],'current':'R1 corrected independently'}})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n in ['body','hydro','asset','ledger','visual','qualification']:
 d=W/f'w140-{n}';f=d/'integrity-sha256.txt'
 if not f.exists():R.append({'test':n+' pending manifest','result':'NOT_VERIFIED','detail':None});continue
 for line in f.read_text().splitlines():
  h,s=line.split(None,1);p=d/s.strip().lstrip('*');R.append({'test':n+' manifest '+s,'result':'PASS' if p.is_file() and sha(p)==h else 'FAIL','detail':None})
d=W/'w140-visual/body';p=[W/'w132-body/parallel/field-local.npz',*sorted((W/'w139-body').glob('candidate-*.npz')),*sorted((W/'w140-body').glob('candidate-*.npz'))];h={sha(x):x for x in p};m=json.loads((d/'fast-map.json').read_text())
for r in [m['validation']['old_render_sha']]+m['crop']+m['wide']:
 ok=r['source_sha256'] in h and sha(d/(r['label']+'.png'))==r['render_sha256'];R.append({'test':'visual '+r['label']+' actual named mesh/raster SHA','result':'PASS' if ok else 'FAIL','detail':None})
b['summary']=dict(collections.Counter(x['result'] for x in R));b['results']=R;raw=json.dumps(b,ensure_ascii=False,indent=2).encode()
with gzip.GzipFile(filename='',mode='wb',fileobj=(P/'crosscheck.json.gz').open('wb'),mtime=0) as f:f.write(raw)
assert gzip.decompress((P/'crosscheck.json.gz').read_bytes())==raw
(P/'crosscheck-summary.json').write_text(json.dumps({'fixed_parent':b['fixed_parent'],'summary':b['summary'],'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_bytes':len(raw),'gzip_sha256':sha(P/'crosscheck.json.gz'),'failures':[r for r in R if r['result']=='FAIL'],'not_verified':[r for r in R if r['result']=='NOT_VERIFIED']},ensure_ascii=False,indent=2)+'\n')
print(b['summary'])
