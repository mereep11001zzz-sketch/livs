import json,pathlib,subprocess,hashlib,concurrent.futures
D=pathlib.Path(__file__).resolve().parent
def get(r):
 p=D/r['file'];p.parent.mkdir(exist_ok=True)
 if not p.exists():subprocess.run(['curl','-fsSL','--retry','4','https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+r['commit']+'/'+r['path'],'-o',str(p)],check=True)
 assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 return p.name
with concurrent.futures.ThreadPoolExecutor(5) as ex:print(list(ex.map(get,json.loads((D/'geo-lock.json').read_text()))))
