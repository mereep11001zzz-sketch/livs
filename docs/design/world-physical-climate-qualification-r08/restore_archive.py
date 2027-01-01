from pathlib import Path
import base64,hashlib,json,zipfile,io,sys,subprocess
p=Path(__file__).resolve().parent;m=json.load(open(p/'ARCHIVE-MANIFEST.json'));pub=json.load(open(p/'PUBLICATION-MANIFEST.json'))
def sha(b):return hashlib.sha256(b).hexdigest()
chunks=[]
for a in m['parts']:
 b=base64.b64decode((p/a['path']).read_text(),validate=True);assert len(b)==a['bytes'] and sha(b)==a['sha256'],a['path'];chunks.append(b)
data=b''.join(chunks);assert len(data)==m['archive_bytes'] and sha(data)==m['archive_sha256']
out=p/'restored';out.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as z:
  for obj in pub['files']:
   name=obj['path']
   if name.startswith('flux-') and name.endswith('.npz'):continue
   b=z.read(name);assert len(b)==obj['bytes'] and sha(b)==obj['sha256'],name
   file=out/name
   if file.exists():assert file.read_bytes()==b,name
   else:file.write_bytes(b)
subprocess.run([sys.executable,str(out/'pack_flux.py'),'restore',str(out)],check=True)
for obj in pub['files']:
 b=(out/obj['path']).read_bytes();assert len(b)==obj['bytes'] and sha(b)==obj['sha256'],obj['path']
print('Exact files restored:',len(pub['files']))
