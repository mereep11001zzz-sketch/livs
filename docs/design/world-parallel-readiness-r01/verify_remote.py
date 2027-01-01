import pathlib,subprocess,sys,json,concurrent.futures,hashlib,base64,zipfile,io,shutil,os
P=pathlib.Path('.');dst=P/'readback';dst.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
commit=sys.argv[1];r21=pathlib.Path(sys.argv[2]).resolve()
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-parallel-readiness-r01/'
pub=json.load(open('PUBLICATION-MANIFEST.json'));m=json.load(open('ARCHIVE-MANIFEST.json'))
names=sorted(set(pub['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']+[x['path'] for x in m['parts']]))
def fetch(n):
 q=dst/n;q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','4',base+n,'-o',str(q)],check=True);assert q.read_bytes()==(P/n).read_bytes(),n
 return n
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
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
def run(dir,*args):
 subprocess.run([sys.executable,*args],cwd=rest/dir,check=True)
def checks(paths):
 for path in paths:assert (P/path).read_bytes()==(rest/path).read_bytes(),path
# Old boundary oracle and new root schema/adapter/admission tests.
shutil.copytree(rest/'root/contract-original',rest/'root/old-replay',dirs_exist_ok=True)
run('root/old-replay','verify.py')
assert (rest/'root/old-replay/verification.json').read_bytes()==(P/'root/contract-original/verification.json').read_bytes()
run('root','contract_registry.py');run('root','adapter_plan.py');run('root','admission_contract.py');run('root','skill_routing.py')
checks(['root/'+x for x in ['TYPE-CATALOG.json','SCHEMA-REFS.json','SYNTHETIC-FIXTURES.json','RESOLVER-TESTS.json','RESOLVER-SUMMARY.json','ADAPTER-LOCATORS.json','ADMISSION-TESTS.json','ADMISSION-SUMMARY.json','SKILL-ROUTING.json','SKILL-ROUTING-SUMMARY.json']])
# Independent re-acquisition of large fixed geometry/field sources, not new archive files.
run('climate','restore_sources.py')
run('climate','verify_natural_handoff.py')
# R21 source is the already independently restored fixed archive; verify each 85 original against its manifest.
run('climate','verify_column_boundary.py','--restored',str(r21))
checks(['climate/results/'+x for x in ['country-month-handoff.tsv','intake-month-handoff.tsv','natural-handoff-audit.json','r21-bottom-boundary-audit.json','r21-bottom-phase-intervals.tsv']])
run('supply','audit_supply.py')
checks(['supply/'+x for x in ['audit-results.json','country-dependency-177.tsv','P1-fixed-delivery-stress-885.tsv','priority-shortage-top20.tsv','water25-country-comparison.tsv','south-nagi-water-90day-stress.tsv','south-nagi-cargo-90day-stress.tsv']])
run('representative','verify.py')
checks(['representative/'+x for x in ['candidate-input.json','transaction-evidence.json','test-results.json','verify-results.json']])
run('root','validate_climate_bridge.py');run('root','join_parallel_tracks.py');run('root','update_gap_routes.py')
checks(['root/'+x for x in ['CLIMATE-BRIDGE-RESULTS.json','COUNTRY-TRACK-JOIN.json','PARALLEL-JOIN-RESULTS.json','GAP-EVIDENCE-UPDATE.json']])
def j(path):return json.load(open(rest/path))
receipt=dict(fixed_commit=commit,archive_parts=len(m['parts']),archive_sha256=m['archive_sha256'],retrieved_paths=len(names),originals=len(pub['files']),replayed={'old_contract':62,'new_reference':j('root/RESOLVER-SUMMARY.json')['passed'],'admission_controls':j('root/ADMISSION-SUMMARY.json')['passed'],'natural':j('climate/results/natural-handoff-audit.json')['checks_passed'],'r21_boundary':10,'supply':j('supply/audit-results.json')['checks_passed'],'representative':j('representative/test-results.json')['pass_count'],'climate_bridge':j('root/CLIMATE-BRIDGE-RESULTS.json')['total_assertions'],'country_join':177,'candidate_climate_rows_refused':2364,'candidate_objects_design_only':8},raw_prior_R21='fixed 7c2d902... prior independent restored archive; 85 inputs checked against original SHA256, not recomputed physics',new_gap_closed=0,new_skill_recognized=0,production_authorization=False,actual_supply=False,actual_product=False,result='EXACT ARCHIVE; CORE AUDIT REPLAY EXACT; DESIGN ONLY')
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
