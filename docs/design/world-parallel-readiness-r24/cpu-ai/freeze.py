import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def rec(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(n,o):(H/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
names=['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS','OCCURRENCE-TESTS','BINDING-TESTS','SLOT-TESTS','COOP-TESTS','SYNC-TESTS','GRASP-TESTS','GROUNDED-TESTS','LOS-TESTS','CARRY-TESTS','CARRY-ORACLE-TESTS']
tests={k:json.loads((H/(k+'.json')).read_text()) for k in names};assert all(x['fail']==0 for x in tests.values())
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))};assert len(native)==11 and all(not x['failures'] for x in native.values())
initial={x.stem.removeprefix('INITIAL-'):json.loads(x.read_text()) for x in sorted(H.glob('INITIAL-*.json')) if x.name!='INITIAL-MATCHED-ASSUMPTION.json'};assert len(initial)==6 and all(not x['failures'] for x in initial.values())
refs=[P/'parallel-r23/cpu-ai'/n for n in ['live_route_r23.cpp','live_route_r23.h','shared_slot.cpp','shared_coop.cpp','shared_sync.cpp','grasp_policy.cpp','liblivs_route_r23.a','liblivs_route_r23.so','verify_frontier_r23.py','verify_temporal_r23.py','verify_task_r23.py','verify_clock.py','verify_scheduler.py','verify_occurrence.py','verify_binding.py','verify_slot.py','verify_coop.py','verify_sync.py','verify_grasp.py','plan_oracle.py','TRACK-MANIFEST.json']]
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r24/contract/w142-r24/src/r24.hpp',P/'parallel-r24/contract/R24-INDEPENDENT-E1-PINS.json',P/'parallel-r24/contract/R24-INDEPENDENT-E2-LOS-PINS.json',P/'parallel-r24/contract/R24-INDEPENDENT-E3-PINS.json',P/'parallel-r24/contract/evidence/r24-results.json'])
refs.extend(x for x in (P/'parallel-r24/cpu-physics').glob('*') if x.is_file() and (x.name.startswith('carry_bridge') or x.name.startswith('exploration') or x.name=='TRACK-MANIFEST.json'))
refs.extend(sorted((P/'parallel-r24/contract/input').glob('*r24*.txt')))
refs.extend(x for x in (P/'parallel-r24/contract/legacy-evidence/r24-initial').rglob('*') if x.is_file())
E=P/'parallel-r24/contract/evidence'
cases=['main','hold-only','interrupt','withdraw','no-consent','wrong-authority','blocked','weak','new-session','diagonal']
dirs=[d for d in E.iterdir() if d.is_dir() and (d.name in [x+'24' for x in cases] or d.name.startswith('initial-') and d.name.endswith('24'))]
dirs.extend(d for d in (E/'r24-checks').iterdir() if d.is_dir())
refs.extend((E/'r24-checks').glob('*.txt'))
for d in dirs:
 refs.extend(d/f for f in ['trace.jsonl','physical.bin','sync.bin','grasp.bin','state.txt','state.txt.sha256','fixture.txt']);refs.extend(d.glob('plan-*.json'))
source=[rec(x,P) for x in sorted(set(refs)) if x.is_file()]
write('SOURCE-PROVENANCE.json',{'scope':'R23 immutable CPU + R24 native observed grid, exact LOS, variable physics and grounded authority evidence incl initial and split originals','files':source})
compact={k:{a:v for a,v in x.items() if a not in ['tests','failures','denials','final_sessions']} for k,x in native.items()}
nphys=[x for k,x in native.items() if k not in ('MATCHED','closed-los')]
write('TRACK-SUMMARY.json',{'track':'R24-E1','scope':'actual collaborative horizontal carrying, current observation/revision and simultaneous support/ground load transfer, distinct fresh movement and settled outcome','synthetic_pass':sum(x['pass'] for x in tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(tests[k]['pass'] for k in names[:-2]),'new_carry_pass':tests['CARRY-TESTS']['pass'],'new_carry_oracle_pass':tests['CARRY-ORACLE-TESTS']['pass'],'native_checks':sum(x['checks'] for k,x in native.items() if k!='MATCHED'),'matched_checks':native['MATCHED']['checks'],'split_prefix_independent_checks':native['MATCHED']['prefix_independent_checks'],'native_observed_cells':sum(x['observed_grid_cells'] for x in nphys),'max_vertical_impulse_error':max(x['max_vertical_impulse_error'] for x in nphys),'max_body_pitch_impulse_error':max(x['max_body_pitch_impulse_error'] for x in nphys),'max_beam_impulse_error':max(x['max_beam_impulse_error'] for x in nphys),'initial_checks':sum(x['checks'] for x in initial.values()),'initial_label_mismatch':{k:x['legacy_label_mismatch'] for k,x in initial.items() if 'legacy_label_mismatch' in x},'native_cases':compact,'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'archive_sha256':rec(H/'liblivs_route_r24.a',H)['sha256'],'carry_source_sha256':rec(H/'carry_policy.cpp',H)['sha256'],'max_horizontal_beam_impulse_error':max(x['max_beam_horizontal_impulse_error'] for x in nphys),'max_horizontal_ground_impulse_error':max(x['max_ground_horizontal_impulse_error'] for x in nphys)})
files=[rec(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R24-E1','file_count':len(files),'files':files})
print(len(files),len(source),sum(x['pass'] for x in tests.values()),sum(x['checks'] for x in native.values())+native['MATCHED']['prefix_independent_checks'])
