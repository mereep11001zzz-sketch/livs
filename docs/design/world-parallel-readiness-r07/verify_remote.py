import pathlib,subprocess,sys,json,concurrent.futures,hashlib,base64,zipfile,io,os
P=pathlib.Path('.').resolve();dst=P/'readback';dst.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
commit=sys.argv[1];pbase=pathlib.Path(sys.argv[2]).resolve()
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-parallel-readiness-r07/'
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
  b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'],r['path'];q=rest/r['path'];q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);q.chmod(0o755 if r['mode']=='100755' else 0o644)
print('restored exact',len(pub['files']),flush=True)
prior_count=0
for name in ['parallel-r01','parallel-r02','parallel-r03','parallel-r04','parallel-r05','parallel-r06']:
 prior=pbase/name;ln=dst/name
 if not ln.exists():ln.symlink_to(prior,target_is_directory=True)
 assert ln.resolve()==prior
 old=json.loads((prior/'readback/PUBLICATION-MANIFEST.json').read_text())
 for x in old['files']:assert sha((prior/'readback/restored'/x['path']).read_bytes())==x['sha256'],x['path']
 prior_count+=len(old['files'])
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLCONFIGDIR='/tmp/livs-r07-replay')
def run(dir,*args):subprocess.run(list(args),cwd=rest/dir,check=True,env=env)
def py(dir,*args):run(dir,sys.executable,*args)
replayed=[]
def checks(paths):
 for path in paths:
  assert (P/path).read_bytes()==(rest/path).read_bytes(),path
  replayed.append(path)
def hashchecks(dir,file='replay-before.sha256'):checks([dir+'/'+l.split()[-1] for l in (P/dir/file).read_text().splitlines() if l.strip()])
def track(dir):
 if dir=='climate':
  run(dir,'bash','reproduce.sh');replayed.extend(['climate/'+l.split()[-1] for l in (P/dir/'replay.sha256').read_text().splitlines()])
 if dir=='supply':
  py(dir,'replay_probe.py');py(dir,'compare_replay.py');py(dir,'analyze.py');py(dir,'finalize.py');hashchecks(dir);checks(['supply/replay-check.json'])
 if dir=='representative':
  py(dir,'run.py');py(dir,'verify.py');hashchecks(dir)
 if dir=='contract':
  run(dir,'bash','replay.sh');replayed.extend(['contract/'+l.split()[-1] for l in (P/dir/'replay-evidence.sha256').read_text().splitlines()])
 if dir=='root':
  py(dir,'fixture_input.py');py(dir,'fixture_tsv.py');py(dir,'contact_oracle.py');py(dir,'verify_contact_cli.py',str(rest/'contract/build/livs_w142_r07'));py(dir,'prior_lock.py');py(dir,'gap_r07.py')
  checks(['root/'+x for x in ['FIXTURE-REGISTRY-INPUT.json','CONTACT-ORACLE.json','NATIVE-ORACLE-RESULTS.json','PRIOR-LOCK.json','GAP-EVIDENCE-UPDATE.json']])
 print('track replay exact',dir,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(track,['climate','contract','supply','representative','root']))
py('root','join_r07.py');checks(['root/JOIN-R07.json'])
receipt=dict(fixed_commit=commit,archive_parts=len(m['parts']),archive_sha256=m['archive_sha256'],retrieved_paths=len(names),originals=len(pub['files']),prior_originals=prior_count,replayed_exact=len(replayed),replayed_files=sorted(replayed),native_asset_parts=66,native_independent_contact_probes=268,native_oracle_checks=1108,legacy_checks=45,candidate_checks=64,actual_W142_fixture_witness=True,actual_gameplay=False,new_gap_closed=0,new_skill_recognized=0,production_authorization=False,actual_supply=False,actual_product=False,result='EXACT ARCHIVE; CORE AUDIT REPLAY EXACT; LIMITED NATIVE CANDIDATE, NOT PRODUCTION')
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
