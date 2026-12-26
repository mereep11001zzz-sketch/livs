#!/usr/bin/env python3
"""Reassemble exact saved W109 preferred-L arrays from verified raw chunks; never overwrite conflicting files."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();base=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
M=json.loads((base/'binary-manifest.json').read_text());a.output.mkdir(parents=True,exist_ok=True)
for r in M['records']:
 parts=[]
 for q in r['parts']:
  b=(base/q['path']).read_bytes();assert len(b)==q['bytes'] and sha(b)==q['sha256'];parts.append(b)
 data=b''.join(parts);assert len(data)==r['bytes'] and sha(data)==r['sha256']
 dest=a.output/r['filename']
 if dest.exists():assert dest.read_bytes()==data,'conflicting existing file'
 else:dest.write_bytes(data)
 with np.load(dest) as z:
  for k,v in r['arrays'].items():
   assert list(z[k].shape)==v['shape'] and str(z[k].dtype)==v['dtype'] and sha(z[k].tobytes())==v['decoded_sha256']
 print(dest.name,len(data),r['sha256'])

