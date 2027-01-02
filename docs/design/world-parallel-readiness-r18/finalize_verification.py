from pathlib import Path
import json,hashlib,subprocess
P=Path(__file__).resolve().parent
r=json.loads((P/'FINAL-VERIFICATION.json').read_text())
assert r['originals_exact']==2751 and r['paths_exact']==358 and r['prior_preserved']==29252
assert r['connector_paths_exact']==152 and r['raw_paths_exact']==206
assert (P/'remote-native-status.txt').read_text().strip()=='0'
assert (P/'remote-body-status.txt').read_text().strip()=='0'
assert (P/'remote-e3-ai-status.txt').read_text().strip()=='control=0 native=0 ai=0'
assert (P/'remote-climate-supply-status.txt').read_text().strip()=='climate=0 supply=0'
assert (P/'remote-native-replay.log').read_text().count(': OK')==1564
assert (P/'remote-climate-replay.log').read_text().count(': OK')==20
assert (P/'remote-body-replay.log').read_text().count(': OK')==2
assert (P/'remote-supply-replay.log').read_text().strip().endswith('19')
assert (P/'remote-e3-control.log').read_text().count('Recovered exact ')==7
assert (P/'remote-e3-native.log').read_text().count('Recovered exact ')==7
assert (P/'remote-ai-replay.log').read_text().count('Recovered E1 exact ')==12
assert (P/'remote-ai-replay.log').read_text().count('Recovered native exact ')==5
files=['remote-readback.log','remote-connector-readback.tsv','remote-reconstruct.log','reconstruct_connector.py','remote-native-replay.log','remote-native-status.txt','remote-body-replay.log','remote-body-status.txt','remote-climate-replay.log','remote-supply-replay.log','remote-climate-supply-status.txt','remote-e3-control.log','remote-e3-native.log','remote-ai-replay.log','remote-e3-ai-status.txt','finalize_verification.py']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r.update(dict(data_tree='31870fb6cd6e27fc10e95f89f308bb13f5d788a3',archive_bytes=62800947,archive_parts=131,prior_oss_files=55,native_clean_pass=2423,native_deterministic_replay_hashes=1564,climate_selected_replay=20,climate_L5_completed=True,climate_L5_independent_replay=False,supply_replay_outputs=19,body_selected_replay=2,root_E3_control_outputs_exact=7,root_E3_native_outputs_exact=7,root_cross_checks=91,calendar_oracle_checks=273,E1_synthetic_outputs_exact=12,E1_actual_A_and_B_outputs_exact=5,E2_native_replay_in_D=True,formal_gap_closures=0,new_skill_recognized=0,files=[dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n)) for n in files],notes='All 2751 originals exact: partial raw paths and remaining connector readback from fixed commit, with verified identical-byte materialization. Selected numerical reruns and native clean rebuild from recovered source complete. No full-human, global climate, production authorization, or independent L5 rerun claimed.'))
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
files+=['FINAL-VERIFICATION.json']
o=[]
for n in files:
 f=P/n;o.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(f)],text=True).strip(),size=f.stat().st_size,mode='100644'))
(P/'final-upload-list.json').write_text(json.dumps(o));print(r)
