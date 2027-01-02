import pathlib,json,hashlib
D=pathlib.Path(__file__).parent;S=json.load(open(D/'TRACK-SUMMARY.json'));C=S['chain'];rows=C['results'];P=D/'README.md'
rep=D/'replay-reciprocal120.log';sr='R16-reciprocal-120.json: OK' in rep.read_text() if rep.exists() else False
S['reciprocal120_byte_replay']=sr;(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n')
base=P.read_text().split('\n## 固定結果\n')[0]
lines=['分割 | 初期支持均等/小上昇 | 1歩目 | 2歩目 | 2歩目終端最大速度 (mm/s) | 2歩目終端位置差対480 (µm) | 2歩目終端反力 新/旧 (N)','---:|---|---|---|---:|---:|---:']
for r in rows:
 b=r['reciprocal_step'];t=r['first_step'];delta=b['delta_to_480_m']*1e6 if b and b['delta_to_480_m'] is not None else None;force='/'.join(f'{x:.6f}' for x in b['terminal_force_N']) if b and b['terminal_force_N'] else '未確認'
 lines.append(f"{r['n']} | {r['initial_equalized']}/{r['rise_limited_pass']} | {t['pass_']} | {b['pass_'] if b else '未確認'} | {b['terminal_speed_m_s']*1000 if b else '未確認'} | {delta if delta is not None else '未確認'} | {force}")
P.write_text(base+'\n## 固定結果\n'+f"候補 {len(S['runs'])}、全受理積分点 {S['accepted_step_total_all_candidates']:,}、監査 {S['checks_pass']:,}/{S['checks_total']:,}、連続幾何証明区間 {S['continuous_geometry_intervals']:,}。1歩目収束 {C['one_step_convergence']}、左右交互2歩収束 {C['two_step_convergence']}。120第2歩SHA独立再実行一致 {sr}。\n\n"+'\n'.join(lines)+'\n')
files=[]
for p in sorted(D.rglob('*')):
 if not p.is_file() or p.name=='TRACK-MANIFEST.json' or '__pycache__' in p.parts:continue
 files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(files=files,count=len(files),bytes=sum(x['bytes'] for x in files)),indent=2)+'\n')
print(len(files),sum(x['bytes'] for x in files),S['checks_pass'],S['checks_total'],C['one_step_convergence'],C['two_step_convergence'])
