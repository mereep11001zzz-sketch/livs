import pathlib,json,hashlib
D=pathlib.Path(__file__).parent;S=json.load(open(D/'TRACK-SUMMARY.json'));C=S['chain'];P=D/'README.md';base=P.read_text().split('\n## 固定結果\n')[0];table=['分割 | 厳格合格 | 接触反力 新足/旧足/掌N | 掌ギャップ最大m | 掌横ずれ最大m | 体位置差対480µm | 掌終端差対480µm','---:|---|---|---:|---:|---:|---:']
for r in C['rows']:
 table.append(f"{r['n']} | {r['pass_']} | {'/'.join(f'{x:.6f}' for x in r['hold_final_force_N'])} | {r['actual_palm_gap_max_m']:.6g} | {r['actual_palm_tangent_patch_error_max_m']:.6g} | {r['body_delta_480_m']*1e6 if r['body_delta_480_m'] is not None else '未確認'} | {r['hand_delta_480_m']*1e6 if r['hand_delta_480_m'] is not None else '未確認'}")
P.write_text(base+'\n## 固定結果\n'+f"候補 {len(S['runs'])}、全受理積分点 {S['accepted_step_total_all_candidates']:,}、全監査 {S['checks_pass']:,}/{S['checks_total']:,}（旧線形ギャップ不合格も含む）、外部家具連続幾何証明区間 {S['continuous_geometry_intervals']:,}。strict収束判定 {C['convergence_pass']}。120陽性/直接衝突負例SHA再現一致 {S['replay120_exact']}。\n\n"+'\n'.join(table)+'\n\n厳格解析は机への片側掌接触・解除の仮想身体結果。接触瞬間インパルスの厳密収束、筋力、自然な人体姿勢、手指、自己衝突、操作入力/同一実機リヴ成立ではない。\n')
files=[]
for p in sorted(D.rglob('*')):
 if not p.is_file() or p.name=='TRACK-MANIFEST.json' or '__pycache__' in p.parts:continue
 files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files,count=len(files),bytes=sum(x['bytes'] for x in files)),indent=2)+'\n')
print(len(files),sum(x['bytes'] for x in files),S['checks_pass'],S['checks_total'],C['convergence_pass'])
