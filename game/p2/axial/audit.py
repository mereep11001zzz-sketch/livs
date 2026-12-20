"""Compare runs by identity, with the skin and topology as the control."""
from pathlib import Path
import json,csv,hashlib,sys
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parent
def table(name):
 rows=list(csv.DictReader((root/(name+'.csv')).open()))
 assert len(rows)==212
 index={row['sample']:row for row in rows}
 assert len(index)==len(rows)
 for tag in ['M0','M1','F0','F1']:
  group=[row for row in rows if row['rig']==tag]
  assert len(group)==53
  assert {int(row['profile']) for row in group}==set(range(21))
  for i in [0,18,19,20]:assert {int(r['step']) for r in group if r['profile']==str(i)}==set(range(9))
 print(name,'captures',len(rows),'target overlaps',sum(int(row['hits'])!=0 for row in rows),'outside probes',sum(int(row['outside']) for row in rows),'head affected',sum(int(row['head'])>0 for row in rows))
 return index
prev,first,last=[table(k) for k in ['baseline','first','revised']]
assert set(prev)==set(first)==set(last)
for key,row in last.items():
 for name in ['rig','profile','step','skin_sha256','head','other']:
  assert prev[key][name]==first[key][name]==row[name],(key,name)
 assert int(prev[key]['hits'])>0
 assert int(row['head'])>0 and int(row['other'])==0
assert sum(int(row['hits'])>0 for row in first.values())==11
for key,row in last.items():
 if int(row['hits']) or int(row['outside']):print('outstanding',key,row['parts'])
rows=[json.loads(s) for s in (root/'models.jsonl').read_bytes().splitlines()]
assert len(rows)==len(last)==len({r['stem'] for r in rows})
for r in rows:
 q=last[r['stem']]
 assert q['sample_sha256']==r['digest'] and q['profile']==str(r['profile']) and q['step']==str(r['step'])
assert (root/'before.png').read_bytes()==(root/'after.png').read_bytes()==(root.parent/'evidence/before.png').read_bytes()
assert not any(int(r['hits']) or int(r['outside']) for r in last.values())
print('PASS matching skin vertices, triangles and independent head control')
gap=list(csv.DictReader((root/'gap.csv').open()))
assert [r['sample'] for r in gap]==list(last)
for s in 'MF':
 group=[float(r['gap_mm']) for r in gap if r['sample'][0]==s]
 print('OPEN',s,'atlas to skull vertex samples (mm)',min(group),max(group))
for line in (root/'files.sha256').read_text().splitlines():
 sha,filename=line.split('  ',1)
 assert hashlib.sha256((root/filename).read_bytes()).hexdigest()==sha,filename
print('PASS candidate and source checksums')
