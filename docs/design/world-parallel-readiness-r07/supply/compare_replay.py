from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
items=[]
for n in ('monthly.tsv','annual.tsv','cell-forcing.tsv'):
    b=(D/n).read_bytes().splitlines(keepends=True)
    selected=b[0]+b''.join(x for x in b[1:] if x.startswith(b'N06-U03\t'))
    replay=(D/'replay-u03'/n).read_bytes()
    items.append(dict(path=n,rows=len(selected.splitlines())-1,baseline_sha256=hashlib.sha256(selected).hexdigest(),replay_sha256=hashlib.sha256(replay).hexdigest(),exact=selected==replay))
(D/'replay-check.json').write_text(json.dumps(items,indent=2)+'\n')
assert all(x['exact'] for x in items)
