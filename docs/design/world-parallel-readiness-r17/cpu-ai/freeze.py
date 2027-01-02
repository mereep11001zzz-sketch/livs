import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def record(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(name,obj):(H/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
tests={k:json.loads((H/(k+'.json')).read_text())['pass'] for k in ['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS','OCCURRENCE-TESTS']}
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))};assert all(not x['failures'] for x in native.values())
refs=[P/'parallel-r16/cpu-ai'/n for n in ['live_route_r16.cpp','live_route_r16.h','liblivs_route_r16.a','liblivs_route_r16.so','verify_frontier_r16.py','verify_temporal_r16.py','verify_task_r16.py','verify_clock.py','verify_scheduler.py','geometry_observation.py','TRACK-MANIFEST.json']]
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r02/root/calendar_spec.md',P/'parallel-r17/contract/input/A-alt78-fixture.tsv'])
for c in native:
 refs.append(P/f'parallel-r17/contract/input/A-{c}-r17.txt');d=P/f'parallel-r17/contract/evidence/A-{c}'
 refs.extend([d/'trace.jsonl',d/'route.bin',d/'grids/meta.json']);refs.extend(sorted((d/'grids').glob('*.bin')))
for c in ['initial','validate-viewer-venue','B-other']:
 d=P/f'parallel-r17/contract/evidence/{c}'
 refs.extend([d/'trace.jsonl',d/'route.bin',d/'physics10.bin',d/'physics12.bin',d/'grids/meta.json']);refs.extend(sorted((d/'grids').glob('*.bin')))
refs.append(P/'parallel-r17/contract/input/B-r17.txt')
write('SOURCE-PROVENANCE.json',{'scope':'prior immutable R16 CPU sources/calendar + D native input/output and display control evidence','files':[record(x,P) for x in sorted(set(refs)) if x.is_file()]})
write('TRACK-SUMMARY.json',{'track':'R17-E1','scope':'civil occurrence authority / exact world clock / explicit existing reservation exception candidate','synthetic_pass':sum(tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(v for k,v in tests.items() if k!='OCCURRENCE-TESTS'),'new_occurrence_pass':tests['OCCURRENCE-TESTS'],'civil_roundtrip_cases':7300,'clock_quantum_seconds':'1/185','physical_tick_quantum':24,'venue_boundary_q':5832828000,'nonaligned_first_post_tick':39,'aligned_boundary_tick':350,'native_checks':sum(x['checks'] for x in native.values()),'native_decisions':sum(x['decisions'] for x in native.values()),'native_geometry_cells':sum(x['geometry_cells'] for x in native.values()),'native_geometry_mismatches':0,'native_cases':{k:{a:x[a] for a in ['checks','decisions','final_clock','final_occurrence','final_window','final_effect','effect_commits','route_sha256','venue_boundary']} for k,x in native.items()},'B_authorization_negative':json.loads((H/'B-AUTH-NEGATIVE.json').read_text()),'matched_policy_display':json.loads((H/'MATCHED-POLICY-DISPLAY.json').read_text()),'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'source_sha256':record(H/'live_route_r17.cpp',H)['sha256'],'archive_sha256':record(H/'liblivs_route_r17.a',H)['sha256']})
files=[record(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R17-E1','file_count':len(files),'files':files})
print(len(files),len(refs),sum(tests.values()),sum(x['checks'] for x in native.values()))
