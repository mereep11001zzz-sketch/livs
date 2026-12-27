import argparse,hashlib,json
from pathlib import Path
p=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument('--split',action='store_true');a=parser.parse_args()
m=p/'split-manifest.json'
if a.split:
 files={}
 for f in sorted(p.glob('*.gz')):
  if f.stat().st_size<=2*1024*1024:continue
  data=f.read_bytes();parts=[]
  for i in range(0,len(data),750*1024):
   name=f.name+f'.part{i//(750*1024):03d}';chunk=data[i:i+750*1024];(p/name).write_bytes(chunk);parts.append({'file':name,'bytes':len(chunk),'sha256':hashlib.sha256(chunk).hexdigest()})
  files[f.name]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'parts':parts}
 m.write_text(json.dumps(files,indent=2)+'\n')
else:
 files=json.loads(m.read_text())
 for n,r in files.items():
  parts=[]
  for part in r['parts']:
   b=(p/part['file']).read_bytes();assert len(b)==part['bytes'] and hashlib.sha256(b).hexdigest()==part['sha256'];parts.append(b)
  result=b''.join(parts);assert len(result)==r['bytes'] and hashlib.sha256(result).hexdigest()==r['sha256']
  f=p/n
  if f.exists():assert f.read_bytes()==result
  else:f.write_bytes(result)
  print(n,'verified',len(result))
