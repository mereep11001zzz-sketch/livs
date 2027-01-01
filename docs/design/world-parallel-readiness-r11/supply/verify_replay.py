from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;rows=[]
for p in sorted((D/'replay').rglob('*')):
 if not p.is_file() or p.suffix=='.log':continue
 q=D/p.relative_to(D/'replay')
 if not q.exists():continue
 a=q.read_bytes();b=p.read_bytes()
 rows.append(dict(path=str(q.relative_to(D)),base_sha256=hashlib.sha256(a).hexdigest(),replay_sha256=hashlib.sha256(b).hexdigest(),exact=a==b))
(D/'REPLAY-CHECK.json').write_text(json.dumps(rows,indent=2)+'\n')
assert all(x['exact'] for x in rows)
(D/'replay-before.sha256').write_text(''.join(f"{x['base_sha256']}  {x['path']}\n" for x in rows))
print(len(rows),'files exactly reproduced')
