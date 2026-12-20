from pathlib import Path
import json,hashlib,sys
def digest(p):
 return hashlib.sha256(p.read_bytes()).hexdigest()
def collect(d):
 p=d/'models.jsonl'
 rows=[json.loads(x) for x in p.read_bytes().splitlines()]
 vals={r['stem']+'.sample':r['digest'] for r in rows}
 assert len(vals)==len(rows)==1174
 files={p.name:digest(p) for p in d.iterdir() if p.suffix in ('.sample','.topo')}
 assert {k:v for k,v in files.items() if k.endswith('.sample')}==vals
 combined=hashlib.sha256(''.join(files[k]+'  '+k+'\n' for k in sorted(files)).encode()).hexdigest()
 print(d.parent.parent.name, 'models.jsonl',digest(p),'samples',len(vals),'topology',len(files)-len(vals),'combined',combined)
 return files
x,y=(collect(Path(d)/'body/thigh') for d in sys.argv[1:3])
diff=[k for k in sorted(x.keys()|y.keys()) if x.get(k)!=y.get(k)]
print('mismatches',len(diff),diff[:8])
assert not diff
