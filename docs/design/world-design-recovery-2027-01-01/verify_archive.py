"""Check all original/extracted archive records, also rejoined oversized original SHA without writing output."""
import csv,hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parent
def hfile(p):
 h=hashlib.sha256();n=0
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b);n+=len(b)
 return n,h.hexdigest()
bad=[];num=0
for x in csv.DictReader((P/'MANIFEST.tsv').open(encoding='utf-8'),delimiter='\t'):
 num+=1;p=P/x['repository_path']
 try:
  if x['storage']=='split_exact':
   m=json.loads((p/'rejoin.json').read_text());h=hashlib.sha256();n=0
   for s in m['parts']:
    f=p/s['name'];a,b=hfile(f);assert a==s['bytes'] and b==s['sha256']
    with f.open('rb') as r:
     for chunk in iter(lambda:r.read(1024*1024),b''):h.update(chunk);n+=len(chunk)
   a,b=n,h.hexdigest()
  else:a,b=hfile(p)
  if a!=int(x['bytes']) or b!=x['sha256']:bad.append(x['repository_path'])
 except Exception as e:bad.append(f"{x['repository_path']}: {e}")
print(f'{num-len(bad)}/{num} verified; mismatches {len(bad)}')
for p in bad:print(p)
raise SystemExit(1 if bad else 0)
