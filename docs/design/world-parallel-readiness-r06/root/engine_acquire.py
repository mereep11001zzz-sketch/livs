from pathlib import Path
import json,hashlib,subprocess,concurrent.futures
P=Path(__file__).resolve().parent;commit='b62db96d7dc31963cdf2af8c50c0469c21696ab7'
a=json.loads((P/'ENGINE-TREE-EXTRACT.json').read_text());assert not a['truncated']
rows=[r for r in a['tree'] if r['path'].startswith('engine/') and r['type']=='blob']
def get(r):
 p=P/'engine-source'/r['path'];p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():subprocess.run(['curl','-fsSL','--retry','4',f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/{r["path"]}','-o',str(p)],check=True)
 b=p.read_bytes();assert len(b)==r['size'];g=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();assert g==r['sha']
 return {'path':r['path'],'bytes':len(b),'git_blob_sha':g,'sha256':hashlib.sha256(b).hexdigest()}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:lock=list(ex.map(get,rows))
(P/'ENGINE-SOURCE-LOCK.json').write_text(json.dumps({'commit':commit,'files':lock},indent=2)+'\n')
print('fixed engine source files',len(lock))
