from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent;B=P.parents[1]; rows=[]
for ver,commit in [('01','de9d5abefe5c826a77a650713f81b01b5f7d2c7e'),('02','75ac81981f2384b8651a85f1d55d7bccd2826445'),('03','49462b3b0d53b7d8e3557f9bba3500f7ed4544cf')]:
 d=B/f'parallel-r{ver}';r=d/'readback/restored';m=json.loads((d/'PUBLICATION-MANIFEST.json').read_text())
 for x in m['files']:
  a=r/x['path']; b=a.read_bytes(); assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'], (ver,x['path'])
  # Original copies may have had intentional independent replay; audit against frozen archive and preserve result.
  p=d/x['path']
  assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],(ver,x['path'],'local')
  rows.append({'wave':ver,'commit':commit,'path':x['path'],'sha256':x['sha256'],'bytes':x['bytes']})
out={'originals':len(rows),'files':rows,'production_authorization':False}
(P/'PRIOR-LOCK.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('exact prior originals',len(rows))
