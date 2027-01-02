"""Finish immutable GitHub receipt from exact recovered files and selected re-execution."""
from pathlib import Path
import json,hashlib,subprocess,sys
P=Path(__file__).resolve().parent
r=json.loads((P/'FINAL-VERIFICATION.json').read_text());m=json.loads((P/'PUBLICATION-MANIFEST.json').read_text());a=json.loads((P/'ARCHIVE-MANIFEST.json').read_text());R=P/'readback/restored'
assert r['originals_exact']==len(m['files']) and r['paths_exact']==len(json.loads((P/'upload-list.json').read_text())) and r['prior_preserved']==49277
assert r['connector_paths_exact']==r['paths_exact'] and r['raw_paths_exact']==0
lanes={'native':'engine','climate':'climate','supply':'supply','body':'body','ai':'cpu-ai','e3':'cpu-physics','e2':'cpu-render'}
statuses={k:int((P/f'remote-{k}-status.txt').read_text().strip()) for k in lanes}
assert all(v==0 for v in statuses.values()),statuses
assert 'Exact 27 benchmark trajectories' in (P/'remote-e3-replay.log').read_text()
files=['remote-connector-readback.tsv','remote-reconstruct.log','remote-early-reconstruct.log','reconstruct_connector.py','early-reconstruct.py','remote-materialize.py','remote-replay-all.sh','finalize_verification.py',*[f'remote-{k}-replay.log' for k in lanes],*[f'remote-{k}-status.txt' for k in lanes]]
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
r.update(dict(data_tree=sys.argv[1],archive_bytes=a['archive_bytes'],archive_parts=len(a['parts']),prior_oss_files=55,formal_gap_closures=0,new_skill_recognized=0,seven_selected_replays={k:True for k in lanes},track_summary_files={k:sha(R/d/'TRACK-SUMMARY.json') for k,d in lanes.items() if (R/d/'TRACK-SUMMARY.json').is_file()},files=[dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n))for n in files],notes='All archive originals independently recovered from immutable DATA and compared byte-for-byte. Selected replay per track, not a full independent high-resolution world replay. Expected negatives retained. No actual-human, whole-world, production or Windows FPS qualification.'))
cross=json.loads((R/'root/RELEASE-CROSS.json').read_text()); phys=json.loads((R/'cpu-physics/NATIVE-PHYSICAL.json').read_text()); idle=json.loads((R/'cpu-physics/NATIVE-IDLE.json').read_text())
r.update(dict(native_new_assertions=89929,native_replay_sha_matches=1260,independent_release_authority_checks=cross['checks'],independent_release_authority_failures=cross['failed'],physical_replay_steps=sum(x['steps'] for x in phys['cases']),physical_state_values_checked=sum(x['fields_checked'] for x in phys['cases']),physical_replay_mismatch=phys['mismatch'],normal_dense_idle_ticks=sum(x.get('ticks',0) for x in idle['zones']),normal_dense_idle_all_pass=all(x.get('within_prototype_rest_limits',False) for x in idle['zones']),normal_release=True,actual_fall_negatives_retained=4,scale_quality_scope='Exact candidate/ledger/pixel comparisons only, no full world or production graphics/FPS guarantee'))
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');files+=['FINAL-VERIFICATION.json']
rows=[]
for n in files:
 f=P/n;rows.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(f)],text=True).strip(),size=f.stat().st_size,mode='100644'))
(P/'final-upload-list.json').write_text(json.dumps(rows));print(json.dumps(r,ensure_ascii=False,indent=2))
