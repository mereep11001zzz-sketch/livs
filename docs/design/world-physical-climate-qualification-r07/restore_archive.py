"""Restore publication bundle, verify all exact byte hashes, never overwrite prior results."""
from pathlib import Path
import json,hashlib,base64,zipfile,lzma,io,numpy as np
root=Path(__file__).resolve().parent
manifest=json.loads((root/'PUBLICATION-MANIFEST.json').read_text())
am=json.loads((root/'ARCHIVE-MANIFEST.json').read_text())
def sha(x):return hashlib.sha256(x).hexdigest()
data=b''
for p in am['parts']:
 s=(root/p['path']).read_text()
 b=base64.b64decode(s,validate=True)
 assert len(b)==p['bytes'] and sha(b)==p['sha256'],p['path']
 data+=b
assert len(data)==am['archive_bytes'] and sha(data)==am['archive_sha256']
out=root/'restored'
out.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as z:
 for obj in manifest['files']:
  name=obj['path']
  if name=='radiation-full-predictions.npz':
   d=np.load(io.BytesIO(lzma.decompress(z.read('full-predictions-dedup.npz.xz'))))
   arr={k:d[k+'-unique'][d[k+'-index']] for k in am['full_prediction_keys']}
   b=io.BytesIO();np.savez_compressed(b,**arr);v=b.getvalue()
  else:v=z.read(name)
  assert len(v)==obj['bytes'] and sha(v)==obj['sha256'],name
  f=out/name
  if f.exists():assert f.read_bytes()==v,name
  else:f.write_bytes(v)
print('Exact files restored:',len(manifest['files']))
