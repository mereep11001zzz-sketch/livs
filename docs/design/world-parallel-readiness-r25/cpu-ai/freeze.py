import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def rec(x,root):
 h=hashlib.sha256()
 with x.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':h.hexdigest()}
def write(n,o):(H/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def load(p):return json.loads(p.read_text())
native={x.stem.removeprefix('NATIVE-'):load(x) for x in sorted(H.glob('NATIVE-*.json')) if x.name!='NATIVE-MATCHED.json'};assert len(native)==9 and all(not x['failures'] for x in native.values())
matched=load(H/'NATIVE-MATCHED.json');assert not matched['failures']
initial={x.stem.removeprefix('INITIAL-'):load(x) for x in sorted(H.glob('INITIAL-*.json'))}
second={x.stem.removeprefix('SECOND-'):load(x) for x in sorted(H.glob('SECOND-*.json')) if 'assumption' not in x.name}
assert len(initial)==3 and len(second)==9 and all(not x['failures'] for x in list(initial.values())+list(second.values()))
tests=load(H/'SAFETY-TESTS.json');assert tests['fail']==0
refs=[P/'parallel-r24/cpu-ai'/n for n in ['TRACK-MANIFEST.json','TRACK-SUMMARY.json','live_route_r24.h','carry_policy.cpp','liblivs_route_r24.a','liblivs_route_r24.so','plan_oracle.py','audit_native.py','verify_carry.py','verify_grasp.py','verify_frontier_r24.py','rebuild.sh']];refs.extend((P/'parallel-r24/cpu-ai').glob('verify_*.py'));refs.extend((P/'parallel-r24/cpu-ai').glob('*TESTS.json'));refs.append(P/'parallel-r24/cpu-ai/TEST-RESULTS.json')
C=H.parent/'contract';E=C/'evidence';PHY=H.parent/'cpu-physics'
refs.extend(C.glob('R25-*PINS.json'));refs.extend([C/'w142-r25/src/r25.hpp',C/'verify_r25.py',E/'r25-results.json',E/'second-protect-defect.json',E/'second-verifier-inadequate.json'])
refs.extend(C.glob('SOURCE-LOCK.json'))
refs.extend(C.glob('BUILD-ENV.json'))
refs.extend(C.glob('build25.sh'));refs.extend(C.glob('run25.sh'));refs.extend((C/'input').glob('*r25*.txt'));refs.extend((C/'legacy-evidence/r25-initial').glob('*'))
refs.extend([x for x in PHY.glob('*') if x.is_file() and (x.name.startswith('safety_bridge') or x.name.startswith('exploration') or x.name=='TRACK-MANIFEST.json' or x.name=='TRACK-SUMMARY.json')])
ds=[d for d in E.iterdir() if d.is_dir() and d.name.endswith('25') and ((d/'trace.jsonl').is_file())]
for pref in ['r25-checks','second-r25-checks']:
 q=E/pref;ds.extend(x for x in q.iterdir() if x.is_dir() and (x/'trace.jsonl').is_file());refs.extend(q.glob('*.txt'))
for d in ds:
 refs.extend(d/f for f in ['trace.jsonl','safety.bin','physical.bin','sync.bin','grasp.bin','state.txt','state.txt.sha256','fixture.txt']);refs.extend(d.glob('plan-*.json'))
refs.append(P/'oss-acquisition-r01/PYPI-LOCK.json')
source=[rec(x,P) for x in sorted(set(refs)) if x.is_file()]
write('SOURCE-PROVENANCE.json',{'scope':'R24 immutable, R25 native authority/physics and complete canonical/initial/intermediate/split originals','files':source})
summary={'track':'R25-E1','scope':'current measured body/load gate, distinct protective brake and controlled lower, actual unsafe failure latch, fresh route replay','legacy_regression_pass':9198,'new_safety_pass':tests['pass'],'synthetic_pass':9198+tests['pass'],'native_checks':sum(x['checks'] for x in native.values()),'matched_checks':matched['checks'],'split_prefix_independent_checks':matched['prefix_independent_checks'],'initial_checks':sum(x['checks'] for x in initial.values()),'intermediate_checks':sum(x['checks'] for x in second.values()),'intermediate_protect_unsafe_idle_count':len(second['protect']['unsafe_protective_idle']),'native_observed_cells':sum(x['observed_grid_cells'] for x in native.values()),'max_energy_residual_J':max(x['max_horizontal_energy_residual_J'] for x in native.values()),'max_beam_horizontal_impulse_Ns':max(x['max_beam_horizontal_impulse_Ns'] for x in native.values()),'max_ground_horizontal_impulse_Ns':max(x['max_ground_horizontal_impulse_Ns'] for x in native.values()),'new_qualified_skills':0,'gaps_closed':0,'production_authorization':False,'external_compute_used':False,'archive_sha256':rec(H/'liblivs_safety_r25.a',H)['sha256'],'source_sha256':rec(H/'safety_policy.cpp',H)['sha256'],'native_cases':{k:{a:v for a,v in x.items() if a!='failures'} for k,x in native.items()}}
write('TRACK-SUMMARY.json',summary)
files=[rec(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R25-E1','file_count':len(files),'files':files})
print(len(files),len(source),summary['synthetic_pass'],summary['native_checks']+summary['matched_checks']+summary['split_prefix_independent_checks'])
