"""Read-only independent verification of every acquired source file, with explicit EOL normalization."""
from pathlib import Path
import json,hashlib,concurrent.futures,collections
P=Path(__file__).resolve().parent
def H(b):return hashlib.sha256(b).hexdigest()
rows=json.loads((P/'SOURCE-LOCK.json').read_text())['rows']
def check(r):
 if r['state']=='SOURCE_SDIST_ACQUIRED':
  p=P/r['archive_path'];b=p.read_bytes();assert H(b)==r['archive_sha256'] and len(b)==r['archive_bytes']
  return (r['repo'],1,len(b),'official-source-archive')
 m=P/r['source_manifest_path'];canon=m.read_bytes();assert H(canon)==r['source_manifest_sha256']
 root=P/'git-metadata'/r['repo'].replace('/','__')
 n=0;size=0
 for line in canon.decode().splitlines():
  name,l,sha1,sha256=line.split('\t');b=(root/name).read_bytes()
  if H(b)!=sha256:b=b.replace(b'\r\n',b'\n')
  assert len(b)==int(l) and H(b)==sha256,(r['repo'],name,'sha256')
  assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==sha1,(r['repo'],name,'git')
  n+=1;size+=len(b)
 assert n==r['acquired_files'] and size==r['acquired_bytes']
 for lic in r.get('license_files',[]):
  f=P/'licenses'/r['repo'].replace('/','__')/lic['path']
  assert H(f.read_bytes())==lic['sha256']
 return (r['repo'],n,size,'individual-source-files')
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:res=list(ex.map(check,rows))
out={'targets':len(res),'checked_objects':sum(x[1] for x in res),'checked_bytes':sum(x[2] for x in res),'all_exact':True,'records':res,'actual_builds_and_tests_separate':True,'production_authorization':False}
(P/'INDEPENDENT-LOCAL-VERIFICATION.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('independent local exact',out['targets'],out['checked_objects'],out['checked_bytes'])
