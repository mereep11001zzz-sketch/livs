from pathlib import Path
import json,hashlib
P=Path(__file__).parent
r=json.loads((P/'summary.json').read_text());c=json.loads((P/'checks.json').read_text())
rows=sorted(r['runs'],key=lambda x:(-x['h'],x['method'], -x['dt']))
lines=['# WORLD127 | 水分輸送と相変化の解像度・時間刻み比較','', 'W126の3.2km×1.6km領域・14.4秒、同じ密度/圧力、速度4倍、初期f=.015+.012cos(2πx/L)、上下剛壁・水平周期を保持。降水・雲微物理・気候ではない。W126の100m donorは固定成果を再読込し、200m donorは再計算した。他のケースは新規計算。', '', '## 輸送差の候補', '水分率のみMC制限付きMUSCLに変更し、総質量流束・乾燥質量分割・総E・相平衡を同一保存系のまま保持。面のfが[0,1)を外れた場合および段階状態が無効な場合その1ステップ全体を元のdonor-cell流束で再計算する。状態のクリップは行わない。強い水分勾配に対する今回の試験では正値を維持したが一般的な陽性保証ではない。相判定はW125の非線形固定体積EOS。温暖側だけNewton高速化、不成立なら原本を実行する。速度等のMUSCLやHLLC音速は不変。','', '|格子 m|dt s|方法|凝結 kg/m|蒸発 kg/m|正味凝結 kg/m|保存誤差|','|---:|---:|---|---:|---:|---:|---:|']
for q in rows:
    lines.append(f"|{q['h']}|{q['dt']}|{q['method']}|{q['cond']:.6f}|{q['evap']:.6f}|{q['net']:.6f}|{q['conserved_relative']:.3e}|")
lines+=['','正味凝結は実際の蒸気全量の減少。凝結と蒸発の別々の累積値は共有相流束を引いた離散残差（数値混合も含む）であり、実測雨量や雲の凝結速度と同一視できない。','', '## 初期離散化・非線形平均','25mの同じ保存状態を厳密に平均して親格子でEOSを解くと、保存総量は同一でも診断蒸気量に差が出る。W126初期値の水平点サンプルは左端基準なので、粗細格子の位置合わせ自体にも差がある（位置ずれと非線形平均を含む）。','', '|格子 m|native蒸気量−25m kg/m|保存量平均後蒸気量−25m kg/m|保存誤差|','|---:|---:|---:|---:|']
for x in r['initial_projection']:
    lines.append(f"|{x['h']}|{x['native_minus_ref']:.6f}|{x['projected_minus_ref']:.6f}|{x['conserved_projection_rel']:.3e}|")
lines+=['','## 判定','- 乾燥 W125 Bとの1200ステップ(54秒)の全状態差は厳密0。','- 2048混合状態（205–345 K）の試験で原本とのT誤差最大'+str(c['eqerr'][0])+' K。面圧力逆変換の温度差最大'+str(c['mixerr'][3])+' K。','- 0 ↔ 0.035の水分率で120ステップ、最小水分量0・保存誤差'+str(c['sharp_conservation'])+'、donor fallback '+str(c['sharp_fallback_steps'])+'回。','- 同一dt比の3格子で符号が同じかつ50m−100m差が50m正味の10%以内かつ差が減少する、限定の収束判定。物理妥当性を証明するものではない。']
for k,v in r['grid'].items():
    lines.append(f"- {k}: net {v['net']}、差 {v['coarse_diff']:.3f}→{v['fine_diff']:.3f} kg/m。限定収束判定 {'PASS' if v['pass_convergence'] else 'FAIL'}。")
for k,v in r['timestep'].items(): lines.append(f"- {k}m 時間刻み半減の正味差 {v['abs_delta']:.6f} kg/m。")
lines += ['- 正味だけが限定ゲートを満たしても凝結・蒸発を個別に収束したとはしない。MUSCLの蒸発は100m→50mで16.476→11.893 kg/m（約27.8%減）。点ごとの流動・圧力・水分場の整合も別検証。','- 初期配置・数値混合・圧力再構成の寄与を完全には分離していない。50m時間刻み半減は未実施。初期条件の完全共通化、より細格子、接触面での平衡圧力維持、沈降・雲・放射との接続が残課題。','','## 再現','python check.py、python initial_diagnostic.py、python run.py <grid_m> <dt_s> donor|muscl、python verify127.py、python spatial.py、MPLCONFIGDIR=/tmp/livs-mpl python report.py、python finalize.py。保存配列の初期・最終は独立EOSで再確認。100m donorのみW126固定配列・レポートを同梱。','']
(P/'README.md').write_text('\n'.join(lines))
files=[p for p in sorted(P.iterdir()) if p.is_file() and p.suffix in ('.py','.json','.npz','.png','.md') and p.name!='timing.py']
(P/'integrity-sha256.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in files))
print(len(files),'saved')
