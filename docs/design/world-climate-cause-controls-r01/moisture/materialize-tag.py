#!/usr/bin/env python3
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=Path(__file__).parent);p.add_argument('--npz',type=Path,required=True);p.add_argument('--split',action='store_true');a=p.parse_args();d=a.data
def sha(b):return hashlib.sha256(b).hexdigest()
if a.split:
 b=a.npz.read_bytes();z=np.load(a.npz)['marine_precip'];chunks=[]
 for k,i in enumerate(range(0,len(b),3600000)):
  q=b[i:i+3600000];n=f'marine-source-tag.npz.part{k:03d}';(d/n).write_bytes(q);chunks.append({'name':n,'bytes':len(q),'sha256':sha(q)})
 rec={'file':'marine-source-tag.npz','bytes':len(b),'sha256':sha(b),'max_chunk_bytes':3600000,'chunks':chunks,'marine_precip':{'shape':list(z.shape),'dtype':str(z.dtype),'decoded_sha256':sha(z.tobytes())}}
 (d/'tag-chunk-manifest.json').write_text(json.dumps(rec,indent=2)+'\n')
else:
 r=json.loads((d/'tag-chunk-manifest.json').read_text());parts=[]
 for c in r['chunks']:
  v=(d/c['name']).read_bytes();assert len(v)==c['bytes'] and sha(v)==c['sha256'] and len(v)<=r['max_chunk_bytes'];parts.append(v)
 b=b''.join(parts);assert len(b)==r['bytes'] and sha(b)==r['sha256']
 if a.npz.exists():assert a.npz.read_bytes()==b
 else:a.npz.parent.mkdir(exist_ok=True,parents=True);a.npz.write_bytes(b)
 z=np.load(a.npz)['marine_precip'];v=r['marine_precip'];assert list(z.shape)==v['shape'] and str(z.dtype)==v['dtype'] and sha(z.tobytes())==v['decoded_sha256']
 print('verified exact marine-source-tag array')
