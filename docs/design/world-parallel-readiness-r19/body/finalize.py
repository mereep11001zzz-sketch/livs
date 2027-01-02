import pathlib,json,hashlib
D=pathlib.Path(__file__).parent
def load(p):return json.load(open(p))
runs=[]
for p in sorted(D.glob('R19-*.json')):
 if not any(x in p.stem for x in ('selected-','gentle-','negative-')) or 'CHAIN' in p.stem or 'partial' in p.stem:continue
 r=load(p)
 if 'phases' not in r:continue
 runs.append(dict(file=p.name,n=r['n'],case=r['case'],completed=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],accepted_steps=sum(x['accepted_steps'] for x in r['phases']),events=r['events'],phases=[dict(name=h['name'],accepted_steps=h['accepted_steps'],completed=h['completed'],failure=h['first_fail']['reason'] if h['first_fail'] else None) for h in r['phases']]))
A=[dict(file=p.name,**{k:v for k,v in load(p).items() if k in ('checks','passes','continuous_intervals','strict_full_pass')}) for p in sorted(D.glob('AUDIT-*.json'))];C=load(D/'R19-CONTROLS.json');old=load(D/'R19-CHAIN-CHECK-selected.json');new=load(D/'R19-CHAIN-CHECK-gentle.json') if (D/'R19-CHAIN-CHECK-gentle.json').exists() else None;replay=load(D/'R19-REPLAY.json') if (D/'R19-REPLAY.json').exists() else []
replay_gentle=load(D/'R19-REPLAY-GENTLE.json') if (D/'R19-REPLAY-GENTLE.json').exists() else None
rpartial=D/'R19-gentle-480-partial.json';part=load(rpartial) if rpartial.exists() and not (D/'R19-gentle-480.json').exists() else None
S=dict(scope='R18 exact initial body state; 13 rigid bodies, 14 DoF independent positive-mass wrist, finite flat palm four corner physical forces',actual_body_actions=0,actual_same_Liv_physical_contact=0,body_qualified=False,production_authorization=False,measured_LIVS_input_count=0,input_measurements_required=18,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_total=sum(x['checks'] for x in A)+len(C['checks']),checks_pass=sum(x['passes'] for x in A)+sum(x['pass_'] for x in C['checks']),continuous_geometry_intervals=sum(x['continuous_intervals'] for x in A),accepted_step_total_all_candidates=sum(x['accepted_steps'] for x in runs),runs=runs,audits=A,selected_chain=old,gentle_chain=new,chain=new if new else old,replay120_exact=bool(replay and all(x['match'] for x in replay)),replay=replay,replay_gentle_exact=bool(replay_gentle and replay_gentle['match']),replay_gentle=replay_gentle,partial_480=None if part is None else dict(accepted_steps=sum(h['accepted_steps'] for h in part['phases']),phases=[dict(name=h['name'],completed=h['completed'],accepted_steps=h['accepted_steps']) for h in part['phases']]),negative_checks=load(D/'R19-NEGATIVE-CHECK.json'))
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n');(D/'R19-CHAIN-CHECK.json').write_text(json.dumps(S['chain'],indent=2)+'\n')
P=D/'README.md';base=P.read_text().split('\n## 固定結果\n')[0];table=['候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 反力/掌N','---|---:|---|---|---|---|---:|---:']
for chain,name in [(old,'selected'),(new,'gentle')]:
 if chain is None:continue
 for r in chain['rows']:
  ch=r['checks'];force=r['hold_final_forces_N'];table.append(f"{name} | {r['n']} | {ch['route_complete']} | {ch['hold_pass']} | {ch['terminal_pass']} | {r['pass_']} | {r['steps']} | {force[2][1] if force else '未成立'}")
P.write_text(base+'\n## 固定結果\n'+f"候補{len(runs)}、受理点{S['accepted_step_total_all_candidates']:,}、監査{S['checks_pass']:,}/{S['checks_total']:,}（受理区間のみ、失敗を成功と数えない）、連続外部幾何区間{S['continuous_geometry_intervals']:,}。旧selected収束{old['convergence_pass']}、gentle収束{new['convergence_pass'] if new else '未確認'}。120旧陽性/傾斜負例の再実行SHA一致{S['replay120_exact']}、改善候補120再実行SHA一致{S['replay_gentle_exact']}。\n\n"+'\n'.join(table)+f"\n\n負例：−0.9rad指令は−0.43660057rad止まり（目標不合格、数値運動のみ完了）。500N指令は18点後に机衝突で拒否。実人体・実機ヒトリヴ0。\n\n480途中保存：{S['partial_480']}\n")
files=[]
for p in sorted(D.rglob('*')):
 if not p.is_file() or p.name=='TRACK-MANIFEST.json' or '__pycache__' in p.parts:continue
 files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files,count=len(files),bytes=sum(x['bytes'] for x in files)),indent=2)+'\n');print(len(files),sum(x['bytes'] for x in files),S['checks_pass'],S['checks_total'],S['chain']['convergence_pass'])
