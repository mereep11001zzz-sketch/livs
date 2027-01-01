from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
files=['source-lock.json','monthly.tsv','annual.tsv','cell-annual.tsv','cell-runoff.tsv','BASEFLOW-CONTROLS.json','terrain-edges.tsv','route-monthly.tsv','instantaneous-checks.tsv','TERRAIN-AUDIT.json','ROUTE-CONTROLS.json','seasonal-storage.tsv','SEASONAL-STORAGE-SUMMARY.json','STORAGE-CONTROLS.json','spill-head-diagnostic.tsv','SPILL-HEAD-SUMMARY.json','SURFACE-COMPARISON.json','ROUTE-CONVERGENCE.json','N03-CAPACITY-SENSITIVITY.json','SOURCE-TO-SUPPLY.json','TRACK-SUMMARY.json','r09-water.png']
out=[]
for f in files:
 a=(D/f).read_bytes();b=(D/'replay'/f).read_bytes();out.append(dict(path=f,base_sha256=hashlib.sha256(a).hexdigest(),replay_sha256=hashlib.sha256(b).hexdigest(),exact=a==b))
(D/'REPLAY-CHECK.json').write_text(json.dumps(out,indent=2)+'\n')
assert all(x['exact'] for x in out)
(D/'replay-before.sha256').write_text(''.join(f"{x['base_sha256']}  {x['path']}\n" for x in out))
print(len(out),'files exact')
