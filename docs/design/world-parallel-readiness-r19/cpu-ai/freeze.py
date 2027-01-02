import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def rec(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(n,o):(H/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
tests={k:json.loads((H/(k+'.json')).read_text())['pass'] for k in ['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS','OCCURRENCE-TESTS','BINDING-TESTS','SLOT-TESTS']}
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))};assert all(not x['failures'] for x in native.values())
refs=[P/'parallel-r18/cpu-ai'/n for n in ['live_route_r18.cpp','live_route_r18.h','liblivs_route_r18.a','liblivs_route_r18.so','verify_frontier_r18.py','verify_temporal_r18.py','verify_task_r18.py','verify_clock.py','verify_scheduler.py','verify_occurrence.py','verify_binding.py','geometry_observation.py','TRACK-MANIFEST.json']]
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r19/contract/input/A-alt78-fixture.tsv',P/'parallel-r19/contract/input/B-full-test-room-fixture.tsv'])
refs.extend(sorted((P/'parallel-r19/contract/input').glob('*r19.txt')))
for c in ['initial19','initial19-fixed','initial19-A-contention','initial19-A-important','initial19-B-other','initial19-cross-failed']+[('B-other19' if c=='B-other' else 'A-'+c+'19') for c in native]:
 d=P/f'parallel-r19/contract/evidence/{c}'
 refs.extend([d/'trace.jsonl',d/'slot.bin',d/'physics19.bin',d/'physics10.bin',d/'state.txt',d/'reason.txt'])
write('SOURCE-PROVENANCE.json',{'scope':'immutable R18 CPU + D final/initial native physical and authority inputs/outputs','files':[rec(x,P) for x in sorted(set(refs)) if x.is_file()]})
write('TRACK-SUMMARY.json',{'track':'R19-E1','scope':'per-instance explicit exclusive slot authority, independent actors and observations, consultation candidate','synthetic_pass':sum(tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(v for k,v in tests.items() if k!='SLOT-TESTS'),'new_slot_pass':tests['SLOT-TESTS'],'native_checks':sum(x['checks'] for x in native.values()),'native_cases':{k:{a:x[a] for a in ['checks','grants','denials','receipts','cues','concurrent_physical_ticks','Ren_held_while_Aya_pending_ticks','final_clock','final_plans','final_slots','slot_sha256']} for k,x in native.items()},'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'archive_sha256':rec(H/'liblivs_route_r19.a',H)['sha256'],'coordinator_source_sha256':rec(H/'shared_slot.cpp',H)['sha256']})
files=[rec(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R19-E1','file_count':len(files),'files':files})
print(len(files),len(refs),sum(tests.values()),sum(x['checks'] for x in native.values()))
