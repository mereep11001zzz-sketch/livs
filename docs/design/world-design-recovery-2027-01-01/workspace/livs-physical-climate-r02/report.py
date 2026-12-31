from pathlib import Path
import json
P=Path(__file__).resolve().parent; B=P.parent
a=json.loads((P/'final-audit.json').read_text());stats=a['statistics'];m=a['matched_comparisons'];cases=a['cases'];f=a['fixtures']
lines=['LIVS｜大気・海洋・海氷の物理モデル改良 R02（実装候補R03–R05）','2027-01-01｜177国・365日制を維持した設計候補／数値実証','正式な全球気候採用：なし。製品認定・食料供給再計算：なし。','',
'■ 今回の結論','旧R01の氷が有限水量を超えて発生する不合格を、塩量と液水・氷量が保存される状態モデルへ修正した。海氷の融解・再凍結が発生する。旧候補の温度を固定する方法は使っていない。','一方、全球湿潤大気の運動量、海洋の三次元流れ・温塩循環は独立検証に留まり、地域気候や放射平衡には未達が残る。新しい計算値は次の比較の候補であり、基準採用ではない。','',
'1｜固定条件・検証範囲','半径1250km、177国、元の1500×3000等面積地形。新候補11,250気候区画（75×150）と45,000区画（150×300）の比較。地形は変更なし。世界時24h、365日、4季・12月・7曜日、実時間185分/日。物理計算は世界秒。','R03（初期固定灰色層）、R04（水蒸気光学深さ・バルク蒸発）、R05（放射反射見直し）の3段階。R03/R04は過冷却で途中停止し、ログを資料に含めた。R05の反射・放射率は全球平均エネルギー参照から設計した候補であり、国別の気温に合わせた補正なし。','',
'2｜物理状態と保存則','大気は上下2層、地面、海・淡水湖、深層を別の熱容量で更新。日射、長波放射、顕熱、潜熱、土壌水、雪を同じ保存台帳へ。長波は各層の上下への放射を対向符号で扱う。','氷相：M=液水量+氷量、S=塩量（氷は淡水と近似、塩は液相へ）。Tf=-54 S/M_liq ℃。H=(c_liq M_liq+c_ice M_ice)T-Lf M_ice。H・M・SからM_liqとTを解き、有限質量の相変化を行う。淡水は完全凍結後、氷の顕熱で冷却。塩濃度80g/kgの仮境界を超えた試算は停止する。厳密なTEOS-10熱力学は未実装。','海の25m混合層の下に有限150m深層を置き、差温に応じた内部熱交換を行う。氷面温度は日射・長波・顕熱・氷の伝導を釣り合わせる。液水の水平熱/塩交換は保存ペア。淡水湖は10mの別熱・水状態。','球面の実寸共有面と距離を基に、陰的な熱と水蒸気の拡散を処理する。診断の圧力・コリオリ・抵抗の釣り合いは蒸発交換に使用。気圧・風・海流のフル運動量解ではない。','海に陸域流出の総量を戻すことで全球水収支を閉じるが、各河口からの淡水・塩収支・栄養流入は未接続。','',
'3｜数値試験と比較結果','独立部品テスト: '+str(a['unit']['pass'])+'/'+str(a['unit']['total'])+'（相・塩・熱・球面拡散・風釣り合い・氷面根・灰色放射）。','R05完了ケースは以下。年数が違う値は同年比較ではない。']
for c,s in stats.items():
 y=s['year_end'];lines += [f"{c}：{s['years']}年、{s['completed_steps']:,}step。大気{y['air_C']:.3f}℃、陸面{y['land_C']:.3f}℃、海水{y['sea_C']:.3f}℃、平均海氷厚{y['sea_ice_m']:.5f}m、陸域降水{y['land_rain_mm']:.2f}mm、流出{y['land_runoff_mm']:.2f}mm。",f"  年放射収支{y['net_TOA_Wm2']:+.3f}W/m²（±1基準）。前年度大気面RMS差{y['year_air_RMS_change_C']:.3f}℃（6年目は0.2以下を候補）。海氷融解/凍結 {y['gross_ice_melt_kg_m2_ocean']:.3f}/{y['gross_ice_freeze_kg_m2_ocean']:.3f}kg/m²海域。",f"  全step最大海氷厚{s['max_actual_ice_thickness_m']:.4f}m、塩分最大{s['max_salinity_gkg_candidate']:.4f}g/kg。step熱残差{s['max_step_energy_error_Jm2']:.6g}J/m²、水残差{s['max_step_water_error_mm']:.6g}mm、塩残差{s['salt_residual_kg_m2']:.6g}kg/m²。季節開水面と氷を持つ候補{ s['seasonally_open_and_ice_cells']:,}区画。"]
lines+=['','前段の途中停止：']
for k,rr in a['prior_stopped'].items():
 if rr:
  y=rr[-1];lines.append(f"  {k}: 年{y['year']}まで（途中停止、未完）。大気{y['air_C']:.2f}℃、年放射収支{y['net_TOA_Wm2']:+.2f}W/m²。")
 else:lines.append(f"  {k}: 年間結果なし、早期停止。")
