from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent;B=P.parents[1]; rows=[]
prior=json.loads((B/'parallel-r07/root/PRIOR-LOCK.json').read_text())
for r in prior['files']:
 d=B/f"parallel-r{r['wave']}";p=d/r['path'];a=d/'readback/restored'/r['path']
 for q in (p,a):
  b=q.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],str(q)
 rows.append(r)
d=B/'parallel-r07';m=json.loads((d/'PUBLICATION-MANIFEST.json').read_text())
for r in m['files']:
 for q in (d/r['path'],P/'prior-r07-readonly'/r['path']):
  b=q.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],str(q)
 rows.append(dict(wave='07',commit='2b9527e9a3efc3b6f4c2eb6d2145618870fbfe46',path=r['path'],sha256=r['sha256'],bytes=r['bytes']))
# Keep OSS publication and source lock untouched as well
oss=B/'oss-acquisition-r01';om=json.loads((oss/'publication/PUBLICATION-MANIFEST.json').read_text())
for r in om['files']:
 for q in (oss/'publication'/r['path'],oss/'readback'/r['path']):
  b=q.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],str(q)
out=dict(originals=len(rows),oss_publication_files=len(om['files']),files=rows,production_authorization=False)
(P/'PRIOR-LOCK.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('exact prior originals',len(rows),'source acquisition publication',len(om['files']))
