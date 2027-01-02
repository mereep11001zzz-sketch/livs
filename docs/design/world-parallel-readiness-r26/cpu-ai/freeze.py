import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def rec(x,r):
 h=hashlib.sha256()
 with x.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return {'path':str(x.relative_to(r)),'bytes':x.stat().st_size,'sha256':h.hexdigest()}
def write(n,o):(H/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def load(p):return json.loads(p.read_text())
native={x.stem.removeprefix('NATIVE-'):load(x) for x in sorted(H.glob('NATIVE-*.json')) if x.name!='NATIVE-MATCHED.json'};assert len(native)==11 and all(not x['failures'] for x in native.values())
matched=load(H/'NATIVE-MATCHED.json');assert not matched['failures']
history={stage:{x.stem.removeprefix(stage+'-'):load(x) for x in sorted(H.glob(stage+'-*.json'))} for stage in ['INITIAL','SECOND','THIRD']}
assert len(history['INITIAL'])==3 and len(history['SECOND'])==1 and len(history['THIRD'])==11
assert all(not x['failures'] for y in history.values() for x in y.values())
tests=load(H/'GATE-TESTS.json');assert tests['fail']==0
R=P/'parallel-r25/cpu-ai';R24=P/'parallel-r24/cpu-ai';refs=[R/n for n in ['TRACK-MANIFEST.json','TRACK-SUMMARY.json','r25_safety.h','safety_policy.cpp','verify_safety.py','liblivs_safety_r25.a','liblivs_safety_r25.so','reproduce.sh','audit_native.py','SAFETY-TESTS.json']];refs.extend(R24.glob('verify_*.py'));refs.extend(R24.glob('*TESTS.json'));refs.extend(R24/n for n in ['TRACK-MANIFEST.json','TRACK-SUMMARY.json','TEST-RESULTS.json','plan_oracle.py','audit_native.py','liblivs_route_r24.a','liblivs_route_r24.so','live_route_r24.h','rebuild.sh'])
C=H.parent/'engine';E=C/'evidence';PHY=H.parent/'cpu-physics'
refs.extend(C.glob('R26-*PINS.json'));refs.extend([C/'w142-r26/src/r26.hpp',C/'verify_r26.py',E/'r26-results.json',E/'initial-protect26-defect.json',E/'second-protect26-defect.json',E/'third-early-defect.json',E/'third-verifier.json'])
refs.extend(C.glob('SOURCE-LOCK.json'));refs.extend(C.glob('BUILD-ENV.json'));refs.extend(C.glob('build26.sh'));refs.extend(C.glob('run26.sh'));refs.extend((C/'input').glob('*r26*.txt'))
refs.extend(x for d in (C/'legacy-evidence').glob('r26-*') if d.is_dir() for x in d.rglob('*') if x.is_file())
refs.extend([x for x in PHY.glob('*') if x.is_file() and (x.name.startswith('safety_bridge') or x.name.startswith('recontact') or x.name.startswith('verify') or x.name in ('TRACK-MANIFEST.json','TRACK-SUMMARY.json'))])
refs.extend([x for x in (PHY/'recontact-results').glob('*') if x.is_file() and x.suffix in ('.csv','.json','.bin')])
ds=[d for d in E.iterdir() if d.is_dir() and d.name.endswith('26') and (d/'trace.jsonl').is_file()]
for pref in ('r26-checks','third-r26-checks'):
 q=E/pref
 if q.is_dir():ds.extend(x for x in q.iterdir() if x.is_dir() and (x/'trace.jsonl').is_file());refs.extend(q.glob('*.txt'))
for d in ds:
 refs.extend(d/f for f in ['trace.jsonl','contact.bin','safety.bin','physical.bin','sync.bin','grasp.bin','state.txt','state.txt.sha256','fixture.txt']);refs.extend(d.glob('plan-*.json'))
refs.append(P/'oss-acquisition-r01/PYPI-LOCK.json')
source=[rec(x,P) for x in sorted(set(refs)) if x.is_file()]
write('SOURCE-PROVENANCE.json',{'scope':'R25/R24 immutable, R26 native current measured onset/epoch/load and full canonical/initial/intermediate/split evidence','files':source})
summary={'track':'R26-E1','scope':'actual hand/bench contact-onset speed and force/impulse ledgers, continuous full-load readiness, fresh observed post-lower recontact and separate R25 safety latch','legacy_regression_pass':15739,'new_gate_pass':tests['pass'],'synthetic_pass':15739+tests['pass'],'native_checks':sum(x['checks'] for x in native.values()),'matched_checks':matched['checks'],'split_prefix_independent_checks':matched['prefix_independent_checks'],'historical_initial_checks':sum(x['checks'] for x in history['INITIAL'].values()),'historical_second_checks':sum(x['checks'] for x in history['SECOND'].values()),'historical_third_checks':sum(x['checks'] for x in history['THIRD'].values()),'native_observed_cells':sum(x['observed_grid_cells'] for x in native.values()),'max_hand_impulse_residual_Ns':max(x['max_hand_impulse_residual_Ns'] for x in native.values()),'max_bench_impulse_residual_Ns':max(x['max_bench_impulse_residual_Ns'] for x in native.values()),'max_energy_residual_J':max(x['max_horizontal_energy_residual_J'] for x in native.values()),'max_beam_horizontal_impulse_Ns':max(x['max_beam_horizontal_impulse_Ns'] for x in native.values()),'max_ground_horizontal_impulse_Ns':max(x['max_ground_horizontal_impulse_Ns'] for x in native.values()),'new_qualified_skills':0,'gaps_closed':0,'production_authorization':False,'external_compute_used':False,'archive_sha256':rec(H/'liblivs_gate_r26.a',H)['sha256'],'source_sha256':rec(H/'gate_policy.cpp',H)['sha256'],'native_cases':{k:{a:v for a,v in x.items() if a!='failures'} for k,x in native.items()}}
write('TRACK-SUMMARY.json',summary)
files=[rec(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R26-E1','file_count':len(files),'files':files})
print(len(files),len(source),summary['synthetic_pass'],summary['native_checks']+summary['matched_checks']+summary['split_prefix_independent_checks'])
