import json, hashlib, sys
from pathlib import Path
P=Path(__file__).parent; raw=P/'compact-enthalpy-arrays.npz'; m=P/'array-chunk-manifest.json'
sha=lambda x:hashlib.sha256(x).hexdigest()
if sys.argv[-1]=='split':
 b=raw.read_bytes();records=[]
 for i,offset in enumerate(range(0,len(b),750000)):
  v=b[offset:offset+750000];path=P/f'compact-enthalpy-arrays.npz.part{i:03}';path.write_bytes(v);records.append(dict(file=path.name,bytes=len(v),sha256=sha(v)))
 m.write_text(json.dumps(dict(file=raw.name,bytes=len(b),sha256=sha(b),parts=records),indent=2))
else:
 q=json.loads(m.read_text());parts=[]
 for k in q['parts']:
  b=(P/k['file']).read_bytes();assert len(b)==k['bytes'] and sha(b)==k['sha256'];parts.append(b)
 b=b''.join(parts);assert len(b)==q['bytes'] and sha(b)==q['sha256'];raw.write_bytes(b)
 print('validated',raw.name)
