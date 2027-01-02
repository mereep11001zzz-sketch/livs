from pathlib import Path
import json,hashlib,subprocess
P=Path(__file__).resolve().parent
r=json.loads((P/'FINAL-VERIFICATION.json').read_text())
assert r['originals_exact']==2768 and r['paths_exact']==276 and r['prior_preserved']==26484
assert (P/'remote-science-status.txt').read_text().strip()=='cross=0 climate=0 supply=0 body=0'
assert (P/'remote-native-status.txt').read_text().strip()=='0'
assert (P/'remote-ai-status.txt').read_text().strip()=='0'
assert (P/'remote-cross-replay.log').read_text().count('Recovered exact ')==10
assert (P/'remote-ai-replay.log').read_text().count('Recovered E1 exact ')==10
assert (P/'remote-ai-replay.log').read_text().count('Recovered native exact ')==5
assert (P/'remote-climate-replay.log').read_text().count(': OK')==12
assert (P/'remote-body-replay.log').read_text().count(': OK')==3
assert (P/'remote-supply-replay.log').read_text().strip().endswith('24')
assert (P/'remote-native-replay.log').read_text().count(': OK')==1577
files=['remote-readback.log','remote-cross-replay.log','remote-climate-replay.log','remote-supply-replay.log','remote-body-replay.log','remote-native-replay.log','remote-ai-replay.log','remote-science-status.txt','remote-native-status.txt','remote-ai-status.txt','finalize_verification.py']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r.update(dict(data_tree='d434379048581d524d333ee2fce5c7fed4773904',archive_bytes=38288693,archive_parts=80,prior_oss_files=55,native_clean_pass=2135,native_deterministic_replay_hashes=1577,climate_selected_replay=12,climate_L5_independent_replay=False,supply_replay_outputs=24,body_selected_replay=3,root_E3_cross_outputs_exact=10,root_cross_checks=2472,calendar_oracle_checks=273,clock_oracle_checks=18,E1_rebuild_and_synthetic_outputs_exact=10,E1_actual_A_replay_exact=5,render_replay_in_native_profiles=True,formal_gap_closures=0,new_skill_recognized=0,files=[dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n)) for n in files],notes='All recovered originals exact, selected independent numerical reruns and native rebuild complete; no full-human, worldwide climate, production authorization, or L5 independent rerun claimed.'))
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
files+=['FINAL-VERIFICATION.json']
o=[]
for n in files:
 f=P/n;o.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(f)],text=True).strip(),size=f.stat().st_size,mode='100644'))
(P/'final-upload-list.json').write_text(json.dumps(o));print(r)
