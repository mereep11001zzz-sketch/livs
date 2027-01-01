from pathlib import Path
import json,base64,hashlib,zipfile,io
p=Path(__file__).parent;am=json.load(open(p/'ARCHIVE-MANIFEST.json'));pub=json.load(open(p/'PUBLICATION-MANIFEST.json'))
def sha(b):return hashlib.sha256(b).hexdigest()
chunks=[]
for o in am['parts']:
 b=base64.b64decode((p/o['path']).read_text(),validate=True);assert len(b)==o['bytes'] and sha(b)==o['sha256'],o['path'];chunks.append(b)
data=b''.join(chunks);assert len(data)==am['archive_bytes'] and sha(data)==am['archive_sha256']
out=p/'restored';out.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as z:
 for o in pub['files']:
  b=z.read(o['path']);assert len(b)==o['bytes'] and sha(b)==o['sha256'],o['path'];q=out/o['path'];q.parent.mkdir(parents=True,exist_ok=True)
  if q.exists():assert q.read_bytes()==b
  else:q.write_bytes(b)
print('Exact restored files:',len(pub['files']))
