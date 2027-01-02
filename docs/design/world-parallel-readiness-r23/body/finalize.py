import pathlib,json,hashlib
D=pathlib.Path(__file__).parent
def load(p):return json.load(open(p))
runs=[]
for p in sorted(D.glob('R23-*.json')):
 if 'partial' in p.stem or 'interrupted' in p.stem.lower():continue
 r=load(p)
 if not isinstance(r,dict) or 'phases' not in r:continue
 holds={ph['name']:ph['history'][-1]['forces'][2][1] for ph in r['phases'] if ph['name'].startswith('hold') and ph['history']}
 runs.append(dict(file=p.name,n=r['n'],case=r['case'],cap_N=r['cap_N'],fixture=r['fixture'],completed=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],accepted_steps=sum(h['accepted_steps'] for h in r['phases']),events=r['events'],holds=holds,phases=[dict(name=h['name'],accepted_steps=h['accepted_steps'],completed=h['completed'],failure=h['first_fail']['reason'] if h['first_fail'] else None) for h in r['phases']]))
A=[dict(file=p.name,**{k:v for k,v in load(p).items() if k in ('checks','passes','continuous_intervals','strict_full_pass')}) for p in sorted(D.glob('AUDIT-*.json'))];L=[dict(file=p.name,**{k:v for k,v in load(p).items() if k in ('checks','passes','sampled_states','holds')}) for p in sorted(D.glob('LOAD-*.json'))];C=load(D/'R23-CONTROLS.json');chains={x:load(D/f'R23-CHAIN-CHECK-{x}.json') for x in ('raised','lower-near') if (D/f'R23-CHAIN-CHECK-{x}.json').exists()};replay=load(D/'R23-REPLAY.json') if (D/'R23-REPLAY.json').exists() else []
S=dict(scope='R22 exact 15DoF body; variable fixture geometry and 4/8/10N physical contact, sampled individual link load path and fixed fixture incremental ground ledger',actual_body_actions=0,actual_same_Liv_physical_contact=0,body_qualified=False,production_authorization=False,measured_LIVS_input_count=0,input_measurements_required=18,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_total=sum(x['checks'] for x in A)+sum(x['checks'] for x in L)+len(C['checks']),checks_pass=sum(x['passes'] for x in A)+sum(x['passes'] for x in L)+sum(x['pass_'] for x in C['checks']),continuous_geometry_intervals=sum(x['continuous_intervals'] for x in A),accepted_step_total_all_candidates=sum(x['accepted_steps'] for x in runs),load_audit_checks=sum(x['checks'] for x in L),load_audit_passes=sum(x['passes'] for x in L),runs=runs,audits=A,load_audits=L,chains=chains,chain=chains.get('raised'),replay120_exact=bool(replay and all(x['match'] for x in replay)),replay=replay,interrupted_120=load(D/'R23-INITIAL-120-INTERRUPTED.json'),partial=[p.name for p in D.glob('R23-*-partial.json') if not (D/p.name.replace('-partial','')).exists()])
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n');(D/'R23-CHAIN-CHECK.json').write_text(json.dumps(S['chain'],indent=2)+'\n')
P=D/'README.md';base=P.read_text().split('\n## 固定結果\n')[0];table=['候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 掌荷重4/8/10N','---|---:|---|---|---|---|---:|---']
for name,ch in chains.items():
 for r in ch['rows']:
  ck=r['checks'];F=[h['actual_palm_N'] for h in r['hold_levels']];table.append(f"{r['case']} | {r['n']} | {ck['route_complete']} | {ck['hold_pass']} | {ck['terminal_pass']} | {r['pass_']} | {r['steps']} | {'/'.join(f'{x:.6f}' for x in F)}")
P.write_text(base+'\n## 固定結果\n'+f"候補{len(runs)}、受理点{S['accepted_step_total_all_candidates']:,}、監査{S['checks_pass']:,}/{S['checks_total']:,}（受理区間のみ）、荷重ledger{S['load_audit_passes']:,}/{S['load_audit_checks']:,}、連続外部幾何区間{S['continuous_geometry_intervals']:,}。候補の収束：{[(k,v['convergence_pass']) for k,v in chains.items()]}。選定120陽性/対照再実行SHA一致{S['replay120_exact']}。\n\n"+'\n'.join(table)+"\n\n低卓別点は120対照のみで精度収束未評価。内部力は筋容量・人体実測ではない。\n")
files=[]
for p in sorted(D.rglob('*')):
 if not p.is_file() or p.name=='TRACK-MANIFEST.json' or '__pycache__' in p.parts:continue
 files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files,count=len(files),bytes=sum(x['bytes'] for x in files)),indent=2)+'\n');print(len(files),sum(x['bytes'] for x in files),S['checks_pass'],S['checks_total'],S['chain']['convergence_pass'])
