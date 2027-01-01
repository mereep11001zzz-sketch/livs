import pathlib,json,hashlib
D=pathlib.Path(__file__).parent; R=D.parents[1]/'parallel-r02';M=json.loads((R/'readback/PUBLICATION-MANIFEST.json').read_text());idx={r['path']:r for r in M['files']}
mapping={x:x for x in ['evaluate.py','r01-input.json','r01-publication-hash-subset.json','r01-source-hashes.json','w132-profiles.csv','w133-build.py']}
mapping.update({'r02-results.json':'results.json','r02-bridge-results.json':'bridge-results.json','r02-uniform-results.json':'uniform-results.json','R02-bridge-original.py':'bridge.py'})
sha=lambda data:hashlib.sha256(data).hexdigest()
rows=[]
for dest,src in mapping.items():
 a=idx['representative/'+src];b=(D/dest).read_bytes(); assert a['sha256']==sha(b)==sha((R/'readback/restored/representative'/src).read_bytes());assert a['bytes']==len(b)
 rows.append({'copy':dest,'source':'representative/'+src,'sha256':sha(b),'bytes':len(b)})
out={'parent_fixed_commit':'75ac81981f2384b8651a85f1d55d7bccd2826445','manifest_sha256':sha((R/'readback/PUBLICATION-MANIFEST.json').read_bytes()),'files':rows}
(D/'SOURCE-LOCK.json').write_text(json.dumps(out,indent=2)+'\n'); print(len(rows),'exact sources')
