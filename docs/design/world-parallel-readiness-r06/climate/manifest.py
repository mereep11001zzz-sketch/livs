from pathlib import Path
import json,hashlib
P=Path(__file__).parent
a=[]
for f in sorted(P.iterdir()):
 if f.is_file() and f.name not in ['TRACK-MANIFEST.json']:
  b=f.read_bytes();a.append({'path':f.name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
(P/'TRACK-MANIFEST.json').write_text(json.dumps({'files':a},indent=2)+'\n')
