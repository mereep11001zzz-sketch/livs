import pathlib,json,hashlib
D=pathlib.Path(__file__).parent
S=json.load(open(D/'TRACK-SUMMARY.json'));C=json.load(open(D/'R15-CHAIN-CHECK.json'));rows=C['results']
S['chain']=C;S['replay_120_chain_exact']=all(f'R15-{z}-120.json: OK' in (D/'replay-chain120.log').read_text() for z in ('near-load','release-320','anchor'));S['replay_route120_exact']='R15-route-120.json: OK' in (D/'replay-route120.log').read_text()
S['accepted_step_total_all_candidates']=sum(r['accepted_steps'] for r in S['runs']);S['chain_pass_count']=sum(x['pass_'] for x in rows)
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n')
P=D/'README.md';base=P.read_text().split('\n### 固定結果\n')[0];table=['分割 | 完走・停止・連続幾何 | 終端最大速度 (mm/s) | 最終0.5s最大速度 (mm/s) | 480終端との差 (µm) | 新/旧反力 (N)','---:|---|---:|---:|---:|---:']
for r in rows:
 diff=r['endpoint_delta_to_480_m'];table.append(f"{r['steps']} | {'限定PASS' if r['pass_'] else 'FAIL/未確認'} | {r['terminal_speed_m_s']*1000:.9g} | {r['dwell_max_speed_m_s']*1000:.9g} | {diff*1e6:.6g}" + f" | {r['final_normal_force_N'][0]:.6f}/{r['final_normal_force_N'][1]:.6f}" if diff is not None else f"{r['steps']} | {'限定PASS' if r['pass_'] else 'FAIL/未確認'} | {r['terminal_speed_m_s']*1000:.9g} | {r['dwell_max_speed_m_s']*1000:.9g} | 未確認 | {r['final_normal_force_N'][0]:.6f}/{r['final_normal_force_N'][1]:.6f}")
P.write_text(base+'\n### 固定結果\n'+f"候補 {len(S['runs'])}、全受理積分点 {S['accepted_step_total_all_candidates']:,}、監査 {S['checks_pass']:,}/{S['checks_total']:,}、連続幾何証明区間 {S['continuous_geometry_intervals']:,}。段差降り連結の合格は {S['chain_pass_count']}/{len(rows)}、分割収束判定 {C['convergence_pass']}。120連結三原本の別実行SHA一致 {S['replay_120_chain_exact']}、120負例再現一致 {S['replay_route120_exact']}。\n\n"+'\n'.join(table)+'\n\n連結の物理模型内所要時間35.4秒（実人体の計測ではない）。最終接地は支持荷重が新足に著しく偏っており、均等荷重・自然な歩行・連続時間における動的安定性・筋力限界は未確認。独立モデルは2点支持の静力学対照であり、実人体・人体計測への照合ではない。audit初回の変数名衝突は失敗ログとして残し、修正版の実行結果を使用。\n')
files=[]
for p in sorted(D.rglob('*')):
 if not p.is_file() or p.name=='TRACK-MANIFEST.json' or '__pycache__' in p.parts:continue
 files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files,count=len(files),bytes=sum(x['bytes'] for x in files)),indent=2)+'\n')
print(len(files),sum(x['bytes'] for x in files),S['checks_pass'],S['checks_total'],S['chain_pass_count'],C['convergence_pass'])
