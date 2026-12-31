"""Reassemble exact result archives from this directory. Refuses overwrites with different bytes."""
import pathlib,base64,hashlib,json,io,zipfile
p=pathlib.Path(__file__).resolve().parent
dest=p/'restored';dest.mkdir(exist_ok=True)
for mf in sorted(p.glob('artifacts-*.json')):
 d=json.loads(mf.read_text())
 for r in d['files']:
  b=b''.join(base64.b64decode((p/f).read_text()) for f in r['parts'])
  assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   for m in d['members']:
    data=z.read(m['name']);assert len(data)==m['bytes'] and hashlib.sha256(data).hexdigest()==m['sha256']
    f=dest/pathlib.Path(m['name']).name
    if f.exists() and f.read_bytes()!=data:raise RuntimeError(f'conflict: {f}')
    f.write_bytes(data)
 print(mf.name,'verified')
