"""Refetch immutable source files only; never modify LIVS upstream."""
import json,hashlib,urllib.parse,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
p=Path(__file__).resolve().parent
def fetch(r):
 path=p/r['local'];path.parent.mkdir(parents=True,exist_ok=True)
 url='https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+r['commit']+'/'+urllib.parse.quote(r['path'])
 tmp=path.with_name(path.name+'.download')
 subprocess.run(['curl','-fsSL','--retry','3',url,'-o',str(tmp)],check=True)
 b=tmp.read_bytes()
 assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],r['local']
 tmp.replace(path);return r['local']
with ThreadPoolExecutor(max_workers=6) as ex:
 items=list(ex.map(fetch,json.loads((p/'source-hashes.json').read_text())))
print('source SHA256 matched',len(items))
