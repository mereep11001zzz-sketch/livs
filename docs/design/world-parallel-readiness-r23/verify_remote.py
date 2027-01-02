"""Redownload immutable GitHub objects; verify every path from archive and original SHA."""
from pathlib import Path
import sys,subprocess,json,hashlib,base64,concurrent.futures,zipfile,io
P=Path(__file__).resolve().parent;dst=P/'readback';sha=sys.argv[1]
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{sha}/docs/design/'
def digest(b):return hashlib.sha256(b).hexdigest()
m=json.loads((P/'PUBLICATION-MANIFEST.json').read_text());a=json.loads((P/'ARCHIVE-MANIFEST.json').read_text());names=m['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','design-index.md']+[r['path'] for r in a['parts']]
def get(n):
 f=dst/n;f.parent.mkdir(parents=True,exist_ok=True);url=base+('README.md' if n=='design-index.md' else 'world-parallel-readiness-r23/'+n)
 subprocess.run(['curl','-fLsS','--retry','3','--max-time','35',url,'-o',str(f)],check=True)
 assert f.read_bytes()==(P/n).read_bytes(),n
 return n
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for n in ex.map(get,names):print('exact',n,flush=True)
a=json.loads((dst/'ARCHIVE-MANIFEST.json').read_text());m=json.loads((dst/'PUBLICATION-MANIFEST.json').read_text())
archive=b''
for r in a['parts']:
 b=base64.b64decode((dst/r['path']).read_bytes(),validate=True);assert len(b)==r['bytes'] and digest(b)==r['sha256'];archive+=b
assert len(archive)==a['archive_bytes'] and digest(archive)==a['archive_sha256']
rest=dst/'restored';rest.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(archive)) as z:
 assert len(z.namelist())==a['unique_objects']
 for r in m['files']:
  b=z.read(r['member']);assert len(b)==r['bytes'] and digest(b)==r['sha256']
  assert b==(P/r['path']).read_bytes(),r['path']
  path=rest/r['path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b);path.chmod(int(r['mode'],8)&0o777)
result=dict(fixed_commit=sha,paths_exact=len(names),archive_sha256=a['archive_sha256'],originals_exact=len(m['files']),unique_objects=a['unique_objects'],prior_preserved=json.loads((rest/'root/PRIOR-LOCK.json').read_text())['originals'],external_compute_used=False,production_authorization=False,notes='Exact independent remote archive reconstruction; numerical replays separately reported.')
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
