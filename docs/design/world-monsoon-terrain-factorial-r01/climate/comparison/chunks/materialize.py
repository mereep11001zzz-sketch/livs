from pathlib import Path
import sys,hashlib,json
s=Path(__file__).parent;m=json.load(open(s/'manifest.json'));p=Path(sys.argv[1]);b=[]
for q in m['parts']:
 d=(s/q['file']).read_bytes();assert len(d)==q['bytes'] and hashlib.sha256(d).hexdigest()==q['sha256'];b.append(d)
d=b''.join(b);assert len(d)==m['bytes'] and hashlib.sha256(d).hexdigest()==m['sha256'];p.write_bytes(d)
