from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent
R=P.parent.parent/'parallel-r06/readback/restored/climate'
names=['base_r04.py','run.py','local.py','local_adjoint.py','GATES-FROZEN.json','DYNAMIC-GATES.json']
evidence=['TRACK-SUMMARY.json','LOCAL-TIME-RESULTS.json','LOCAL-ADJOINT-RESULTS.json','LOCAL-SPLIT-RESULTS.json']
rows=[]
for n in names+evidence:
 a=R/n
 digest=hashlib.sha256(a.read_bytes()).hexdigest()
 if n in names:assert hashlib.sha256((P/n).read_bytes()).hexdigest()==digest,n
 rows.append(dict(source='climate/'+n,copy=n if n in names else None,sha256=digest,bytes=a.stat().st_size))
(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(parent='ba583ae8c607a09d6a3080865109488a8b67265d',verification='restored R06 artifact and byte-equal copies; prior numerical evidence locked, not replaced',files=rows),indent=2)+'\n')
