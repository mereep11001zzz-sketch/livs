import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def record(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(name,obj):(H/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
tests={k:json.loads((H/(k+'.json')).read_text())['pass'] for k in ['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS','OCCURRENCE-TESTS','BINDING-TESTS']}
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))};assert all(not x['failures'] for x in native.values())
refs=[P/'parallel-r17/cpu-ai'/n for n in ['live_route_r17.cpp','live_route_r17.h','liblivs_route_r17.a','liblivs_route_r17.so','verify_frontier_r17.py','verify_temporal_r17.py','verify_task_r17.py','verify_clock.py','verify_scheduler.py','verify_occurrence.py','geometry_observation.py','TRACK-MANIFEST.json']]
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r02/root/calendar_spec.md',P/'parallel-r18/contract/input/A-alt78-fixture.tsv'])
for name in ['A-main-r18.txt','A-incidental-r18.txt','A-main-initial750-r18.txt','B-r18.txt']:refs.append(P/'parallel-r18/contract/input'/name)
for c in ['A-main','A-incidental','A-blocked-staging','initial','initial2','B-other']:
 d=P/f'parallel-r18/contract/evidence/{c}'
 refs.extend([d/'trace.jsonl',d/'route.bin',d/'physics10.bin',d/'physics12.bin',d/'grids/meta.json']);refs.extend(sorted((d/'grids').glob('*.bin')))
refs.append(P/'parallel-r18/contract/evidence/initial-history.md')
write('SOURCE-PROVENANCE.json',{'scope':'immutable R17 + original/failed/corrected D native cases and source inputs','files':[record(x,P) for x in sorted(set(refs)) if x.is_file()]})
write('TRACK-SUMMARY.json',{'track':'R18-E1','scope':'bound occurrence/object/grant/lease/baseline pose and same-Liv physical readiness candidate','synthetic_pass':sum(tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(v for k,v in tests.items() if k!='BINDING-TESTS'),'new_binding_pass':tests['BINDING-TESTS'],'native_checks':sum(x['checks'] for x in native.values()),'native_decisions':sum(x['decisions'] for x in native.values()),'native_geometry_cells':sum(x['geometry_cells'] for x in native.values()),'native_geometry_mismatches':0,'native_cases':{k:{a:x[a] for a in ['checks','decisions','moves','wait','bookings','begins','commits','releases','stale_denials','final_clock','final_hold','route_sha256']} for k,x in native.items()},'B_authorization_negative':json.loads((H/'B-AUTH-NEGATIVE.json').read_text()),'matched_object_proof':json.loads((H/'MATCHED-OBJECT-PROOF.json').read_text()),'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'source_sha256':record(H/'live_route_r18.cpp',H)['sha256'],'archive_sha256':record(H/'liblivs_route_r18.a',H)['sha256']})
files=[record(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R18-E1','file_count':len(files),'files':files})
print(len(files),len(refs),sum(tests.values()),sum(x['checks'] for x in native.values()))
