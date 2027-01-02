"""Finalize fixed data-commit re-fetch and selected independent numerical replay receipt."""
from pathlib import Path
import json,hashlib,subprocess,sys
P=Path(__file__).resolve().parent
r=json.loads((P/'FINAL-VERIFICATION.json').read_text())
m=json.loads((P/'PUBLICATION-MANIFEST.json').read_text());a=json.loads((P/'ARCHIVE-MANIFEST.json').read_text())
assert r['originals_exact']==len(m['files']) and r['paths_exact']==len(json.loads((P/'upload-list.json').read_text())) and r['prior_preserved']==33392
assert r['connector_paths_exact']==r['paths_exact'] and r['raw_paths_exact']==0
expected={'remote-native-status.txt':'0','remote-e3-control-status.txt':'0','remote-e3-native-status.txt':'0','remote-ai-status.txt':'0','remote-body-status.txt':'0','remote-supply-status.txt':'0','remote-climate-status.txt':'0','remote-e2-status.txt':'0'}
for k,v in expected.items():assert (P/k).read_text().strip()==v,(k,(P/k).read_text())
count=lambda n,x:(P/n).read_text().count(x)
assert count('remote-native-replay.log',': OK')==279
assert count('remote-e3-control.log','results/')>=3
assert count('remote-e3-native.log','Recovered exact ')==6
assert count('remote-ai-replay.log','Recovered exact ')==24
assert count('remote-body-replay.log','Recovered exact ')==2
assert count('remote-supply-replay.log','Recovered exact ')==5
assert count('remote-climate-replay.log',': OK')==23
assert count('remote-e2-replay.log','Recovered exact ')==7
files=['remote-connector-readback.tsv','remote-reconstruct.log','reconstruct_connector.py','remote-replay-all.sh','remote-native-replay.log','remote-e3-control.log','remote-e3-native.log','remote-ai-replay.log','remote-body-replay.log','remote-supply-replay.log','remote-climate-replay.log','remote-e2-replay.log','finalize_verification.py',*expected]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r.update(dict(data_tree=sys.argv[1],archive_bytes=a['archive_bytes'],archive_parts=len(a['parts']),prior_oss_files=55,native_clean_pass=2724,native_deterministic_replay_hashes=279,climate_selected_replay=23,climate_L5_completed=(P/'climate/high.log').read_text().count('wave_B-5-1250000-R20Q-1-normal')==1,climate_L5_independent_replay=False,supply_selected_replay=5,body_selected_replay_json=2,body_selected_trials=4,E3_control_outputs_exact=3,E3_native_outputs_exact=6,root_cross_checks=498,civil_oracle_checks=273,E1_replay_exact=24,E2_projection_outputs_exact=7,formal_gap_closures=0,new_skill_recognized=0,files=[dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n))for n in files],notes='All original paths byte-verified from immutable data commit and reconstructed. Selected numerical reruns and clean native rebuild executed from recovered source; L5 independently not rerun. No full-human/global climate/production or Windows qualification.'))
# high completion is recorded separately from selected replay; user-visible README reports numerical result.
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');files+=['FINAL-VERIFICATION.json']
o=[]
for n in files:
 f=P/n;o.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(f)],text=True).strip(),size=f.stat().st_size,mode='100644'))
(P/'final-upload-list.json').write_text(json.dumps(o));print(r)
