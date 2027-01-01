import sys,pathlib,json,subprocess,concurrent.futures
commit=sys.argv[1];root=pathlib.Path(__file__).resolve().parent;path='docs/design/world-physical-climate-qualification-r09'
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/{path}/'
dest=root/'remote-readback';dest.mkdir(exist_ok=True)
def fetch(n):
 q=dest/n;q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--max-time','90',base+n,'-o',str(q)],check=True)
 assert q.read_bytes()==(root/n).read_bytes(),n
 return n
pub=json.load(open(root/'PUBLICATION-MANIFEST.json'));am=json.load(open(root/'ARCHIVE-MANIFEST.json'))
names=[x['path'] for x in am['parts']]+[x['path'] for x in pub['files'] if x['path'].endswith(('.py','.md','.svg','.sh','.txt','.json','.f90'))]+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','restore_archive.py']
assert len(names)==60
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for n in ex.map(fetch,names):print('exact',n,flush=True)
a=subprocess.run([sys.executable,str(dest/'restore_archive.py')],check=True,capture_output=True,text=True);print(a.stdout)
a=subprocess.run([sys.executable,str(dest/'restored'/'audit.py')],check=True,capture_output=True,text=True);print(a.stdout)
out={'fixed_commit':commit,'direct_paths':len(names),'archive_parts':len(am['parts']),'restored_exact_files':len(pub['files']),'archive_sha256':am['archive_sha256'],'readback_audit_checks':18,'result':'EXACT_ALL'}
(root/'FINAL-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
