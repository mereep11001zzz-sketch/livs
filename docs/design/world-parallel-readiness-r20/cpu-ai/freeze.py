import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def rec(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(n,o):(H/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
names=['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS','OCCURRENCE-TESTS','BINDING-TESTS','SLOT-TESTS','COOP-TESTS']
tests={k:json.loads((H/(k+'.json')).read_text()) for k in names};assert all(x['fail']==0 for x in tests.values())
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))};assert len(native)==10 and all(not x['failures'] for x in native.values())
initial={x.stem.removeprefix('INITIAL-'):json.loads(x.read_text()) for x in sorted(H.glob('INITIAL-*.json'))};assert len(initial)==10 and len(initial['cross-revised-on-old']['failures'])==247 and all(not x['failures'] for k,x in initial.items() if k!='cross-revised-on-old')
refs=[P/'parallel-r19/cpu-ai'/n for n in ['live_route_r19.cpp','live_route_r19.h','shared_slot.cpp','liblivs_route_r19.a','liblivs_route_r19.so','verify_frontier_r19.py','verify_temporal_r19.py','verify_task_r19.py','verify_clock.py','verify_scheduler.py','verify_occurrence.py','verify_binding.py','verify_slot.py','geometry_observation.py','audit_native.py','TRACK-MANIFEST.json']]
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r20/contract/input/A-alt78-fixture.tsv',P/'parallel-r20/contract/input/B-full-test-room-fixture.tsv',P/'parallel-r20/contract/w142-r20/src/r20.hpp',P/'parallel-r20/contract/w142-r20/src/r19.hpp',P/'parallel-r20/contract/w142-r20/src/r13.hpp',P/'parallel-r20/contract/w142-r20/src/r18.hpp',P/'parallel-r20/contract/w142-r20/src/combined.hpp',P/'parallel-r20/cpu-physics/physics_bridge.cpp'])
refs.extend(sorted((P/'parallel-r20/contract/input').glob('*r20.txt')))
cases=['A-coop','A-coop-one','A-coop-no-consent','A-handoff','A-handoff-nodrive','A-auto-cross','A-cross-control','B-other']
for c in ['initial-'+x for x in cases]+[x+'20' for x in cases]:
 d=P/f'parallel-r20/contract/evidence/{c}'
 refs.extend([d/'trace.jsonl',d/'slot.bin',d/'coop.bin',d/'physics19.bin',d/'physics10.bin',d/'state.txt',d/'state.txt.sha256'])
source=[rec(x,P) for x in sorted(set(refs)) if x.is_file()]
write('SOURCE-PROVENANCE.json',{'scope':'immutable R19 CPU originals and R20 D native final/initial actual source/physics/authority evidence, pinned acquired CPU packages','files':source})
compact={}
for k,x in native.items():
 compact[k]={a:v for a,v in x.items() if a not in ['tests','failures','denials','grants','cues','final_members','final_plans','final_slots']}
write('TRACK-SUMMARY.json',{'track':'R20-E1','scope':'explicit cooperative consent and unique object outcome, independent actor evidence; exclusive handoff and local observed/swept crossing','synthetic_pass':sum(x['pass'] for x in tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(tests[k]['pass'] for k in names[:-1]),'new_coop_pass':tests['COOP-TESTS']['pass'],'native_checks':sum(x['checks'] for k,x in native.items() if k!='MATCHED'),'matched_checks':native['MATCHED']['checks'],'initial_fixed_sweep_checks':initial['cross-sweep']['checks'],'initial_revised_on_old_expected_diff':len(initial['cross-revised-on-old']['failures']),'native_cases':compact,'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'archive_sha256':rec(H/'liblivs_route_r20.a',H)['sha256'],'coordinator_source_sha256':rec(H/'shared_coop.cpp',H)['sha256']})
files=[rec(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R20-E1','file_count':len(files),'files':files})
print(len(files),len(source),sum(x['pass'] for x in tests.values()),sum(x['checks'] for x in native.values()))
