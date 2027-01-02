import json,pathlib,numpy as np
D=pathlib.Path(__file__).parent
S=json.load(open(D/'TRACK-SUMMARY.json'));R=S['rows'];out=['\n## 検証結果（保存時点）','','| 分割（dt） | 受理点 | 連続幾何・力監査 | 関節台帳 | 仕事厳格監査 | 体仕事残差 J | 台瞬時力仕事残差 J |','|---|---:|---:|---:|---:|---:|---:|']
def checks(x):return f"{x['passes']:,}/{x['checks']:,}" if x else '未確認'
for x in R:
 E=x['energy'];out.append(f"| {x['n']} ({2400/x['n']:g}ms) | {x['steps']:,} | {checks(x['audit'])} | {checks(x['load'])} | {checks(E)} | {E['body_energy_residual_J']:.8g} | {E['stage_instantaneous_work_quadrature_error_J']:.8g} |" if E else f"| {x['n']} | {x['steps']:,} | {checks(x['audit'])} | {checks(x['load'])} | 未確認 | 未確認 | 未確認 |")
out.extend(['',f"旧判定の時間刻み収束：{S['convergence_prior_gates']}。新規の接触開始を含む厳格ゼロ仕事：{S['strict_new_work_gate']}。体仕事残差の絶対値縮小：{S['energy_residual_decreasing']}。", '厳格ゼロ仕事の不合格は衝突開始の散逸と切り分けた別監査を併記（元の不合格を保持）。台運動指定の離散仕事台帳と瞬時力の数値積分誤差は別量。',''])
for x in R:
 out.append(f"- {x['n']}：接触ギャップ最大 {x['max_gap_m']:.5g}m、移動点照準誤差 {x['max_alignment_m']*1e6:.3f}µm、荷重範囲 {x['loaded_N_range'][0]:.6f}–{x['loaded_N_range'][1]:.6f}N、実移動量 {x['moved_corner_delta_m'][0]*1000:.6f}mm。")
 if x.get('all_path_error_vs480'):
  a,b,c=x['all_path_error_vs480'];out.append(f"  480との差（全対応時刻・体/角/掌）：{a*1e6:.3f}µm / {b*1000:.6f}mrad / {c*1e6:.3f}µm。")
out.extend(['','独立台・合成力/モーメント：'+', '.join(f"{x['case']}/{x['n']}={x['passes']:,}/{x['checks']:,}" for x in S['stage_wrenches']), '独立台運動学：'+', '.join(f"{x['n']}={x['passes']:,}/{x['checks']:,}" for x in S['stage_kinematics']), '','比較図：','![実軌跡・支持反力](r24-stage-motion.png)','![駆動力・仕事](r24-stage-energy.png)','![肩・手首荷重比較](r24-joint-wrench.png)','','次の課題：台の並進を外部駆動の指定から身体と独立した自由物体の順動力学へ変更し、結合慣性・摩擦・加速度・姿勢制御が実際の反力で決まることを、実物性入力の取得とは分けて検証する。'])
p=D/'README.md';s=p.read_text();s=s.split('\n## 検証結果（保存時点）')[0];p.write_text(s+'\n'.join(out)+'\n')
