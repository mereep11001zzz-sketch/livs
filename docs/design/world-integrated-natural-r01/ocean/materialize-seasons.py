#!/usr/bin/env python3
"""Split/materialize exact season NPZ in deterministic chunks. Use --split after numerical rerun."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=Path(__file__).parent);p.add_argument('--dest',type=Path,required=True);p.add_argument('--split',action='store_true');a=p.parse_args()
d=a.data;a.dest.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
if a.split:
 records=[]
 for j in range(4):
  n=f'ocean-season-{j}.npz';f=d/n;b=f.read_bytes();chunks=[]
  for k,i in enumerate(range(0,len(b),3600000)):
   q=b[i:i+3600000];cn=f'{n}.part{k:03d}';(a.dest/cn).write_bytes(q);chunks.append({'name':cn,'bytes':len(q),'sha256':sha(q)})
  z=np.load(f);records.append({'name':n,'bytes':len(b),'sha256':sha(b),'chunks':chunks,'arrays':{k:{'shape':list(z[k].shape),'dtype':str(z[k].dtype),'decoded_sha256':sha(z[k].tobytes())} for k in z.files}})
 (a.dest/'season-chunk-manifest.json').write_text(json.dumps({'chunk_max_bytes':3600000,'files':records},indent=2)+'\n')
else:
 m=json.loads((d/'season-chunk-manifest.json').read_text())
 for r in m['files']:
  parts=[]
  for c in r['chunks']:
   b=(d/c['name']).read_bytes();assert len(b)==c['bytes'] and sha(b)==c['sha256'] and len(b)<=m['chunk_max_bytes'];parts.append(b)
  b=b''.join(parts);assert len(b)==r['bytes'] and sha(b)==r['sha256'];f=a.dest/r['name']
  if f.exists():assert f.read_bytes()==b
  else:f.write_bytes(b)
  z=np.load(f)
  for k,v in r['arrays'].items():assert list(z[k].shape)==v['shape'] and str(z[k].dtype)==v['dtype'] and sha(z[k].tobytes())==v['decoded_sha256']
 print('Verified and materialized four exact season files')
