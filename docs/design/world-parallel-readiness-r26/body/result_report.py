import pathlib,json
D=pathlib.Path(__file__).parent;S=json.load(open(D/'TRACK-SUMMARY.json'));R=S['rows']
out=['\n## 計算結果','','| 分割 | 実イベント時刻 s | 掌力積 mN s | 法線投影後v m/s | ΔK µJ | 4N保持実値 N | 事後受理点 |','|---:|---:|---:|---:|---:|---:|---:|']
for x in R:out.append(f"| {x['n']} | {x['event_time_s']:.9f} | {x['palm_impulse_Ns']*1000:.9f} | {x['normal_post_m_s']:.3g} | {x['deltaK_J']*1e6:.6f} | {x['hold_palm_N']:.6f} | {x['accepted_steps']} |")
out.extend(['',f"縮約法線イベント判定：{S['reduced_15_event_normal_gate']}。縮約有限回復判定：{S['reduced_15_finite_recovery_gate']}。物理15DOF瞬間力積判定：False。全対応時刻の終端許容を参考適用した追加診断：{S['full_window_reference_magnitude_gate']}。18DOFの連続軌跡採用：False。",''])
for x in R:
 a=x['audit'];out.append(f"- {x['n']}：幾何・力・仕事監査{a['passes']:,}/{a['checks']:,}、連続区間{a['continuous_intervals']:,}、体終端仕事残差{a['body_end_residual_J']*1e6:.6f}µJ、掌接触ギャップ最大{x['max_active_gap_m']:.6g}m、照準誤差{x['hold_error_m']*1e6:.4f}µm。")
 z=x['whole_window_body_angular_error'];out.append(f"  全対応時刻480との差：体{z[0]*1e6:.4f}µm、角{z[1]*1000:.6f}mrad。最大角差位置{x['peak_angular']}。")
out.extend(['','### 物理角運動量の別判定'])
for p,a in zip(S['global_angular_physical15'],S['augmented18_instant_diagnostic']):
 n=p['n'];r=a['result'];z=r['selected'];res=min(x['minimum_angular_residual_Nms'] for x in p['rows']);out.append(f"- {n}：15DOFの4モードすべて不可、最小残差{res*1e6:.6f}µN m s。18DOF瞬間のみ256候補中{r['candidate_count']}候補、ΔK{z['deltaK_J']*1e6:.6f}µJ、全身線/角残差{z['global_force_residual']:.3g}Ns/{z['global_angular_residual']:.3g}Nms。足の角が一部離れるため旧stick足の合格ではない。")
out.extend(['','### 負例と記録','- 120一時容量撤去→復元：再載荷相の実掌0N、後の復元で縮約保持は回復したが連続幾何4件NG。正例に含めない。','- 恒久容量撤去：要求3.999977Nに実0Nで拒否、連続幾何4件NG。','- 分離方向への反射速度を入力した実姿勢法線投影3ケースは負法線力積の強制接触を拒否。1D閉形式4ケースと合せ7/7。','- R25の受動衝突・全対応時刻角度差、R24厳格仕事NGを保持。','- 選択8ファイルの独立再実行SHA完全一致。','','![力積・角運動量比較](r26-impact-comparison.png)','![縮約回復のみ](r26-reduced-recovery.png)','','次工程：18DOFを瞬間速度だけでなく実幾何・独立姿勢・接触角の時間積分へ延長する場合、足部の回転・接地/離地・摩擦とモデル全体の角運動量保存を同時に検証。元15DOFの不成立を消さない。'])
p=D/'README.md';s=p.read_text().split('\n## 計算結果')[0];p.write_text(s+'\n'.join(out)+'\n')
