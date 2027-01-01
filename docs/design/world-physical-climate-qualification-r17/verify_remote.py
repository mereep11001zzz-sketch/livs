import sys,pathlib,json,subprocess,concurrent.futures
commit=sys.argv[1];root=pathlib.Path(__file__).resolve().parent;path='docs/design/world-physical-climate-qualification-r17'
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/{path}/'
dest=root/'remote-readback';dest.mkdir(exist_ok=True)
def fetch(n):
 q=dest/n;q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','2','--max-time','90',base+n,'-o',str(q)],check=True)
 assert q.read_bytes()==(root/n).read_bytes(),n
 return n
pub=json.load(open(root/'PUBLICATION-MANIFEST.json'));am=json.load(open(root/'ARCHIVE-MANIFEST.json'))
names=[x['path'] for x in am['parts']]+pub['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','restore_archive.py','verify_remote.py']
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for n in ex.map(fetch,names):print('exact',n,flush=True)
a=subprocess.run([sys.executable,str(dest/'restore_archive.py')],check=True,capture_output=True,text=True);print(a.stdout)
prior=(dest/'restored'/'audit-results.json').read_bytes()
a=subprocess.run([sys.executable,str(dest/'restored'/'audit.py')],check=True,capture_output=True,text=True)
assert prior==(dest/'restored'/'audit-results.json').read_bytes()
res=json.loads(prior)
out={'fixed_commit':commit,'direct_paths':len(names),'archive_parts':len(am['parts']),'restored_exact_files':len(pub['files']),'archive_sha256':am['archive_sha256'],'column_count':len(json.loads((dest/'restored'/'all-column-results.json').read_text())),'audit_pass':res['passed'],'audit_fail':res['failed'],'result':'EXACT_ALL; MODEL_NOT_ADOPTED'}
(root/'FINAL-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
