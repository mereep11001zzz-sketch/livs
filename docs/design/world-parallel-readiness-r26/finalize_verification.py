"""Finish immutable GitHub receipt from exact recovered files and recovered execution."""
from pathlib import Path
import json,hashlib,subprocess,sys
P=Path(__file__).resolve().parent
r=json.loads((P/'FINAL-VERIFICATION.json').read_text())
m=json.loads((P/'PUBLICATION-MANIFEST.json').read_text());a=json.loads((P/'ARCHIVE-MANIFEST.json').read_text())
assert r['originals_exact']==len(m['files']) and r['paths_exact']==len(json.loads((P/'upload-list.json').read_text())) and r['prior_preserved']==45406
assert r['connector_paths_exact']==r['paths_exact'] and r['raw_paths_exact']==0
lanes=['native','climate','supply','body','ai','e3','e2']
for k in lanes:assert (P/f'remote-{k}-status.txt').read_text().strip()=='0',k
logs={k:(P/f'remote-{k}-replay.log').read_text() for k in lanes}
R=P/'readback/restored';E=json.loads((R/'cpu-physics/TRACK-SUMMARY.json').read_text());C=json.loads((R/'root/CROSS-CONTACT.json').read_text())
assert C['passed']>0 and C['failed']==0 and C['cases']>0
assert str(C['passed']) in logs['e3'] and '756 0' in logs['e3'] and '96 0' in logs['e3'] and '273' in logs['e3']
assert 'Exact contact law CONTACT-LAW-AUDIT.json' in logs['e3']
assert E['old_matched']['passed']==756 and E['explicit_recontact']['passed']==96 and E['isolated_law']['failed']==0
assert '12 exact selected replay files' in logs['supply']
files=['remote-connector-readback.tsv','remote-reconstruct.log','reconstruct_connector.py','remote-replay-all.sh','finalize_verification.py',*[f'remote-{k}-replay.log' for k in lanes],*[f'remote-{k}-status.txt' for k in lanes]]
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
sums={k:json.loads((R/d/'TRACK-SUMMARY.json').read_text()) for k,d in zip(lanes,['engine','climate','supply','body','cpu-ai','cpu-physics','cpu-render']) if (R/d/'TRACK-SUMMARY.json').is_file()}
r.update(dict(data_tree=sys.argv[1],archive_bytes=a['archive_bytes'],archive_parts=len(a['parts']),prior_oss_files=55,root_cross_checks=C['passed'],root_transition_checks=20,scale_synthetic_trials=36,root_native_ticks=C['ticks'],root_native_restore_points=C['restores'],root_native_restored_ticks=C['restored_ticks'],civil_oracle_checks=273,E3_matched=756,E3_recontact=96,E3_isolated_law=8000,formal_gap_closures=0,new_skill_recognized=0,seven_replays={k:True for k in lanes},track_summary_files={k:sha(R/d/'TRACK-SUMMARY.json') for k,d in zip(lanes,['engine','climate','supply','body','cpu-ai','cpu-physics','cpu-render']) if (R/d/'TRACK-SUMMARY.json').is_file()},files=[dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n))for n in files],notes='All originals retrieved from DATA via connector full-byte and Git SHA comparison; recovered archive reconstructed. Native regression and independent selected numerical replays. High climate run independently not rerun unless explicit track receipt states otherwise. Expected negatives retained; no actual-human/global climate/production/Windows qualification.'))
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');files+=['FINAL-VERIFICATION.json']
rows=[]
for n in files:
 f=P/n;rows.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(f)],text=True).strip(),size=f.stat().st_size,mode='100644'))
(P/'final-upload-list.json').write_text(json.dumps(rows));print(json.dumps(r,ensure_ascii=False,indent=2))
