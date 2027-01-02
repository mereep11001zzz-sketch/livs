import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent;P=H.parent.parent
def rec(x,root):return {'path':str(x.relative_to(root)),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
def write(n,o):(H/n).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
names=['TEST-RESULTS','TEMPORAL-TESTS','TASK-TESTS','SCHEDULER-TESTS','CLOCK-TESTS','OCCURRENCE-TESTS','BINDING-TESTS','SLOT-TESTS','COOP-TESTS','SYNC-TESTS','GRASP-TESTS']
tests={k:json.loads((H/(k+'.json')).read_text()) for k in names};assert all(x['fail']==0 for x in tests.values())
native={x.stem.removeprefix('NATIVE-'):json.loads(x.read_text()) for x in sorted(H.glob('NATIVE-*.json'))};assert len(native)==10 and all(not x['failures'] for x in native.values())
initial={x.stem.removeprefix('INITIAL-'):json.loads(x.read_text()) for x in sorted(H.glob('INITIAL-*.json'))};assert len(initial)==9 and all(not x['failures'] for x in initial.values())
refs=[P/'parallel-r21/cpu-ai'/n for n in ['live_route_r21.cpp','live_route_r21.h','shared_slot.cpp','shared_coop.cpp','shared_sync.cpp','liblivs_route_r21.a','liblivs_route_r21.so','verify_frontier_r21.py','verify_temporal_r21.py','verify_task_r21.py','verify_clock.py','verify_scheduler.py','verify_occurrence.py','verify_binding.py','verify_slot.py','verify_coop.py','verify_sync.py','TRACK-MANIFEST.json']]
refs.extend([P/'oss-acquisition-r01/PYPI-LOCK.json',P/'parallel-r22/contract/w142-r22/src/r22.hpp',P/'parallel-r22/contract/R22-INDEPENDENT-E1-PINS.json',P/'parallel-r22/contract/R22-INDEPENDENT-E3-PINS.json',P/'parallel-r22/cpu-physics/approach_bridge.cpp',P/'parallel-r22/cpu-physics/approach_bridge.h',P/'parallel-r22/contract/legacy-evidence/r22-initial/wrong-authority-initial.txt'])
for pattern in ['*r22*.txt','r22-prefix-*.txt','r22-suffix-*.txt']:refs.extend(sorted((P/'parallel-r22/contract/input').glob(pattern)))
cases=['calibration','heldout-blocked','heldout-hidden','heldout-open','new-session','no-consent','no-contact','withdraw','wrong-authority']
for d in sorted((P/'parallel-r22/contract/evidence').iterdir()):
 if d.is_dir() and (d.name in [x+'22' for x in cases]+['initial-'+x for x in cases] or d.name.startswith('r22-split-') or d.name.startswith('r22-join-')):
  refs.extend([d/'trace.jsonl',d/'physical.bin',d/'sync.bin',d/'grasp.bin',d/'state.txt',d/'state.txt.sha256',d/'fixture.txt']);refs.extend(sorted(d.glob('plan-*.json')))
source=[rec(x,P) for x in sorted(set(refs)) if x.is_file()]
write('SOURCE-PROVENANCE.json',{'scope':'R21 immutable CPU sources + R22 native reduced body/hand/object/authority and raw observation plans, including initial and split evidence','files':source})
compact={k:{a:v for a,v in x.items() if a not in ['tests','failures','denials','final_sessions']} for k,x in native.items()}
write('TRACK-SUMMARY.json',{'track':'R22-E1','scope':'generic rational support point selection via observed swept route, per-current-tick actual contact receipt, physical approach and synchronized force outcome','synthetic_pass':sum(x['pass'] for x in tests.values()),'synthetic_fail':0,'legacy_regression_pass':sum(tests[k]['pass'] for k in names[:-1]),'new_grasp_pass':tests['GRASP-TESTS']['pass'],'native_checks':sum(x['checks'] for k,x in native.items() if k!='MATCHED'),'matched_checks':native['MATCHED']['checks'],'split_prefix_independent_checks':native['MATCHED']['prefix_independent_checks'],'native_observed_cells':sum(x['observed_grid_cells'] for k,x in native.items() if k!='MATCHED'),'initial_checks':sum(x['checks'] for x in initial.values()),'native_cases':compact,'production_authorization':False,'new_qualified_skills':0,'gaps_closed':0,'external_compute_used':False,'archive_sha256':rec(H/'liblivs_route_r22.a',H)['sha256'],'grasp_source_sha256':rec(H/'grasp_policy.cpp',H)['sha256']})
files=[rec(x,H) for x in sorted(H.rglob('*')) if x.is_file() and x.name!='TRACK-MANIFEST.json' and '__pycache__' not in x.parts]
write('TRACK-MANIFEST.json',{'track':'R22-E1','file_count':len(files),'files':files})
print(len(files),len(source),sum(x['pass'] for x in tests.values()),sum(x['checks'] for x in native.values())+native['MATCHED']['prefix_independent_checks'])
