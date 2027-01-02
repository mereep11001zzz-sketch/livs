"""Finalize immutable data retrieval and independently executed recovered-source evidence."""
from pathlib import Path
import json,hashlib,subprocess,sys
P=Path(__file__).resolve().parent
r=json.loads((P/'FINAL-VERIFICATION.json').read_text())
m=json.loads((P/'PUBLICATION-MANIFEST.json').read_text());a=json.loads((P/'ARCHIVE-MANIFEST.json').read_text())
assert r['originals_exact']==len(m['files']) and r['paths_exact']==len(json.loads((P/'upload-list.json').read_text())) and r['prior_preserved']==42850
assert r['connector_paths_exact']==r['paths_exact'] and r['raw_paths_exact']==0
lanes=['native','climate','supply','body','ai','e3','e2']
for k in lanes:assert (P/f'remote-{k}-status.txt').read_text().strip()=='0',k
logs={k:(P/f'remote-{k}-replay.log').read_text() for k in lanes}
D=P/'readback/restored/contract'
assert logs['native'].count(': OK')==len((D/'replay-evidence.sha256').read_text().splitlines())==308
assert logs['climate'].count(': OK')==26
assert '10 exact selected replay checks' in logs['supply']
assert logs['body'].count('Recovered exact ')==1
assert logs['ai'].count('Recovered exact ')==13 and logs['ai'].count('exact ')>=28 and 'R25 new and R24 regression byte exact' in logs['ai']
assert logs['e2'].count('Recovered exact ')==3
R=P/'readback/restored';E=json.loads((R/'cpu-physics/TRACK-SUMMARY.json').read_text());C=json.loads((R/'root/CROSS-SAFETY.json').read_text())
assert C['passed']==614862 and C['failed']==0
assert str(C['passed']) in logs['e3'] and '273' in logs['e3'] and '756 0' in logs['e3']
assert logs['e3'].count('Exact result ')==E['replay_exact_files']==73
assert E['passed']==756 and E['failed']==0
assert json.loads((D/'TRACK-SUMMARY.json').read_text())['PASS']==3970 # exact result files; library SHA lines are relative
files=['remote-connector-readback.tsv','remote-reconstruct.log','reconstruct_connector.py','remote-replay-all.sh','finalize_verification.py',*[f'remote-{k}-replay.log' for k in lanes],*[f'remote-{k}-status.txt' for k in lanes]]
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
r.update(dict(data_tree=sys.argv[1],archive_bytes=a['archive_bytes'],archive_parts=len(a['parts']),prior_oss_files=55,native_clean_pass=3970,native_deterministic_replay_hashes=308,climate_selected_replay=26,climate_L5_completed=(R/'climate/NUM-wave_B-5-1250000-R25P-1-normal.json').is_file(),climate_L5_exact_state_diagnostic=True,climate_L5_independent_replay=False,supply_selected_replay=10,body_selected_replay_json=1,body_selected_trials=3,E3_control_outputs_exact=E['replay_exact_files'],root_cross_checks=C['passed'],root_native_ticks=C['ticks'],root_native_restore_points=C['restores'],root_native_restored_ticks=C['restored_ticks'],civil_oracle_checks=273,E1_replay_exact=13,E1_prior_json_exact=15,E2_projection_outputs_exact=3,formal_gap_closures=0,new_skill_recognized=0,files=[dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n))for n in files],notes='All originals retrieved from immutable DATA via connector full-byte and Git SHA comparison; recovered original archive reconstructed. Actual recovered native regression and independent selected numerical replays; L5 independently not rerun. Expected negatives retained (unsafe passive fall in intermediate, weak/blocked/no consent, missing protective authority, recontact energy/trajectory, time/climate gates). No actual-human/global climate/production or Windows qualification.'))
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');files+=['FINAL-VERIFICATION.json']
rows=[]
for n in files:
 f=P/n;rows.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(f)],text=True).strip(),size=f.stat().st_size,mode='100644'))
(P/'final-upload-list.json').write_text(json.dumps(rows));print(json.dumps(r,ensure_ascii=False,indent=2))
