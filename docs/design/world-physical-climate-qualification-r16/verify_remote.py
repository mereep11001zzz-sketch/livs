import sys,pathlib,json,subprocess,concurrent.futures,hashlib,shutil
commit=sys.argv[1];root=pathlib.Path(__file__).resolve().parent;path='docs/design/world-physical-climate-qualification-r16'
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/{path}/'
dest=root/'remote-readback';dest.mkdir(exist_ok=True)
def fetch(n):
 q=dest/n;q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','2','--max-time','90',base+n,'-o',str(q)],check=True)
 assert q.read_bytes()==(root/n).read_bytes(),n
 return n
pub=json.load(open(root/'PUBLICATION-MANIFEST.json'));am=json.load(open(root/'ARCHIVE-MANIFEST.json'));cm=json.load(open(root/'checkpoint56'/'CHECKPOINT-MANIFEST.json'))
names=[x['path'] for x in am['parts']]+pub['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','restore_archive.py','verify_remote.py']
cn=['checkpoint56/'+x['path'] for x in cm['parts']]+['checkpoint56/CHECKPOINT-MANIFEST.json','checkpoint56/restore.py','checkpoint56/README.md']
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for n in ex.map(fetch,names+cn):print('exact',n,flush=True)
subprocess.run([sys.executable,str(dest/'restore_archive.py')],check=True)
subprocess.run([sys.executable,str(dest/'checkpoint56'/'restore.py')],check=True)
work=dest/'restored';ck=dest/'checkpoint56'/'restored'
for f in cm['files']:
 n=f['path']
 if n.split('/')[0] in ('column-parts','joint-parts','collision-free-parts'):
  q=work/n;q.parent.mkdir(parents=True,exist_ok=True)
  if q.exists():assert q.read_bytes()==(ck/n).read_bytes()
  else:shutil.copyfile(ck/n,q)
prior=(work/'all-column-results.json').read_bytes()
audit=(work/'audit-results.json').read_bytes()
subprocess.run([sys.executable,'finalize.py'],cwd=work,check=True)
assert prior==(work/'all-column-results.json').read_bytes()
h=hashlib.sha256((work/'all-column-profiles.npz').read_bytes()).hexdigest()
assert h==pub['combined_profile_sha256'],(h,pub['combined_profile_sha256'])
subprocess.run([sys.executable,'audit.py'],cwd=work,check=True)
assert audit==(work/'audit-results.json').read_bytes()
res=json.loads(audit)
out={'fixed_commit':commit,'checkpoint_commit':pub['checkpoint_commit'],'completion_paths':len(names),'checkpoint_paths':len(cn),'completion_parts':len(am['parts']),'checkpoint_parts':len(cm['parts']),'restored_completion_originals':len(pub['files']),'restored_checkpoint_originals':len(cm['files']),'archive_sha256':am['archive_sha256'],'checkpoint_archive_sha256':cm['archive_sha256'],'combined_profile_sha256':h,'column_count':len(json.loads(prior)),'audit_pass':res['passed'],'audit_fail':res['failed'],'result':'EXACT_ALL_66; MODEL_NOT_ADOPTED'}
(root/'FINAL-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
