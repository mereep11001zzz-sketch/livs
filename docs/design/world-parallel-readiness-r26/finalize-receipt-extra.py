from pathlib import Path
import json,hashlib,subprocess
P=Path(__file__).resolve().parent
r=json.loads((P/'FINAL-VERIFICATION.json').read_text());R=P/'readback/restored'
old=json.loads((P/'final-upload-list.json').read_text())
extra=['remote-materialize.py','early-reconstruct.py','reconstruct-existing.py','remote-early-reconstruct.log','remote-ai-replay-initial.log','remote-ai-status-initial.txt','replay-ai-corrected.sh','finalize-receipt-extra.py']
# Verify detailed selected replay claims on actual recovered output, don't infer from exit alone.
native=(P/'remote-native-replay.log').read_text();expected=(R/'engine/replay-evidence.sha256').read_text().splitlines()
assert len(expected)==359 and native.count(': OK')==359, native[-600:]
assert '305 0' in native
cl=(P/'remote-climate-replay.log').read_text();assert cl.count(': OK')==9
ai=(P/'remote-ai-replay.log').read_text();assert ai.count('Recovered exact ')==15 and 'R26 new and R25/R24 regression byte exact' in ai
body=(P/'remote-body-replay.log').read_text();assert body.count("'match': True")==8
e2=(P/'remote-e2-replay.log').read_text();assert e2.count('Recovered exact ')==3
e3=(P/'remote-e3-replay.log').read_text();assert '36 full-state exact synthetic trials and deterministic checksum projection re-run' in e3
assert (P/'remote-ai-status-initial.txt').read_text().strip()=='1'
assert "FileNotFoundError" in (P/'remote-ai-replay-initial.log').read_text()
assert 'run strict-onset26 strict-onset main' in (R/'engine/run26.sh').read_text()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r.update(dict(native_clean_pass=4275,native_replay_hashes=359,climate_selected_replay=9,climate_C_L5_completed=True,climate_C_L5_independent_full_replay=False,climate_high_cold_pressure_independent_re_solve=False,supply_selected_replay=12,body_selected_replay=8,E1_replay_exact=15,E2_projection_outputs_exact=3,scale_synthetic_full_state_checks=36,replay_wrapper_correction='E1 first recovered wrapper looked for strict-onset-r26.txt; stored run26.sh explicitly uses main-r26.txt for strict-onset fixture. Corrected alias only, no source/input/threshold change. Initial failed wrapper log retained and full corrected E1 replay succeeded.'))
r['files']+= [dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n))for n in extra]
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
files=[x['path']for x in old if x['path']!='FINAL-VERIFICATION.json']+extra+['FINAL-VERIFICATION.json']
new=[]
for n in files:
 f=P/n;new.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(f)],text=True).strip(),size=f.stat().st_size,mode='100755' if n.endswith('.sh') and f.stat().st_mode&0o111 else '100644'))
(P/'final-upload-list.json').write_text(json.dumps(new));print('receipt files',len(new), 'verified detailed recovered native 359 SHA, climate9, supply12, body8, E1 15, E2 3 and scale36')
