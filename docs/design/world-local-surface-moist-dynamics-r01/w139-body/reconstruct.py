"""Lossless multipart publication; exact original NPZ bytes recoverable."""
import pathlib,hashlib,json,sys
P=pathlib.Path(__file__).resolve().parent
D=P/'parts'
def sha(x):return hashlib.sha256(x).hexdigest()
if '--split' in sys.argv:
 D.mkdir(exist_ok=True);rows={}
 for p in sorted(P.glob('candidate-*.npz')):
  if p.name in ['candidate-R.npz','candidate-S.npz']:continue
  a=p.read_bytes(); pp=[]
  for i in range(0,len(a),768*1024):
   q=D/(p.name+f'.part{len(pp):02d}');b=a[i:i+768*1024];q.write_bytes(b);pp.append({'file':str(q.relative_to(P)),'bytes':len(b),'sha256':sha(b)})
  rows[p.name]={'bytes':len(a),'sha256':sha(a),'parts':pp}
 (P/'multipart.json').write_text(json.dumps(rows,indent=2)+'\n')
else:
 for n,x in json.load(open(P/'multipart.json')).items():
  chunks=[]
  for a in x['parts']:
   b=(P/a['file']).read_bytes();assert len(b)==a['bytes'] and sha(b)==a['sha256'];chunks.append(b)
  b=b''.join(chunks);assert len(b)==x['bytes'] and sha(b)==x['sha256']
  dest=P/n
  if dest.exists():assert dest.read_bytes()==b
  else:dest.write_bytes(b)
  print(n,len(b),sha(b),'verified')
