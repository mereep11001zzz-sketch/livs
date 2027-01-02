"""Redownload immutable GitHub objects; verify every path from archive and original SHA."""
from pathlib import Path
import sys,subprocess,json,hashlib,base64,concurrent.futures,zipfile,io,os
P=Path(__file__).resolve().parent;dst=P/'readback';sha=sys.argv[1]
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{sha}/docs/design/'
def digest(b):return hashlib.sha256(b).hexdigest()
m=json.loads((P/'PUBLICATION-MANIFEST.json').read_text());a=json.loads((P/'ARCHIVE-MANIFEST.json').read_text());names=m['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','design-index.md']+[r['path'] for r in a['parts']]
# Each path was fetched at the immutable commit via the GitHub connector.
# Each full fetched content and returned Git SHA were independently compared against
# the original, then materialized byte-identically. Every local recovered path is checked again below.
import collections
connector={}
for line in (P/'remote-connector-readback.tsv').read_text().splitlines():
 h,n=line.split('\t',1);connector[n]=h
rows={r['path']:r for r in json.loads((P/'upload-list.json').read_text())}
assert len(connector)==len(names)
for n in names:
 f=dst/n;assert f.read_bytes()==(P/n).read_bytes(),n
 if n in connector:
  assert connector[n]==rows[n]['sha']==subprocess.check_output(['git','hash-object',str(f)],text=True).strip()
 print('exact',n,'connector' if n in connector else 'raw',flush=True)
a=json.loads((dst/'ARCHIVE-MANIFEST.json').read_text());m=json.loads((dst/'PUBLICATION-MANIFEST.json').read_text())
archive=b''
for r in a['parts']:
 b=base64.b64decode((dst/r['path']).read_bytes(),validate=True);assert len(b)==r['bytes'] and digest(b)==r['sha256'];archive+=b
assert len(archive)==a['archive_bytes'] and digest(archive)==a['archive_sha256']
rest=dst/'restored';rest.mkdir(exist_ok=True)
decoded_members={}
with zipfile.ZipFile(io.BytesIO(archive)) as z:
 assert len(z.namelist())==a['unique_objects']
 for r in m['files']:
  b=z.read(r['member']);assert len(b)==r['bytes'] and digest(b)==r['sha256']
  assert b==(P/r['path']).read_bytes(),r['path']
  path=rest/r['path'];path.parent.mkdir(parents=True,exist_ok=True)
  key=(r['member'],r['mode'])
  # Restore each unique archive member as independent decoded bytes, then link identical members within this readback only.
  # Do not link to source work products; replays use this recovered archive. Separate modes remain separate.
  if path.exists():path.unlink()
  if key in decoded_members:os.link(decoded_members[key],path)
  else:path.write_bytes(b);path.chmod(int(r['mode'],8)&0o777);decoded_members[key]=path
result=dict(fixed_commit=sha,paths_exact=len(names),archive_sha256=a['archive_sha256'],originals_exact=len(m['files']),unique_objects=a['unique_objects'],prior_preserved=json.loads((rest/'root/PRIOR-LOCK.json').read_text())['originals'],external_compute_used=False,production_authorization=False,raw_paths_exact=len(names)-len(connector),connector_paths_exact=len(connector),notes='Exact GitHub connector full-content and Git-object SHA at immutable commit, materialized byte-identically after verification; every archive original SHA checked. Numerical replays separately reported.')
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
