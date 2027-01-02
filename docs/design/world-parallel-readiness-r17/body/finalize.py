import pathlib,json,hashlib
D=pathlib.Path(__file__).parent;S=json.load(open(D/'TRACK-SUMMARY.json'));C=S['chain'];P=D/'README.md';base=P.read_text().split('\n## 固定結果\n')[0];table=['案/分割 | 実模型秒 | 移動量mm | 最後0.5秒最大速度mm/s | 合格 | 不合格条件','---|---:|---:|---:|---|---']
for r in sorted(C['results'],key=lambda r:(r['n'],r['time_s'],r['case'])):
 table.append(f"{r['case']} / {r['n']} | {r['time_s']:.2f} | {r['side_disp_m']*1000:.6f} | {r['dwell_speed_m_s']*1000:.6g} | {r['pass_']} | "+'/'.join(k for k,v in r['checks'].items() if not v))
sel=['足/分割 | 終端差対480µm | 終端反力新/旧N | 接地インパルスNs | 追加接触イベント数','---|---:|---|---:|---:']
for m,rr in C['selected'].items():
 for r in rr['rows']:
  dd=r['delta_to_480_m']*1e6 if r['delta_to_480_m'] is not None else '未確認';imp=r['activate'][0]['impulse_Ns'] if r['activate'] else None
  sel.append(f"{m}/{r['n']} | {dd} | {'/'.join(f'{x:.6f}' for x in r['terminal_force_N'])} | {imp} | {r['extra_contact_events']}")
P.write_text(base+'\n## 固定結果\n'+f"候補 {len(S['runs'])}、全受理積分点 {S['accepted_step_total_all_candidates']:,}、監査 {S['checks_pass']:,}/{S['checks_total']:,}、連続幾何証明区間 {S['continuous_geometry_intervals']:,}。選定した8.7秒×左右2歩分割収束 {C['two_step_convergence']}。120陽性2原本SHA別実行一致 {S['replay_selected120_exact']}、5.3秒負例SHA別実行一致 {S['replay_negative120_exact']}。部位負荷抽出 {sum(x['samples'] for x in S['joint_audits'])} 状態、監査 {sum(x['passes'] for x in S['joint_audits'])}/{sum(x['checks'] for x in S['joint_audits'])}。\n\n"+'\n'.join(table)+'\n\n'+'\n'.join(sel)+'\n\n終端位置・速度及び最初の接触時刻の選定収束条件を、接地インパルスの厳密収束や関節負担能力の証明に拡張しない。\n')
files=[]
for p in sorted(D.rglob('*')):
 if not p.is_file() or p.name=='TRACK-MANIFEST.json' or '__pycache__' in p.parts:continue
 files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files,count=len(files),bytes=sum(x['bytes'] for x in files)),indent=2)+'\n')
print(len(files),sum(x['bytes'] for x in files),S['checks_pass'],S['checks_total'],C['two_step_convergence'])
