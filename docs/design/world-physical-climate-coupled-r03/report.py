"""Generate Japanese decision report from exact comparison and original evidence."""
import json,csv,pathlib,sys
P=pathlib.Path(__file__).resolve().parent
r=json.loads((P/'comparison.json').read_text()); c=r['cases'];m=r['matched_comparisons']
assert all(x['status']=='completed' for x in c.values()), 'Not all original cases completed; do not regenerate completed report.'
rows=list(csv.DictReader((P/'island-screening.tsv').open(),delimiter='\t'))
def region(name):
 rr=[i for i in rows if i['case']==name and i['island']=='南凪本島']
 if not rr:return '未完了'
 return f"気温 {min(float(x['air_C']) for x in rr):.2f}〜{max(float(x['air_C']) for x in rr):.2f}℃、降水合計 {sum(float(x['rain_mm']) for x in rr):.1f}mm（{sum(int(x['days_sampled']) for x in rr)}日）"
s="""# LIVS 全球気候物理 R03｜湿潤大気・海流・海氷の連成候補
**数値実証を実行。正式気候は不合格・本制作未承認。** 水・塩・顕熱の閉じた輸送は成立したが、全運動エネルギーを含む物理、沿岸の格子依存、地域気候、周年平衡は未達。177国の地形・歴史・365日世界、南凪諸島の目標は変更しない。

## 起点と境界
- GitHub通常枝 `codex/livs-native-engine`、固定起点 `a7c8eccba2615eb561ce72b9718bdabce519504f`。[全設計・採用・技能・原本](../world-design-recovery-2027-01-01/README.md)、[R02/R05](../world-design-recovery-2027-01-01/workspace/livs-physical-climate-r02/README.md)。
- 世界半径1,250 km、23.4°、1世界日86,400秒、365日、12ヶ月・7日週。実時間185分で世界1日というゲーム設定は物理積分とは別。南凪本島の目標17.5〜28.5℃・年1,700mmを維持。
- 元の1500×3000地形から等面積粗格子へ集約。候補は15×30=450セル、30×60=1,800セル、年試算10×20=200セル。前回の75×150=11,250セルより粗い。国別気候は数値投影であって局地観測ではない。

## モデルの変更
- R05の放射、有限水・塩・氷エンタルピー、25m海洋混合層、150m深層、湖と陸水の台帳を継承。大気は乾燥列質量と水平運動量、顕熱、水蒸気の共有面輸送を追加。気圧勾配と回転・抵抗を運動へ接続。
- 海流は海面変位勾配、風応力、回転・抵抗の運動更新。液水・塩・顕熱の移流と、海氷・氷エンタルピーの移流を分け、相平衡を再構成する。湿潤大気→海流→海氷の連結が実際に動作する。
- ただし風応力は一方向・海氷速度は近似。大気の圧力仕事、運動エネルギー、位置エネルギー、相変化の厳密な状態方程式の総合保存は未連成。上層大気・深層海流・密度成層・潮汐・細い海峡・河川別流入は未解決。R05拡散は同条件比較のため維持し、新移流と混ざる二重輸送の感度は別検証が必要。旧診断風残差は新運動量の合格証拠にしない。
- [事前契約](CONTRACT.md) / [輸送原本](transport.py) / [R05派生計算](coupled.py) / [比較](compare.py)。

## 同条件実測
| ケース | 日数 | 格子 | 放射収支 W/m² | 平均気温 ℃ | 陸降水 mm | 海氷最大 m | 状態 |
|---|---:|---|---:|---:|---:|---:|---|
"""
for name,x in c.items():
 if x['status']!='completed':s+=f"| {name} | — | — | — | — | — | — | 未完了（ログ保存） |\n";continue
 a=json.loads((P/f'{name}-audit.json').read_text());p=x['period']
 s+=f"| {name} | {x['days']} | {x['H']}×{x['W']} | {p['net_TOA_Wm2']:+.3f} | {p['air_C']:.3f} | {p['land_rain_mm']:.2f} | {a['max_sea_ice_m']:.3f} | 数値完走・気候未採用 |\n"
s+="""
8ケースは合計881世界日を完走。年間連成は放射 +7.615 W/m²（±1未達）、年の海氷融解39.35・凍結126.34 kg/m²海域、差+86.99 kg/m²、最大厚4.634m（無連成0.949m）。年1の蓄積を季節的平衡と扱わない。連成が年放射を改善したとは言えない。

短期は年間合格の代用不可。旧年5→6の気温RMS≤0.2℃、年放射収支±1W/m²、2年目の刻み・格子感度、6年目の暖冷差、南凪の季節・独立比較をそのまま維持。
"""
for key,label in [('transport_effect','連成の効果・同じ30日'),('half_time','刻み半減・30日のみ'),('resolution','格子細分・30日のみ'),('warm_cold','暖冷開始・30日のみ'),('annual_transport_effect','粗い365日の連成有無')]:
 if key in m:
  v=m[key];s+=f"- {label}：大気RMS {v['air_C']['rms']:.3f}℃、海面温度・共通湿面積RMS {v['sea_wet_area_weighted_RMS_C']:.3f}℃、降水差 {v['land_rain_mm_relative_percent']:+.2f}%、流出差 {v['land_runoff_mm_relative_percent']:+.2f}%。\n"
