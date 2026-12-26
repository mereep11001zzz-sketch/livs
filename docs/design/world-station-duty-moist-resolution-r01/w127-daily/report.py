from pathlib import Path
import json
P=Path(__file__).parent
r=json.load(open(P/'comparison.json'));m={a['tag']:a for a in r['rows']}
order=['baseline','staff-stagger','staff-only','queue-old-utility','queue-only','station-only','combined-matched-only','combined','combined-power','combined-exact-only','combined-exact']
names=['W126 基準','先行出発のみ','技能照合＋先行出発','待機拡張のみ（旧供給）','待機拡張のみ（新供給）','待機・通路拡張（新供給）','拡張＋技能照合','拡張＋技能照合＋先行','同条件停電','拡張＋勤務時刻厳密照合','同条件＋先行']
lines=['# WORLD127 同じ利用要求と勤務を持つ統合再生','',
'**設計候補、実運用・実建築・正式採用の証明ではない。** W126 の5秒刻みモデルのイベント機構をそのまま使用し、交通容量・勤務配置・供給データだけを入れ替えた。基準 gzip は W126 terrace75-normal と完全一致。6地区9,779人、7,414往復要求、264元コホート、stepfree条件733人、376職員ID・全地区/目的/コホート別の人数を固定。対象職員は元 WORK コホート内のみ。','',
'|条件|帰宅|経路なし|施設待ち|帰路待ち|職員到達|定刻|職員帰宅|全経路待ち 人・分|職員充足 施設・分|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for k,n in zip(order,names):
 if k not in m:continue
 a=m[k];t=a['totals'];g=a['gates_minutes'];lines.append('|'+n+'|'+'|'.join(str(t.get(k,0)) for k in ['home_returned','out_no_path','out_facility_queue','return_edge_queue','staff_reached','staff_on_time','staff_home'])+f"|{t['all_edge_wait_person_ticks']/12:.1f}|{g['staff_gate_ticks']:.1f}|")
lines+=['','## 解釈','',
'待機広場の拡張により乗降場の予約上限2人→候補容量5〜8人、共用通路360→720人/時を比較。キャビン8人・片道速度・25秒停車は保持し、拡張した面積の照明を供給モデルに入れた。前版の通路での超過保留は上流の物理スペースが未解決で、今版も上流保留の実空間・降車瞬間の実占有・施設入口と非常時対応は未検証。25秒停車は物理乗降試験未実施。有限の搬器・方向別周期・予約・停電ゲートだけを計算。','',
'職員早出は本人の自由時間を消費する。通常技能照合は64人で交換したが、個々の勤務時間・長さが変わり得るため感度候補。勤務時刻厳密照合は個人別勤務時間・休憩を保った上で比較する。別担当の計画時点での到着見込みと本統合実時刻は別。定刻は予定勤務開始までの到着であり、実際のサービス生産量ではない。','',
'全経路待ちは実際に通行・乗車した人について集計した待ち時間で、未到達の待ちを含まない。停電で同数が帰宅しても定刻や施設待ち・在席中の中断は悪化し得る。供給・職員・通行容量の三者を一致させることが必要。','',
'## 再実行と検証','',
'原本構造を同名フォルダへ復元し、圧縮JSONを必要に応じて展開、親フォルダから sh w127-daily/run.sh。audit.py は source SHA・全職員到着/退勤・技能充足と供給ゲートを独立に時刻別再構成し、全乗降予約、容量上限、方向周期、電力停止中の乗車不成立を検査。compare.py は元コホート・目的・身体条件別の完全同数及び勤務ID同一性を確認。test_events.py はW126の不成立4条件を再実行。すべて数値検証で、ゲーム操作・3D建築は別工程。','']
(P/'README.md').write_text('\n'.join(lines))
