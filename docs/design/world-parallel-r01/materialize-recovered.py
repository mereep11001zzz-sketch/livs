#!/usr/bin/env python3
"""Reassemble exact recovered candidate NPZs. No network, no overwrites of mismatched files."""
from pathlib import Path
import hashlib,json,tempfile,os,argparse
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('--check-only',action='store_true');a=p.parse_args()
root=a.checkout.resolve();manifest=root/'docs/design/world-parallel-r01/recovery-chunks-manifest.json'
obj=json.loads(manifest.read_text())
assert obj['format']=='LIVS-lossless-parts-v1'
def safe(rel):
 q=(root/rel).resolve()
 if not q.is_relative_to(root):raise ValueError('outside checkout')
 return q
def sha(data):return hashlib.sha256(data).hexdigest()
for row in obj['records']:
 out=safe(row['original_path'])
 if out.exists():
  old=out.read_bytes()
  if len(old)!=row['bytes'] or sha(old)!=row['sha256']:raise ValueError('existing different file: '+str(out))
  print('existing verified',row['original_path']);continue
 h=hashlib.sha256();length=0;data=[]
 for part in row['parts']:
  b=safe(part['path']).read_bytes()
  if len(b)!=part['bytes'] or sha(b)!=part['sha256']:raise ValueError('bad part '+part['path'])
  h.update(b);length+=len(b);data.append(b)
 if length!=row['bytes'] or h.hexdigest()!=row['sha256']:raise ValueError('assembled mismatch')
 if not a.check_only:
  out.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as f:
   for b in data:f.write(b)
   tmp=Path(f.name)
  if out.exists():tmp.unlink();raise ValueError('target appeared; no overwrite')
  os.link(tmp,out);tmp.unlink()
 print('verified',row['original_path'],length,h.hexdigest())
