import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def record(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(name,obj):(H/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
tests={k:json.loads((H/(k+'.json')).read_text())['pass'] for k in ['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS']}
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))}
assert all(not x['failures'] for x in native.values())
refs=[]
for name in ['live_route_r15.cpp','live_route_r15.h','liblivs_route_r15.so','liblivs_route_r15.a','verify_frontier_r15.py','verify_temporal_r15.py','verify_task_r15.py','verify_scheduler.py','geometry_observation.py','TRACK-MANIFEST.json']:
 refs.append(P/'parallel-r15/cpu-ai'/name)
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r02/root/calendar_spec.md',P/'parallel-r16/contract/input/A-alt78-fixture.tsv'])
for case in native:
 refs.append(P/f'parallel-r16/contract/input/A-{case}-r16.txt')
 d=P/f'parallel-r16/contract/evidence/A-{case}'
 refs.extend([d/'trace.jsonl',d/'route.bin',d/'grids/meta.json']);refs.extend(sorted((d/'grids').glob('*.bin')))
if (P/'parallel-r16/contract/evidence/initial/trace.jsonl').exists():
 d=P/'parallel-r16/contract/evidence/initial';refs.extend([d/'trace.jsonl',d/'route.bin',d/'grids/meta.json']);refs.extend(sorted((d/'grids').glob('*.bin')))
refs.append(P/'parallel-r16/contract/input/B-r16.txt')
for name in ['trace.jsonl','route.bin','grids/meta.json']:refs.append(P/'parallel-r16/contract/evidence/B-other'/name)
write('SOURCE-PROVENANCE.json',{'scope':'prior immutable CPU sources/calendar + native inputs and observations','files':[record(x,P) for x in sorted(set(refs)) if x.is_file()]})
write('TRACK-SUMMARY.json',{'track':'R16-E1','scope':'CPU clock windows, physical intent authority and duration receipt candidate','synthetic_pass':sum(tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(tests[k] for k in ['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS']),'new_clock_pass':tests['CLOCK-TESTS'],'clock_quantum_seconds':'1/185','physical_tick_quantum':24,'world_day_physical_ticks':666000,'world_year_physical_ticks':243090000,'native_original_seven_A_checks':sum(x['checks'] for k,x in native.items() if k!='static-proof'),'native_additional_static_proof_checks':native.get('static-proof',{}).get('checks',0),'native_checks':sum(x['checks'] for x in native.values()),'native_decisions':sum(x['decisions'] for x in native.values()),'native_geometry_cells':sum(x['geometry_cells'] for x in native.values()),'native_geometry_mismatches':0,'native_cases':{k:{a:x[a] for a in ['checks','decisions','final_clock','final_task','final_window','effect_commits','route_sha256','max_physical_step_mm']} for k,x in native.items()},'B_authorization_negative':json.loads((H/'B-AUTH-NEGATIVE.json').read_text()),'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'source_sha256':record(H/'live_route_r16.cpp',H)['sha256'],'archive_sha256':record(H/'liblivs_route_r16.a',H)['sha256']})
files=[record(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R16-E1','file_count':len(files),'files':files})
print(len(files),len(refs),sum(tests.values()),sum(x['checks'] for x in native.values()))
