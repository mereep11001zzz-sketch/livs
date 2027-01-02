import pathlib,json,hashlib
D=pathlib.Path(__file__).parent;files=[]
for f in sorted(D.rglob('*')):
 if f.is_file() and f.name!='TRACK-MANIFEST.json' and '__pycache__' not in f.parts:
  files.append(dict(path=str(f.relative_to(D)),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files),indent=2)+'\n');assert all(x['sha256']==hashlib.sha256((D/x['path']).read_bytes()).hexdigest() for x in files);print(len(files),sum(x['bytes'] for x in files))
