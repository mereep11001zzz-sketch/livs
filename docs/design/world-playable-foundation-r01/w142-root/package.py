"""Create fixed deliverable from finalized original evidence; no generated expectations from ZIP."""
import pathlib, hashlib,json,zipfile
root=pathlib.Path(__file__).resolve().parent.parent
prefix='docs/design/world-playable-foundation-r01/'
# Authors' originals, sources, tests, reports. Build caches and ephemeral executables excluded by explicit path rules.
def selected(p):
 rel=p.relative_to(root)
 return not any(x in {'__pycache__','.git','CMakeFiles','build-cache','cmake-build'} for x in rel.parts) and p.suffix not in {'.pyc','.o','.obj','.a','.so','.exe'} and not any(x.startswith('cmake-build-') for x in rel.parts)
files=[]
for d in sorted(root.glob('w142-*')):
 if d.is_dir():
  for p in sorted(d.rglob('*')):
   if p.is_file() and selected(p): files.append((prefix+p.relative_to(root).as_posix(),p))
files.append((prefix+'README.md',root/'w142-root/README.md'))
# Exact source paths, digests and sizes.
rows=[]
for path,p in sorted(files):
 b=p.read_bytes();rows.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
man={'schema':'livs.bundle.sha256.v1','files':rows}
(root/'w142-package-expected.json').write_text(json.dumps(man,ensure_ascii=False,indent=2)+'\n')
with zipfile.ZipFile(root/'LIVS-WORLD142-verified-evidence.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=False) as z:
 for path,p in sorted(files):
  b=p.read_bytes()
  expected=next(r for r in rows if r['path']==path)
  assert hashlib.sha256(b).hexdigest()==expected['sha256'] and len(b)==expected['bytes']
  z.writestr(path,b)
print(len(rows),sum(r['bytes'] for r in rows),(root/'LIVS-WORLD142-verified-evidence.zip').stat().st_size)
print('ZIP SHA',hashlib.sha256((root/'LIVS-WORLD142-verified-evidence.zip').read_bytes()).hexdigest())
print('MANIFEST SHA',hashlib.sha256((root/'w142-package-expected.json').read_bytes()).hexdigest())
