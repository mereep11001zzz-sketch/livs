from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent;R=D.parents[1]/'parallel-r03'
m=json.loads((R/'readback/PUBLICATION-MANIFEST.json').read_text());idx={r['path']:r for r in m['files']}
map={n:n for n in ['evaluate.py','r01-input.json','r01-source-hashes.json','r01-publication-hash-subset.json','w132-profiles.csv','w133-build.py','arm_baseline.py','motion.py','r02-results.json','r02-bridge-results.json']}
map.update({'r03-motion-results.json':'motion-results.json','r03-reach-near-results.json':'reach-near-results.json'})
rows=[]
for dst,src in map.items():
 r=idx['representative/'+src];b=(D/dst).read_bytes();h=hashlib.sha256(b).hexdigest()
 assert h==r['sha256'] and len(b)==r['bytes'] and h==hashlib.sha256((R/'readback/restored/representative'/src).read_bytes()).hexdigest(),dst
 rows.append({'copy':dst,'source':'representative/'+src,'sha256':h,'bytes':len(b)})
out={'parent_fixed_commit':'49462b3b0d53b7d8e3557f9bba3500f7ed4544cf','files':rows}
(D/'SOURCE-LOCK.json').write_text(json.dumps(out,indent=2)+'\n');print(len(rows),'exact')
