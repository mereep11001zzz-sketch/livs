import pathlib,json,hashlib
P=pathlib.Path(__file__).resolve().parent;p=P.parents[1]/'parallel-r05';m={r['path']:r for r in json.load(open(p/'PUBLICATION-MANIFEST.json'))['files']};rows=[]
names=['run.py','base_r04.py','dynamics_energy.py','dynamics_pv.py','DYNAMIC-GATES.json','GATES-FROZEN.json','LONG-TIME-DIAGNOSTIC-GATES.json','LONG-TIME-RESULTS.json','TRACK-SUMMARY.json','PV-CONSTRAINED-RESULTS.json']
for k,s in enumerate(names):
 n='climate/'+s;r=m[n];b=(p/'readback/restored'/n).read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256'];assert (p/n).read_bytes()==b
 if k<7:assert (P/s).read_bytes()==b
 rows.append(dict(source=n,copy=s if k<7 else None,sha256=r['sha256'],bytes=r['bytes']))
(P/'SOURCE-LOCK.json').write_text(json.dumps({'parent':'b62db96d7dc31963cdf2af8c50c0469c21696ab7','files':rows},indent=2)+'\n')
