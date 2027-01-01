from pathlib import Path
import json,hashlib,subprocess
p=Path(__file__).parent
for f in json.load(open(p/'REFERENCE-INPUTS.json'))['files']:
 t=p/f['path'];t.parent.mkdir(exist_ok=True)
 if not t.exists():subprocess.run(['curl','-fLsS','--max-time','180',f['url'],'-o',str(t)],check=True)
 b=t.read_bytes();assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256'],f['path']
 print(f['path'],'exact')
