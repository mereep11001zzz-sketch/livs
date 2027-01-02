from pathlib import Path
import json,hashlib,subprocess
P=Path(__file__).resolve().parent;R=P/'readback/restored';f=P/'FINAL-VERIFICATION.json';r=json.loads(f.read_text())
old=json.loads((P/'final-upload-list.json').read_text())
log=lambda k:(P/f'remote-{k}-replay.log').read_text()
assert log('native').count(': OK')==578,log('native')[-300:]
assert log('climate').count(': OK')==15
assert '20 exact selected replay checks' in log('supply')
assert log('body').count("'match': True")==9
assert 'selected scheduler and canonical native independent audit byte exact' in log('ai')
assert 'Recovered exact independent native activity audit' in log('e3') and 'Recovered exact full-selector index audit' in log('e3')
# E2 selected script independently compares canonical inputs, full diagnostic records and actual PPM.
assert (P/'remote-e2-status.txt').read_text().strip()=='0'
e3=json.loads((R/'cpu-physics/TRACK-SUMMARY.json').read_text());cross=json.loads((R/'root/ENGINE-CROSS.json').read_text())
assert cross['pass_count']==232533 and cross['failure_count']==0 and e3['all_exact']
r.update(dict(native_new_assertions=116794,native_replay_sha_matches=578,prior_R26_full_rerun=False,climate_selected_sha_matches=15,supply_selected_exact=20,body_selected_exact=9,ai_selected_contract_and_actual_native_exact=True,root_activity_audit=cross['pass_count'],root_activity_audit_failed=0,full_selector_index_exact=68,E3_research_trials=e3['main_trials']+e3['adaptive_trials'],E3_candidate_state_exact=True,E2_selected_quality_and_native_raw_exact=True,post_receipt_protect_negative_retained=True,scale_quality_scope='Limited exact candidate/ledger/pixel comparisons, no full world or production graphics/frame guarantee'))
extra=['finalize-receipt-detail.py']
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
r['files'] += [dict(path=n,bytes=(P/n).stat().st_size,sha256=sha(P/n))for n in extra]
f.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
names=[x['path']for x in old if x['path']!='FINAL-VERIFICATION.json']+extra+['FINAL-VERIFICATION.json'];rows=[]
for n in names:
 p=P/n;rows.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',str(p)],text=True).strip(),size=p.stat().st_size,mode='100755' if p.stat().st_mode&0o111 else '100644'))
(P/'final-upload-list.json').write_text(json.dumps(rows));print('Detailed replay receipts verified',len(rows))
