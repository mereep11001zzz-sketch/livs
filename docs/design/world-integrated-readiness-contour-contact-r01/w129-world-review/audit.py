from pathlib import Path
import hashlib,json,csv
p=Path(__file__).resolve().parent
rows=[]
for line in (p/'top-index.txt').read_text().splitlines():
 sha,loc=line.split(' ',1)
 f=p/'source'/loc.replace('docs/design/','').replace('/','__')
 b=f.read_bytes(); got=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert got==sha,(loc,sha,got)
 rows.append(dict(path=loc,blob_sha=sha,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
valid={r['path'].replace('docs/design/','') for r in rows}
with (p/'evidence.tsv').open() as f:
 for row in csv.reader(f,delimiter='\t'):
  if row[0]=='領域':continue
  assert row[1] in valid,row
assert len(rows)==75
(p/'audit.json').write_text(json.dumps(dict(fixed_commit='fcc789d907b7567f2ddb45f979fb95877c449a72',scope='73 entry pages and 2 brand detail blobs exact; no execution, no claim all source data or images read',matched=len(rows),rows=rows),indent=2)+'\n')
print('75 blobs verified; evidence references present')
