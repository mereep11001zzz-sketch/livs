import pathlib,subprocess,sys,json,concurrent.futures,hashlib,base64,zipfile,io,os
P=pathlib.Path('.').resolve(); dst=P/'readback';dst.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
commit=sys.argv[1]; prior=pathlib.Path(sys.argv[2]).resolve()
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-parallel-readiness-r02/'
pub=json.load(open('PUBLICATION-MANIFEST.json'));m=json.load(open('ARCHIVE-MANIFEST.json'))
names=sorted(set(pub['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']+[x['path'] for x in m['parts']]))
def fetch(n):
 q=dst/n;q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','4',base+n,'-o',str(q)],check=True);assert q.read_bytes()==(P/n).read_bytes(),n
 return n
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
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
link=dst/'parallel-r01'
if not link.exists():link.symlink_to(prior,target_is_directory=True)
assert link.resolve()==prior
old=json.loads((prior/'readback/PUBLICATION-MANIFEST.json').read_text())
for x in old['files']:
 assert sha((prior/'readback/restored'/x['path']).read_bytes())==x['sha256'],x['path']
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLCONFIGDIR='/tmp/livs-r02-replay')
def run(dir,*args):
 subprocess.run([sys.executable,*args],cwd=rest/dir,check=True,env=env)
replayed=[]
def checks(paths):
 for path in paths:
  assert (P/path).read_bytes()==(rest/path).read_bytes(),path
  replayed.append(path)
run('climate','run.py');run('climate','run_refined.py');run('climate','audit_geometry.py')
checks(['climate/'+x for x in ['RESULTS.json','REFINED-RESULTS.json','GEOMETRY-CONTROLS.json']])
run('supply','recheck.py')
checks(['supply/'+l.split()[-1] for l in (P/'supply/replay-before.sha256').read_text().splitlines() if l.strip()])
run('representative','evaluate.py','1','uniform-results.json');run('representative','evaluate.py','.65','results.json')
for s in ['bridge.py','interactions.py','export_proxy.py','verify.py']:run('representative',s)
checks(['representative/'+x for x in ['uniform-results.json','results.json','bridge-results.json','simultaneous-results.json','proxy-asset-input.json','verification.json']])
run('contract','verify.py');checks(['contract/'+x for x in ['RESULTS.json','TESTS.json','COVERAGE.json']])
for s in ['clock_bridge.py','remap_bridge.py','refine_remap.py','coupling_boundary.py','join_wave.py','gap_update.py']:run('root',s)
checks(['root/'+x for x in ['CLOCK-SUMMARY.json','CLOCK-CHECKS.json','TIME-PLAN-BUDGETS.json','REMAP-RESULTS.json','REMAP-REFINED.json','remap-level2-q4.npz','remap-level3-q4.npz','remap-level4-q8.npz','COUPLING-BOUNDARY.json','R02-CROSS-TRACK-JOIN.json','GAP-EVIDENCE-UPDATE.json']])
receipt=dict(fixed_commit=commit,archive_parts=len(m['parts']),archive_sha256=m['archive_sha256'],retrieved_paths=len(names),originals=len(pub['files']),prior_originals=len(old['files']),replayed_exact=len(replayed),replayed_files=replayed,new_gap_closed=0,new_skill_recognized=0,production_authorization=False,actual_supply=False,actual_product=False,result='EXACT ARCHIVE; CORE AUDIT REPLAY EXACT; DESIGN ONLY')
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
