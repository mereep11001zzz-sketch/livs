import pathlib,json,hashlib
D=pathlib.Path(__file__).parent
def load(p):return json.load(open(p))
runs=[]
for p in sorted(D.glob('R22-*.json')):
 if 'partial' in p.stem:continue
 r=load(p)
 if not isinstance(r,dict) or 'phases' not in r:continue
 hold=next((x for x in r['phases'] if x['name']=='hold'),None);hh=hold['history'][-1] if hold and hold['history'] else None
 runs.append(dict(file=p.name,n=r['n'],case=r['case'],cap_N=r['cap_N'],target_point_m=r['target_point_m'],preflight=r['preflight'],preflight_detail=r['preflight_detail'],completed=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],accepted_steps=sum(x['accepted_steps'] for x in r['phases']),events=r['events'],hold=None if hh is None else dict(q=hh['q'],corner_gaps_m=hh['actual_corner_gaps_m'],normal_N=hh['forces'][2][1],active=hh['active']),phases=[dict(name=h['name'],accepted_steps=h['accepted_steps'],completed=h['completed'],failure=h['first_fail']['reason'] if h['first_fail'] else None) for h in r['phases']]))
A=[dict(file=p.name,**{k:v for k,v in load(p).items() if k in ('checks','passes','continuous_intervals','strict_full_pass')}) for p in sorted(D.glob('AUDIT-*.json'))];C=load(D/'R22-CONTROLS.json');chains={x:load(D/f'R22-CHAIN-CHECK-{x}.json') for x in ('far','near') if (D/f'R22-CHAIN-CHECK-{x}.json').exists()};replay=load(D/'R22-REPLAY.json') if (D/'R22-REPLAY.json').exists() else []
S=dict(scope='R21 exact 15DoF state; world-fixed alternate point and whole-body approach/return plus capped single-corner contact',actual_body_actions=0,actual_same_Liv_physical_contact=0,body_qualified=False,production_authorization=False,measured_LIVS_input_count=0,input_measurements_required=18,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_total=sum(x['checks'] for x in A)+len(C['checks']),checks_pass=sum(x['passes'] for x in A)+sum(x['pass_'] for x in C['checks']),continuous_geometry_intervals=sum(x['continuous_intervals'] for x in A),accepted_step_total_all_candidates=sum(x['accepted_steps'] for x in runs),runs=runs,audits=A,chains=chains,chain=chains.get('far'),replay120_exact=bool(replay and all(x['match'] for x in replay)),replay=replay,shared_support_oracle=C['shared_support_oracle'],clearance=load(D/'R22-CLEARANCE-REPORT.json'),lateral_probe=load(D/'R22-LATERAL-PROBE.json'),partial=[p.name for p in D.glob('R22-*-partial.json') if not (D/p.name.replace('-partial','')).exists()])
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n');(D/'R22-CHAIN-CHECK.json').write_text(json.dumps(S['chain'],indent=2)+'\n')
P=D/'README.md';base=P.read_text().split('\n## 固定結果\n')[0];table=['候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 掌反力N | 一点荷重点','---|---:|---|---|---|---|---:|---:|---:']
for name,ch in chains.items():
 for r in ch['rows']:
  ck=r['checks'];F=r['hold_final_forces_N'];table.append(f"{r['case']} | {r['n']} | {ck['route_complete']} | {ck['hold_pass']} | {ck['terminal_pass']} | {r['pass_']} | {r['steps']} | {F[2][1] if F else '未成立'} | {r['held_single_corner_count']}")
P.write_text(base+'\n## 固定結果\n'+f"候補{len(runs)}、受理点{S['accepted_step_total_all_candidates']:,}、監査{S['checks_pass']:,}/{S['checks_total']:,}（受理区間のみ）、連続外部幾何区間{S['continuous_geometry_intervals']:,}。各候補の収束：{[(k,v['convergence_pass']) for k,v in chains.items()]}。120陽性・誤角・低cap再実行SHA一致{S['replay120_exact']}。\n\n"+'\n'.join(table)+"\n\n一点反力の容量入力は人体組織の許容荷重ではない。固定点xz誤差1mm判定を保持。nearは120対照のみで精度収束未評価。実人体・実機ヒトリヴ0。\n")
files=[]
for p in sorted(D.rglob('*')):
 if not p.is_file() or p.name=='TRACK-MANIFEST.json' or '__pycache__' in p.parts:continue
 files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files,count=len(files),bytes=sum(x['bytes'] for x in files)),indent=2)+'\n');print(len(files),sum(x['bytes'] for x in files),S['checks_pass'],S['checks_total'],S['chain']['convergence_pass'])