s+="""
- 30日の刻み半減は大気0.092℃・降水4.50%・流出0.55%差。旧閾値の短期スクリーニングは通るが、年間や2年の収束は未確認。
- 格子細分の海面温度単純RMSは3.304℃（海陸マスクの違いを含む）。共通の海面面積で重みづけしても0.461℃。**最大海流速度 0.417→6.456 m/s、海面変位 1.003→12.356 m**：地形の部分水面・圧力勾配・長期の連成が格子に依存。輸送が起きたことと海流の現実性は別。
- 南凪は強制補正しない。WARM15の30日と既定1月目標の比較は気温4.81℃（目標17.5℃、31日完全月と混同しない）。\n"""
for name in ('ANNUAL10','ANNUAL_OFF10'):
 s+=f"- {name} 南凪本島：{region(name)}。\n"
s+="""
[全比較JSON](comparison.json) / [3島投影](island-screening.tsv) / [177国の年投影](country-annual-screening.tsv)。後者は国名・国境の修正でも食料供給採用でもない。

## 別治具の実証と因果の切り分け
1. [輸送6条件](fixture-results.json)：静止一定場、気圧応答、湿潤輸送、海氷移動・沿岸閉境界、無風対照、CFL拒否が6/6 PASS。顕熱のみの台帳誤差は10⁻⁶ J/m²程度（旧0.01以下）、水・塩・乾燥空気質量も数値上保存。力学全エネルギーは別。
2. [総エネルギー音波治具](total-energy-fixture.json)（[コード](total_energy_fixture.py)）：乾燥空気・水蒸気・運動量・圧力仕事と全エネルギーを保存する周期1次元の候補。64→128→256格子で波の正規化RMS誤差0.188→0.101→0.0525。最大相対保存誤差4.37×10⁻¹⁶。球面・凝結・海洋へは未接続。
3. [相互風応力治具](stress-exchange-fixture.json)（[コード](stress_exchange_fixture.py)）：大気・海水・海氷間の作用反作用、摩擦で失われた運動エネルギーを熱として戻す。全運動量/総熱の台帳、静止対照、刻み半減の差の減少を確認。未校正の線形係数。
4. [無風海面波](ocean-wave-fixture.json)：同じ実地形の局所水面摂動0.1m、24時間。15→30格子・刻み半減でも機械エネルギー初期値超過なし、最終比0.21前後。単純な無加力波は破綻原因と断定できない。
5. [一様風10m/s](ocean-wind-fixture.json)：1日、他の放射・水収支なし。最大海流0.529→1.215m/s、30格子でも刻み半減1.214m/s。速度最大点の海面比率0.487→0.110に移る。沿岸曲がり・水域の粗い面積/運動量取り扱いの感度を再現。速度に上限を付けて隠さない。

6. [面配置の別候補](staggered-ocean-fixture.json)（[コード](staggered_ocean_fixture.py)）：セル中心から面速度へ変えた線形治具。同じ無風波のエネルギー初期値超過なし。1日風負荷で最大中心再構成流速0.452→0.910m/s（30格子刻み半減0.910）、水位振幅0.516→0.587m。元方式よりピーク低減したが格子依存が残る。速度定義の差、回転補間、均一25m水深を含むので採用不可。

## 次の最適な物理開発（おすすめ）
A. 総エネルギー流束（乾燥空気、水蒸気、熱、運動、位置エネルギー、圧力仕事）と湿潤熱力学の保守的結合を球面へ拡張。空気・水・氷の作用反作用と摩擦熱を、同じ熱収支へ接続。
B. 海面高さ/水平運動量は全水深・海底地形・沿岸共有面を連成できる波動安定なスタッガード格子/半陰解法候補で実証。混合層の水量は全水深の自由表面と分離、細い海峡・部分水面の幾何を集約だけで消さない。
C. A+Bの一体化後、同じ30日→365日→暖冷6年、75×150→150×300で既定ゲートを再試験。南凪・他の国への物理地域気候、供給はその後。並行して実行高速化（独立比較で差なしを確認）。旧判定の緩和や地域別調整はしない。

## 再現・原本・一次参照
- Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0。Linux CPU。実機Windows試遊とは別。 [再現スクリプト](reproduce.sh)（リポジトリ内で `bash reproduce.sh`）。
- 数値出力・ログ・図の正確なZIPをbase64分割（GitHub contents APIでの保全）。[復元](restore_results.py)で展開前のZIP SHAを照合し、artifacts-*.json内のメンバーSHAも検査可能。[遠隔検証](verify_remote.py)。PNG比較図はplot-evidence原本。
- [ClimaAtmos 総エネルギー保存](https://clima.github.io/ClimaAtmos.jl/dev/conservation/)、[湿潤方程式](https://clima.github.io/ClimaAtmos.jl/dev/equations/)、[MITgcm SEAICE](https://mitgcm.readthedocs.io/en/latest/phys_pkgs/seaice.html)。方法の一次参照。LIVSの大気組成・重力・海流・地域気候の観測校正ではない。
- 全合格ではないため正式スキル認定・食料供給再採用・本制作再開・世界地形変更は行わない。前回の未達と今回の不合格は引き継ぐ。
"""
(P/'README.md').write_text(s)
