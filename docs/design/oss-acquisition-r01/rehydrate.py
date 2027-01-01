"""Reacquire exactly selected code/text at fixed source revisions. No external compute.
Obtain SOURCE-LOCK.json and SELECTIONS.json.gz from the published receipt (or decode the split chunks).
Never runs external repository code; no overwrite of existing checkout.
"""
import argparse,pathlib,json,gzip,hashlib,subprocess,os,re,concurrent.futures
P=pathlib.Path(__file__).resolve().parent
L=json.loads((P/'SOURCE-LOCK.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def cmd(a,**k):
 return subprocess.run(a,check=True,capture_output=True,**k).stdout
def git(p,*a,input=None,timeout=180):
 return cmd(['git','-c','core.hooksPath=/dev/null','-c','core.autocrlf=false','-C',str(p),*a],input=input,timeout=timeout,env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_LFS_SKIP_SMUDGE='1'))
def selection():
 f=P/'SELECTIONS.json.gz'
 if f.exists():b=f.read_bytes()
 else:
  import base64
  m=json.loads((P/'SELECTIONS-ARCHIVE.json').read_text());b=b''.join(base64.b64decode((P/x['path']).read_bytes(),validate=True) for x in m['parts'])
  assert sha(b)==m['sha256']
 return json.loads(gzip.decompress(b))
def acquire(r,sel,d):
 n=r['repo'];out=d/n.replace('/','__')
 if out.exists():raise RuntimeError('refuse existing '+str(out))
 out.mkdir()
 if r['state']=='SOURCE_SDIST_ACQUIRED':
  f=out/pathlib.Path(r['archive_path']).name
  cmd(['curl','-fsSL','--max-time','180',r['source_url'],'-o',str(f)])
  assert sha(f.read_bytes())==r['archive_sha256'];return n,'source archive exact',r['archive_bytes']
 git(out,'init','--quiet');git(out,'remote','add','origin','https://github.com/'+n+'.git')
 git(out,'config','remote.origin.promisor','true');git(out,'config','remote.origin.partialclonefilter','blob:none')
 git(out,'fetch','--filter=blob:none','--depth=1','origin',r['source_commit']);git(out,'update-ref','HEAD','FETCH_HEAD')
 assert git(out,'rev-parse','HEAD').decode().strip()==r['source_commit']
 paths=sel[n];spec=('\n'.join('/'+re.sub(r'([\\\[\]\*\? #!])',r'\\\1',p) for p in paths)+'\n').encode()
 git(out,'sparse-checkout','set','--no-cone','--stdin',input=spec);git(out,'checkout','--detach',r['source_commit'])
 tree={}
 for rec in git(out,'ls-tree','-r','-z','HEAD').split(b'\0'):
  if rec:
   meta,path=rec.split(b'\t',1);mode,typ,oid=meta.decode().split();tree[path.decode()]=oid
 records=[]
 for p in paths:
  b=(out/p).read_bytes()
  oid=lambda a:hashlib.sha1(f'blob {len(a)}\0'.encode()+a).hexdigest()
  if oid(b)!=tree[p]:b=b.replace(b'\r\n',b'\n')
  assert oid(b)==tree[p],p
  records.append((p,len(b),tree[p],sha(b)))
 canon=''.join('\t'.join(map(str,q))+'\n' for q in records).encode();assert sha(canon)==r['source_manifest_sha256'],n
 for lic in r.get('license_files',[]):assert sha(git(out,'show',f"HEAD:{lic['path']}"))==lic['sha256']
 return n,'exact',len(records)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',action='append',required=True,help='canonical owner/repo, or ALL');p.add_argument('--destination',required=True);p.add_argument('--workers',type=int,default=3);a=p.parse_args()
 dst=pathlib.Path(a.destination);dst.mkdir(parents=True,exist_ok=True);sel=selection()
 chosen=[r for r in L['rows'] if 'ALL' in a.repo or r['repo'] in a.repo]
 assert chosen
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
  for x in ex.map(lambda r:acquire(r,sel,dst),chosen):print(*x,flush=True)
