from pathlib import Path
import json,hashlib,base64,zipfile,io
p=Path(__file__).parent;m=json.load(open(p/'CHECKPOINT-MANIFEST.json'))
sha=lambda b:hashlib.sha256(b).hexdigest()
a=[]
for r in m['parts']:
 b=base64.b64decode((p/r['path']).read_bytes(),validate=True);assert len(b)==r['bytes'] and sha(b)==r['sha256'];a.append(b)
data=b''.join(a);assert len(data)==m['archive_bytes'] and sha(data)==m['archive_sha256']
out=p/'restored';out.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as z:
 for r in m['files']:
  b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];f=out/r['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
print('restored exact',len(m['files']),m['status'])
