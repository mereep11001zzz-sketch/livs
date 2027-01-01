import pathlib,json,hashlib
P=pathlib.Path(__file__).resolve().parent;p=P.parents[1]/'parallel-r04';m={r['path']:r for r in json.load(open(p/'PUBLICATION-MANIFEST.json'))['files']};rows=[]
for src,dst in [('run.py','run.py'),('dynamics.py','base_r04.py'),('DYNAMIC-GATES.json','DYNAMIC-GATES.json'),('GATES-FROZEN.json','GATES-FROZEN.json'),('DYNAMIC-RESULTS.json',None),('PV-DIAGNOSTIC.json',None),('TRACK-SUMMARY.json',None)]:
 n='climate/'+src;r=m[n];b=(p/'readback/restored'/n).read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256'];assert (p/n).read_bytes()==b
 if dst:assert (P/dst).read_bytes()==b
 rows.append(dict(source=n,copy=dst,sha256=r['sha256'],bytes=r['bytes']))
(P/'SOURCE-LOCK.json').write_text(json.dumps({'parent':'e1c56935c52aa40f9d3018268b344683ff399583','files':rows},indent=2)+'\n')
