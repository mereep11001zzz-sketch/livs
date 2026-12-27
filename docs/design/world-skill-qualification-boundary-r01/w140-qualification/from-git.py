"""Generate expected manifest from independent local original bytes, checked against fixed remote Git tree IDs; never read target ZIP.
This uses Git SHA-1 object IDs as historical source identity plus SHA-256 content hash for new verifier. It is not a signed publisher authentication.
"""
import subprocess,hashlib,json
from pathlib import Path
repo='livs-geo-cache';rev='092ca98cbf5685bade291ecf20afba33b4389968'
prefix='docs/design/world-local-surface-moist-dynamics-r01/'
paths=subprocess.check_output(['git','-C',repo,'ls-tree','-rz',rev,prefix,'docs/design/README.md']).split(b'\0')
rows=[]
for line in paths:
 if not line:continue
 status,name=line.split(b'\t',1);mode,typ,oid=status.decode().split();name=name.decode()
 assert mode=='100644' and typ=='blob'
 if name=='docs/design/README.md':p=Path('w139-design-index.md')
 elif name==prefix+'README.md':p=Path('w139-package-readme.md')
 else:p=Path(name.removeprefix(prefix))
 data=p.read_bytes();num=len(data)
 assert hashlib.sha1(f'blob {num}\0'.encode()+data).hexdigest()==oid,(name,oid)
 rows.append({'path':name,'bytes':num,'sha256':hashlib.sha256(data).hexdigest()})
assert len(rows)==268
path=Path('w140-qualification/w139-git-content.json')
path.write_text(json.dumps({'schema':'livs.bundle.sha256.v1','files':sorted(rows,key=lambda x:x['path'])},ensure_ascii=False,indent=2))
print(hashlib.sha256(path.read_bytes()).hexdigest(),len(rows))
