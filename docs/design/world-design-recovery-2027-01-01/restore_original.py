"""Reconstruct one oversized original from its .parts/rejoin.json and verify exact SHA256."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('parts',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
m=json.loads((a.parts/'rejoin.json').read_text());out=a.output
if out.exists():raise SystemExit(f'refusing overwrite: {out}')
whole=hashlib.sha256();n=0
with out.open('xb') as w:
 for s in m['parts']:
  f=a.parts/s['name'];h=hashlib.sha256(); size=0
  with f.open('rb') as r:
   for b in iter(lambda:r.read(1024*1024),b''):
    h.update(b);whole.update(b);w.write(b);size+=len(b);n+=len(b)
  assert size==s['bytes'] and h.hexdigest()==s['sha256'],s['name']
assert n==m['bytes'] and whole.hexdigest()==m['sha256']
print(f'Verified {n} bytes SHA256 {whole.hexdigest()}')
