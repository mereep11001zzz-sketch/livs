from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent;B=P.parents[1];rows=[]
old=B/'parallel-r22';prior=json.loads((old/'root/PRIOR-LOCK.json').read_text())
for r in prior['files']:
 d=B/f"parallel-r{r['wave']}";p=d/r['path']
 if r['wave']=='07':a=B/'parallel-r08/root/prior-r07-readonly'/r['path']
 else:a=d/'readback/restored'/r['path']
 for q in (p,a):
  b=q.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],str(q)
 rows.append(r)
m=json.loads((old/'PUBLICATION-MANIFEST.json').read_text())
for r in m['files']:
 for q in (old/r['path'],old/'readback/restored'/r['path']):
  b=q.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],str(q)
 rows.append(dict(wave='22',commit='49ce0392684bcc30716764b8d6722511ab791ac5',path=r['path'],sha256=r['sha256'],bytes=r['bytes']))
oss=B/'oss-acquisition-r01';om=json.loads((oss/'publication/PUBLICATION-MANIFEST.json').read_text())
for r in om['files']:
 for q in (oss/'publication'/r['path'],oss/'readback'/r['path']):
  b=q.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],str(q)
out=dict(originals=len(rows),oss_publication_files=len(om['files']),files=rows,production_authorization=False)
(P/'PRIOR-LOCK.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('exact prior originals',len(rows),'source acquisition publication',len(om['files']))
