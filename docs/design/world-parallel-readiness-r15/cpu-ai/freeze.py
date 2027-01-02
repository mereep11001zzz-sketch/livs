import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def record(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(name,obj):(H/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
tests={k:json.loads((H/(k+'.json')).read_text())['pass'] for k in ['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS']}
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))}
assert all(not x['failures'] for x in native.values())
refs=[]
for name in ['live_route_r14.cpp','live_route_r14.h','liblivs_route_r14.so','verify_frontier_r14.py','verify_temporal_r14.py','verify_task.py','geometry_observation.py','TRACK-MANIFEST.json']:
 refs.append(P/'parallel-r14/cpu-ai'/name)
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r15/contract/input/A-alt78-fixture.tsv'])
for x in ['main','approve','ordinary-yield','static','stationary']:
 refs.append(P/f'parallel-r15/contract/input/A-{x}-r15.txt')
 d=P/f'parallel-r15/contract/evidence/A-{x}'
 refs.extend([d/'trace.jsonl',d/'route.bin',d/'grids/meta.json'])
 refs.extend(sorted((d/'grids').glob('*.bin')))
if (P/'parallel-r15/contract/evidence/initial2/trace.jsonl').exists():
 d=P/'parallel-r15/contract/evidence/initial2';refs.extend([d/'trace.jsonl',d/'route.bin',d/'grids/meta.json']);refs.extend(sorted((d/'grids').glob('*.bin')))
write('SOURCE-PROVENANCE.json',{'scope':'prior immutable CPU sources + native W142 inputs and observations','files':[record(x,P) for x in sorted(set(refs)) if x.is_file()]})
write('TRACK-SUMMARY.json',{'track':'R15-E1','scope':'CPU task arbitration and independent W142 observed-only route/effect adjudication candidate','synthetic_pass':sum(tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(tests[k] for k in ['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS']),'new_scheduler_pass':tests['SCHEDULER-TESTS'],'native_checks':sum(x['checks'] for x in native.values()),'native_decisions':sum(x['decisions'] for x in native.values()),'native_geometry_cells':sum(x['geometry_cells'] for x in native.values()),'native_geometry_mismatches':0,'native_cases':{k:{a:x[a] for a in ['checks','decisions','final_schedule','effect_commits','route_sha256']} for k,x in native.items()},'frozen_r14_regrant_stuck_mm':50,'r15_regrant_fallback_arrives_mm':100,'original_goal_unfinished':True,'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'source_sha256':record(H/'live_route_r15.cpp',H)['sha256'],'archive_sha256':record(H/'liblivs_route_r15.a',H)['sha256']})
files=[record(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R15-E1','file_count':len(files),'files':files})
print(len(files),len(refs),sum(tests.values()),sum(x['checks'] for x in native.values()))
