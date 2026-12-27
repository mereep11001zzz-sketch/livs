import json,hashlib,subprocess
from pathlib import Path
P=Path(__file__).parent;S=P/'source';S.mkdir(exist_ok=True)
base='6f4ca5f0856b9aecc6c367f8e7c54584ddeea9a0';prefix='docs/design/world-integrated-natural-r01/climate/'
sha=lambda b:hashlib.sha256(b).hexdigest()
def materialize(path,name):
 f=S/name
 if not f.exists():f.write_bytes(subprocess.check_output(['git','-C','livs-geo-cache','show',base+':'+path]))
 blob=subprocess.check_output(['git','-C','livs-geo-cache','rev-parse',base+':'+path]).decode().strip()
 assert subprocess.check_output(['git','hash-object',str(f)]).decode().strip()==blob
 return f,dict(local=name,repo=path,git_blob=blob,sha256=sha(f.read_bytes()))
m,rec=materialize(prefix+'climate-chunk-manifest.json','climate-chunk-manifest.json');manifest=json.loads(m.read_text());records=[rec]
full=S/manifest['name']
if not full.exists():
 with full.open('wb') as out:
  for q in manifest['parts']:
   f,r=materialize(prefix+q['name'],q['name']);b=f.read_bytes();assert len(b)==q['bytes'] and sha(b)==q['sha256'];out.write(b);records.append(r)
else:
 for q in manifest['parts']:
  path=prefix+q['name'];blob=subprocess.check_output(['git','-C','livs-geo-cache','rev-parse',base+':'+path]).decode().strip();records.append(dict(local=q['name'],repo=path,git_blob=blob,sha256=q['sha256']))
assert len(full.read_bytes())==manifest['bytes'] and sha(full.read_bytes())==manifest['sha256']
_,r=materialize('docs/design/world-climate-cause-controls-r01/regions/evaluate.py','W110-evaluate.py');records.append(r)
(P/'source-manifest.json').write_text(json.dumps(dict(commit=base,climate_sha256=manifest['sha256'],records=records),indent=2))
