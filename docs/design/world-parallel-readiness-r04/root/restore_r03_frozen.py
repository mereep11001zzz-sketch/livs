from pathlib import Path
import json,hashlib,base64,zipfile,io
B=Path(__file__).resolve().parents[2];d=B/'parallel-r03';rb=d/'readback';sha=lambda b:hashlib.sha256(b).hexdigest()
m=json.loads((rb/'ARCHIVE-MANIFEST.json').read_text());pub=json.loads((rb/'PUBLICATION-MANIFEST.json').read_text())
z=b''.join(base64.b64decode((rb/r['path']).read_bytes(),validate=True) for r in m['parts']);assert sha(z)==m['archive_sha256']
changed=[]
with zipfile.ZipFile(io.BytesIO(z)) as Z:
 for r in pub['files']:
  n=r['path'];b=Z.read(n);assert len(b)==r['bytes'] and sha(b)==r['sha256']
  dest=rb/'restored'/n
  if not dest.exists() or sha(dest.read_bytes())!=r['sha256']:
   if dest.exists():
    out=Path(__file__).parent/'prior-r03-replay'/n;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(dest.read_bytes())
    changed.append({'path':n,'replay_sha256':sha(dest.read_bytes()),'original_sha256':r['sha256']})
   dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
(Path(__file__).parent/'R03-REPLAY-RESTORATION.json').write_text(json.dumps({'fixed_commit':'49462b3b0d53b7d8e3557f9bba3500f7ed4544cf','changed_replay_outputs':changed,'original_archive_sha256':m['archive_sha256'],'originals':len(pub['files'])},indent=2)+'\n')
print(changed)
