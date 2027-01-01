from pathlib import Path
import json,hashlib,urllib.request
p=Path(__file__).resolve().parent
for x in json.load(open(p/'REFERENCE-INPUTS.json'))['files']:
 q=(p/x['path']) if x['path'].endswith('.py') or x['path']=='r09-warm-reference.json' else p/'reference'/x['path']
 q.parent.mkdir(exist_ok=True,parents=True)
 if not q.exists():q.write_bytes(urllib.request.urlopen(x['url'],timeout=120).read())
 assert q.stat().st_size==x['bytes'] and hashlib.sha256(q.read_bytes()).hexdigest()==x['sha256'],x['path']
 print('exact',x['path'])
