import pathlib,subprocess,sys,json,concurrent.futures,hashlib
p=pathlib.Path('.');dst=p/'readback';dst.mkdir(exist_ok=True)
commit=sys.argv[1];base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-physical-climate-qualification-r20/'
def fetch(n):
 q=dst/n;q.parent.mkdir(parents=True,exist_ok=True);subprocess.run(['curl','-fLsS','--retry','3',base+n,'-o',str(q)],check=True);assert q.read_bytes()==(p/n).read_bytes(),n;return n
pub=json.load(open('PUBLICATION-MANIFEST.json'));am=json.load(open('ARCHIVE-MANIFEST.json'))
names=[x['path'] for x in am['parts']]+pub['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for n in ex.map(fetch,names):print('exact',n,flush=True)
subprocess.run([sys.executable,str(dst/'restore_archive.py')],check=True)
r=dst/'restored';prior=(r/'audit-results.json').read_bytes();subprocess.run([sys.executable,'audit_r20.py'],cwd=r,check=True);assert prior==(r/'audit-results.json').read_bytes()
a=json.loads(prior);out=dict(fixed_commit=commit,paths=len(names),archive_parts=len(am['parts']),archive_sha256=am['archive_sha256'],originals=len(pub['files']),local_cases=a['local_cases'],boxes=a['box_cases'],order_cases=a['order_cases'],batch_available=a['batch_available'],batch_completed=a['batch_completed'],batch_planned=a['batch_planned'],available=a['columns_available'],completed=a['columns_completed'],planned=a['columns_planned'],passed=a['passed'],failed=a['failed'],result='EXACT; MODEL_NOT_ADOPTED')
(p/'FINAL-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
