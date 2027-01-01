import pathlib,subprocess,sys,json,concurrent.futures,hashlib,base64,zipfile,io,os
P=pathlib.Path('.').resolve();dst=P/'readback';dst.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
commit=sys.argv[1];pbase=pathlib.Path(sys.argv[2]).resolve()
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-parallel-readiness-r05/'
pub=json.load(open('PUBLICATION-MANIFEST.json'));m=json.load(open('ARCHIVE-MANIFEST.json'))
names=sorted(set(pub['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']+[x['path'] for x in m['parts']]))
def fetch(n):
 q=dst/n;q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','4',base+n,'-o',str(q)],check=True);assert q.read_bytes()==(P/n).read_bytes(),n
 return n
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
 for n in ex.map(fetch,names):print('exact',n,flush=True)
data=b''
for r in m['parts']:
 b=base64.b64decode((dst/r['path']).read_bytes(),validate=True);assert len(b)==r['bytes'] and sha(b)==r['sha256'];data+=b
assert sha(data)==m['archive_sha256']
rest=dst/'restored';rest.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as z:
 assert sorted(z.namelist())==sorted(r['path'] for r in pub['files'])
 for r in pub['files']:
  b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'],r['path'];q=rest/r['path'];q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
print('restored exact',len(pub['files']),flush=True)
prior_count=0
for name in ['parallel-r01','parallel-r02','parallel-r03','parallel-r04']:
 prior=pbase/name;ln=dst/name
 if not ln.exists():ln.symlink_to(prior,target_is_directory=True)
 assert ln.resolve()==prior
 old=json.loads((prior/'readback/PUBLICATION-MANIFEST.json').read_text())
 for x in old['files']:assert sha((prior/'readback/restored'/x['path']).read_bytes())==x['sha256'],x['path']
 prior_count+=len(old['files'])
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLCONFIGDIR='/tmp/livs-r05-replay',LIVS_BLEND_DEST=str(dst/'replay-blend'))
def run(dir,*args):subprocess.run(list(args),cwd=rest/dir,check=True,env=env)
def py(dir,*args):run(dir,sys.executable,*args)
replayed=[]
def checks(paths):
 for path in paths:
  assert (P/path).read_bytes()==(rest/path).read_bytes(),path
  replayed.append(path)
def hashchecks(dir,file='replay-before.sha256'):checks([dir+'/'+l.split()[-1] for l in (P/dir/file).read_text().splitlines() if l.strip()])
def track(dir):
 if dir=='climate':run(dir,'bash','reproduce.sh')
 if dir=='supply':py(dir,'run.py')
 if dir=='representative':
  for s in ['run.py','input_contract.py','verify.py']:py(dir,s)
 if dir=='contract':py(dir,'verify.py')
 hashchecks(dir);print('track replay exact',dir,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(track,['climate','contract','supply','representative']))
# Independent frozen .blend readback, separately export/reimport without overwriting published blend originals.
run('root','blender','-b','-t','2','--python','blender_readback.py')
py('root','scene_export.py')
run('root','blender','-b','-t','2','--python','blender_import.py')
hashchecks('root','root-replay-before.sha256')
for s in ['prior_lock.py','join_r05.py','gap_r05.py']:py('root',s)
checks(['root/'+x for x in ['PRIOR-LOCK.json','JOIN-R05.json','GAP-EVIDENCE-UPDATE.json']])
receipt=dict(fixed_commit=commit,archive_parts=len(m['parts']),archive_sha256=m['archive_sha256'],retrieved_paths=len(names),originals=len(pub['files']),prior_originals=prior_count,external_originals_verified=0,replayed_exact=len(replayed),replayed_files=sorted(replayed),blender_frozen_readback_parts=66,blender_replay_binary_comparison=False,blender_import_measurements_exact=True,new_gap_closed=0,new_skill_recognized=0,production_authorization=False,actual_supply=False,actual_product=False,result='EXACT ARCHIVE; CORE AUDIT REPLAY EXACT; DESIGN ONLY')
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
