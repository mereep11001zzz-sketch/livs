import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def rec(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(n,o):(H/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
names=['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS','OCCURRENCE-TESTS','BINDING-TESTS','SLOT-TESTS','COOP-TESTS','SYNC-TESTS']
tests={k:json.loads((H/(k+'.json')).read_text()) for k in names};assert all(x['fail']==0 for x in tests.values())
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))};assert len(native)==13 and all(not x['failures'] for x in native.values())
initial=json.loads((H/'INITIAL-AUDIT-UNISSUED-PROGRESS.json').read_text());assert len(initial['failures'])==5
refs=[P/'parallel-r20/cpu-ai'/n for n in ['live_route_r20.cpp','live_route_r20.h','shared_slot.cpp','shared_coop.cpp','liblivs_route_r20.a','liblivs_route_r20.so','verify_frontier_r20.py','verify_temporal_r20.py','verify_task_r20.py','verify_clock.py','verify_scheduler.py','verify_occurrence.py','verify_binding.py','verify_slot.py','verify_coop.py','TRACK-MANIFEST.json']]
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r21/contract/w142-r21/src/r21.hpp',P/'parallel-r21/cpu-physics/support_bridge.cpp',P/'parallel-r21/cpu-physics/support_bridge.h',P/'parallel-r21/cpu-physics/results/SUPPORT-RESULT.json'])
refs.extend(sorted((P/'parallel-r21/contract/input').glob('support-*r21.txt')))
refs.extend(sorted((P/'parallel-r21/contract/input').glob('r21-prefix-*.txt')))
refs.extend(sorted((P/'parallel-r21/contract/input').glob('r21-suffix-*.txt')))
for d in sorted((P/'parallel-r21/contract/evidence').iterdir()):
 if d.is_dir() and (d.name.startswith('support-') or d.name.startswith('r21-split-') or d.name.startswith('r21-join-')):
  refs.extend([d/'trace.jsonl',d/'support.bin',d/'sync.bin',d/'state.txt',d/'state.txt.sha256'])
source=[rec(x,P) for x in sorted(set(refs)) if x.is_file()]
write('SOURCE-PROVENANCE.json',{'scope':'R20 CPU immutable sources + R21 native reduced physics and synchronized support evidence; no duplicate large inputs','files':source})
compact={k:{a:v for a,v in x.items() if a not in ['tests','failures','denials','final_sessions']} for k,x in native.items()}
write('TRACK-SUMMARY.json',{'track':'R21-E1','scope':'synchronized physical support evidence, explicit participant consent, actual vertical reaction and independent contribution receipts, fresh regrasp with preserved history','synthetic_pass':sum(x['pass'] for x in tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(tests[k]['pass'] for k in names[:-1]),'new_sync_pass':tests['SYNC-TESTS']['pass'],'native_checks':sum(x['checks'] for k,x in native.items() if k!='MATCHED'),'matched_checks':native['MATCHED']['checks'],'split_prefix_independent_checks':native['MATCHED']['prefix_independent_checks'],'max_abs_native_reference_error':max(x['max_absolute_physics_error'] for k,x in native.items() if k!='MATCHED'),'initial_audit_only_diff':len(initial['failures']),'native_cases':compact,'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'archive_sha256':rec(H/'liblivs_route_r21.a',H)['sha256'],'coordinator_source_sha256':rec(H/'shared_sync.cpp',H)['sha256']})
files=[rec(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R21-E1','file_count':len(files),'files':files})
print(len(files),len(source),sum(x['pass'] for x in tests.values()),sum(x['checks'] for x in native.values())+native['MATCHED']['prefix_independent_checks'])
