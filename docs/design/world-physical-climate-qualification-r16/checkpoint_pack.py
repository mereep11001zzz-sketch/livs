"""Persist exact checkpoints before the resumed high-resolution jobs finish."""
import pathlib,json,hashlib,base64,zipfile
p=pathlib.Path('.');dest=p/'checkpoint56';dest.mkdir(exist_ok=True)
d=json.load(open('disconnect-checkpoint.json'));keys=set(d['saved']);assert len(keys)==56
sha=lambda b:hashlib.sha256(b).hexdigest()
rows=[];files=[]
for loc in ('column-parts','joint-parts','collision-free-parts'):
 for k in sorted(keys):
  f=p/loc/(k+'.json')
  if f.exists():
   files.extend([f,f.with_suffix('.npz')]);rows.append(json.loads(f.read_text()))
assert len(rows)==56 and len(files)==112
# raw static local experiments and interrupted run logs; explicit checkpoint scope
for n in ('disconnect-checkpoint.json','matrix-complete.json','matrix.json','matrix-final.json','local-spectrum-results.json','local-fixed-capacity-results.json','local-weighted-results.json','mixed-parcel-results.json','cohort-control-results.json','performance-control.json','columns.log','joint-columns.log','partial-audit.log'):
 files.append(p/n)
records=[dict(path=str(x),bytes=x.stat().st_size,sha256=sha(x.read_bytes())) for x in files]
with zipfile.ZipFile(dest/'checkpoint56.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for f in files:z.write(f,str(f))
data=(dest/'checkpoint56.zip').read_bytes()
parts=[]
for j,off in enumerate(range(0,len(data),240000),1):
 b=data[off:off+240000];name=f'checkpoint-{j:03}.b64';(dest/name).write_bytes(base64.b64encode(b));parts.append(dict(path=name,bytes=len(b),sha256=sha(b)))
manifest=dict(status='INCOMPLETE_56_OF_66',source_commit='233dfaf8f912073a245451251edc3166c1601e69',files=records,archive_bytes=len(data),archive_sha256=sha(data),parts=parts,completed_keys=sorted(keys))
(dest/'CHECKPOINT-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('checkpoint',len(files),len(data),len(parts))
