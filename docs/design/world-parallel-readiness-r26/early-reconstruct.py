"""Restore the already fully read-back archive to start independent replays while direct files finish."""
from pathlib import Path
import hashlib,json,base64,zipfile,io,os
P=Path(__file__).resolve().parent;R=P/'readback';H=lambda b:hashlib.sha256(b).hexdigest()
j={n:h for h,n in (P/'remote-connector-readback.tsv').read_text().splitlines() for h,n in [h.split('\t',1)]} if False else dict(reversed(l.split('\t',1))for l in (P/'remote-connector-readback.tsv').read_text().splitlines())
assert 'PUBLICATION-MANIFEST.json'in j and 'ARCHIVE-MANIFEST.json'in j
a=json.loads((R/'ARCHIVE-MANIFEST.json').read_text());m=json.loads((R/'PUBLICATION-MANIFEST.json').read_text())
archive=b''.join(base64.b64decode((R/x['path']).read_bytes(),validate=True) for x in a['parts'] if x['path']in j)
assert len(archive)==a['archive_bytes'] and H(archive)==a['archive_sha256']
rest=R/'restored';rest.mkdir(exist_ok=True);seen={}
with zipfile.ZipFile(io.BytesIO(archive)) as z:
 assert len(z.namelist())==a['unique_objects']
 for r in m['files']:
  b=z.read(r['member']);assert H(b)==r['sha256'] and len(b)==r['bytes'] and b==(P/r['path']).read_bytes(),r['path']
  p=rest/r['path'];p.parent.mkdir(parents=True,exist_ok=True)
  key=r['member'],r['mode']
  assert not p.exists(),str(p)
  if key in seen:os.link(seen[key],p)
  else:p.write_bytes(b);p.chmod(int(r['mode'],8)&0o777);seen[key]=p
print('All archive originals restored from actual remote bytes',len(m['files']),len(seen),H(archive))
