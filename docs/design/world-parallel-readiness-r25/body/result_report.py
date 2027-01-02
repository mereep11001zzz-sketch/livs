import json,pathlib,numpy as np
D=pathlib.Path(__file__).parent;S=json.load(open(D/'TRACK-SUMMARY.json'));rows=S['rows']
out=['\n## 保存時点の計算結果','','| 分割 | 受理点 | 幾何・力 | 関節 | 仕事・衝撃台帳 | 体仕事残差 J | 台瞬時積分残差 J |','|---|---:|---:|---:|---:|---:|---:|']
def cnt(a):return f"{a['passes']:,}/{a['checks']:,}" if a else '未確認'
for x in rows:
 e=x['energy'];out.append(f"| {x['n']} | {x['steps']:,} | {cnt(x['audit'])} | {cnt(x['load'])} | {cnt(e)} | {e['body_energy_residual_J']:.9g} | {e['stage_instant_work_quadrature_error_J']:.9g} |" if e else f"| {x['n']} | {x['steps']:,} | {cnt(x['audit'])} | {cnt(x['load'])} | 未確認 | 未確認 | 未確認 |")
out.extend(['',f"旧幾何/荷重/時間刻み収束：{S['convergence_prior_gates']}。全対応時刻にも旧終端許容を適用した追加診断：{S['full_path_reference_magnitude_gate']}。体仕事残差の絶対値縮小：{S['energy_residual_decreasing']}。R24厳格ゼロ仕事：不合格のまま。R25受動衝突正式採用：なし。総ΔK符号の一致：{S['impact_total_energy_sign_consistent']}。",''])
for x in rows:
 out.append(f"- {x['n']}: 停止位置{x['stage_stop_m']*1000:.6f}mm、停止速度{x['stage_stop_velocity']:.6g}m/s、浮上後最小間隔{x['hover_min_gap_m']*1000:.3f}mm、浮上中接触点{x['hover_active_count']}、4N再荷重{x['reloaded_palm_N']:.6f}N、両足{x['reloaded_feet_N']:.6f}N、接触ギャップ最大{x['max_gap_m']:.4g}m。")
 if x.get('all_path_error_vs480'):
  a,b,c=x['all_path_error_vs480'];out.append(f"  480との差（全対応時刻の体／角／掌）：{a*1e6:.3f}µm／{b*1000:.6f}mrad／{c*1e6:.3f}µm。最大角差の相・自由度：{x['peak_angular_location']}。")
 if x['energy']:
  for h in x['energy']['impacts']:
   out.append(f"  再接触：掌相対インパルス仕事{h['relative_palm_impulse_work_J']:.6g}J、制御修正仕事{h['correction_work_J']:.6g}J、総運動エネルギー差{h['delta_kinetic_J']:.6g}J、凍結配置の接触後法線速度{h['constrained_normal_velocity_m_s']:.6g}m/s。受動のみの衝突として採用しない。")
out.extend(['','### 負例','30N指令／支持上限撤去は成功例ではない。正例のexact prefixを使用して分岐、全履歴を保持。'])
for x in S['negative']:out.append(f"- {x['case']}: 受理点{x['accepted_steps']}、prefix一致{x['prefix_exact']}、拒否理由{x['reason']['reason'] if x['reason'] else '拒否未確認'}。")
out.extend(['','独立停止運動量：'+', '.join(f"{x['n']}={x['net_stage_impulse_Ns']:.9g}Ns（厳密との差{x['time_quadrature_impulse_error_Ns']:.4g}Ns）" for x in S['stop_balance']), '独立台運動学：'+', '.join(f"{x['n']}={x['passes']:,}/{x['checks']:,}" for x in S['stage_kinematics']), '', '![停止・除荷・再接触](r25-stop-recontact.png)','![仕事収支](r25-energy.png)','![再接触インパルス](r25-activation-impulse.png)','','次工程は、制御修正力と受動衝突を分離したイベント積分および台の指令停止から、実際の反力と駆動力で速度が決まる順動力学へ進む。実人体・実家具の物性入力や実行エンジンへの接続は別途必要。'])
p=D/'README.md';s=p.read_text().split('\n## 保存時点の計算結果')[0];p.write_text(s+'\n'.join(out)+'\n')
