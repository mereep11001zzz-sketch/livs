"""Fetch only already identified fixed GitHub source blobs using SHA256 locks.
Large geometry/fields stay outside climate publication directory.
R21 raw archives remain unchanged; verify_column_boundary.py uses a restored R21 tree.
"""
import hashlib,json,pathlib,subprocess,concurrent.futures,urllib.parse
P=pathlib.Path(__file__).resolve().parent
headers=['source-hashes.json','extra-source-hashes.json','geometry-source-hashes.json','r06-module-source-hashes.json','r21-manifest-lock.json']
rows={}
for name in headers:
 for r in json.loads((P/name).read_text()):
  if r.get('failed'):continue
  rows[r['local']]=r
def get(r):
 p=P/r['local'];p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():
  url='https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+r['commit']+'/'+urllib.parse.quote(r['path'])
  subprocess.run(['curl','-fLsS','--retry','3',url,'-o',str(p)],check=True)
 b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],r['path']
 return str(p)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:print('fixed objects exact',len(list(e.map(get,rows.values()))))