lines+=['','同一年齢の対応比較（数値差で判定。実気候の合格ではない）：']
for n,x in m.items():
 lines.append(f"  {n}: 大気面RMS差{x['air_C']['rms']:.4f}℃、海水面RMS差（全格子）{x['sea_C']['rms']:.4f}℃。")
 if 'numeric_sensitivity_pass' in x:lines.append(f"    全球陸域降雨差{x['rain_relative_change']*100:.3f}%、流出差{x['runoff_relative_change']*100:.3f}%。初期スクリーニング {'通過' if x['numeric_sensitivity_pass'] else '未達'}。")
 if 'finite_initial_state_sensitivity_pass' in x:lines.append(f"    海域重み付きRMS差{x['sea_weighted_RMS_C']:.4f}℃。暖冷初期の差の基準 {'通過' if x['finite_initial_state_sensitivity_pass'] else '未達'}。年放射平衡と地域性は別。")
lines+=['','4｜大気と海流の運動量の独立検証',f"海流：ミナシロ周辺の元の海深（449海区画、169.11–9362.95m）を用いた深さ積分の線形回転浅水式。2世界日、20秒と10秒、静止・風応力・逆風・コリオリ符号比較の5条件。閉辺流速0、相対体積残差最大{f['region_ocean']['mass_relative']:.3g}。刻み差の海面RMS{f['region_ocean']['dt_half_eta_rms_m']:.3g}m、速度RMS{f['region_ocean']['dt_half_velocity_rms_mps']:.3g}m/s。全球海流や黒潮相当の観測校正ではなく、局所コアの限定実証。",f"大気：75×150の等面積球面、8km等価水柱の線形乾燥浅水式、6世界時間、静止・圧力波・時間刻み半減・回転なしの4条件。相対体積残差最大{f['global_dry_atmosphere']['mass_relative']:.3g}、6秒→3秒圧力波等価水柱RMS差{f['global_dry_atmosphere']['dt_half_eta_rms_m']:.3g}m、速度RMS差{f['global_dry_atmosphere']['dt_half_velocity_rms_mps']:.3g}m/s。回転なしとのRMS差{f['global_dry_atmosphere']['rotation_effect_eta_rms_m']:.3g}m。乾燥浅水の数値確認、現実の気圧場・湿潤大気の再現ではない。",'元の純粋な流線関数の候補より、力学の部品から進められるようにした。今後は独立の質量・運動量・熱・塩の輸送場を全球の気候へ連結する。','',
'5｜177国・南凪の地域気候候補']
for c,s in cases.items():
 if 'island_core_min_max_C' in s:lines.append(f"  {c}: 177国×12月={s['country_month_rows']}行。南凪本島 月平均最低/最高{ s['island_core_min_max_C'][0]:.2f}/{s['island_core_min_max_C'][1]:.2f}℃、年降雨{ s['island_core_annual_rain_mm']:.2f}mm。")
lines+=['南凪の既存目標は17.5–28.5℃、年雨1700mm。目標・地形・文化は変更せず、モデルの地域性不足と判定する。降水・温度・土壌水の数値場を作ったが水源実物/植物生育/漁業資源量は未認定。','',
'6｜次の採用ゲート','A. 湿潤大気の乾燥空気質量、上下層の圧力・温位・風の運動量・コリオリ・降水潜熱・地形上昇を同じ有限体積系に結合。熱拡散係数160000m²/sは候補。小半径のため地球相当の混合係数でも過度な均熱化があり得る。係数を物理的な流速、渦長さ、回転・層厚・対流から評価する。','B. 海流は独立の浅水検証から全球の深さ積分流と海面勾配・風応力・回転を接続し、その上で密度・鉛直成層・塩分輸送の層を拡張。河川の流入口・湖と海を分ける。海氷の鉛直有限層・氷移動・塩氷の物性をTEOS-10等の一次参照と比較する。','C. 刻み半減・格子・暖冷初期値からの平衡、全球年放射収支±1W/m²、年5→6の大気面RMS0.2℃以下、地域季節・温度・雨量の設計目標を独立確認。閾値は後から緩めない。','D. 合格した気候から河川・地下水・湖・水利、動植物・生態系、収量と飼料、冷凍・配送、食料供給を再計算。旧98.046098%は条件付き食料計画として維持、新モデルで成立したとは主張しない。','',
'参照：NASA 全球エネルギー https://science.nasa.gov/earth/earth-observatory/climate-and-earths-energy-budget/','TEOS-10 https://www.teos-10.org/','NOAA 海氷形成・季節 https://www.pmel.noaa.gov/arctic-zone/essay_wadhams.html','climlab 球面拡散 https://climlab.readthedocs.io/en/latest/api/climlab.dynamics.MeridionalHeatDiffusion.html','MITgcm SEAICE https://mitgcm.readthedocs.io/en/latest/phys_pkgs/seaice.html','設計はLIVS独自の簡約数値候補、参照モデルや観測と一致したという認定ではない。']
(P/'LIVS-大気・海洋・海氷物理改良-R02.txt').write_text('\n'.join(lines)+'\n')
