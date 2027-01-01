import pathlib,subprocess,json,hashlib,base64,zipfile,io,concurrent.futures,sys
B=pathlib.Path(__file__).resolve().parents[2]
for ver,sha in [('r02','75ac81981f2384b8651a85f1d55d7bccd2826445'),('r01','de9d5abefe5c826a77a650713f81b01b5f7d2c7e')]:
 d=B/f'parallel-{ver}';d.mkdir(exist_ok=True);rb=d/'readback';rb.mkdir(exist_ok=True)
 url=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{sha}/docs/design/world-parallel-readiness-{ver}/'
 def fetch(p):
  f=rb/p;f.parent.mkdir(parents=True,exist_ok=True)
  subprocess.run(['curl','-fsSL','--retry','4',url+p,'-o',str(f)],check=True);return f.read_bytes()
 pu=json.loads(fetch('PUBLICATION-MANIFEST.json'));a=json.loads(fetch('ARCHIVE-MANIFEST.json'));fetch('FINAL-VERIFICATION.json')
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: bs=list(ex.map(fetch,[x['path'] for x in a['parts']]))
 H=lambda x:hashlib.sha256(x).hexdigest()
 parts=[base64.b64decode(x,validate=True) for x in bs]
 for x,r in zip(parts,a['parts']): assert len(x)==r['bytes'] and H(x)==r['sha256']
 z=b''.join(parts);assert H(z)==a['archive_sha256']
 with zipfile.ZipFile(io.BytesIO(z)) as Z:
  for r in pu['files']:
   n=r['path'];b=Z.read(n);assert H(b)==r['sha256'] and len(b)==r['bytes']
   for f in (d/n,rb/'restored'/n):f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
 (d/'PUBLICATION-MANIFEST.json').write_bytes((rb/'PUBLICATION-MANIFEST.json').read_bytes())
 print(ver,len(pu['files']), 'exact',flush=True)
