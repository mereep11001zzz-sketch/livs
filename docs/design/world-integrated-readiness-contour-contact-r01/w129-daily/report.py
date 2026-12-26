from pathlib import Path
import json,gzip,collections,hashlib
P=Path(__file__).parent; B=P.parent
r=json.load(open(P/'comparison.json'));m={a['tag']:a for a in r['rows']}
order=['baseline','route-normal','historic-half','historic-full','historic-double','route-historic-double','baseline-power','route-power','announced-power','route-announced-power','baseline-water','route-water']
names=['W128通常・同一勤務基準','新しい非電動曲折路','前日平均待ち0.5倍','前日平均待ち1倍','前日平均待ち2倍','新経路＋前日平均待ち2倍','W128停電基準','新経路・停電','予告停電迂回助言','新経路＋予告停電助言','W128断水基準','新経路・断水']
lines=['# WORLD129 同じ生活需要・勤務で曲折路と混雑評価を再生','',
'**条件付き設計候補、実運用・建築・正式採用の証明ではない。** W128 combined / combined-power / combined-water の3基準をgzipバイト一致で再現。6地区人口9,779人、7,414往復要求、264元コホート、stepfree733人、376職員IDを保持。各職員勤務先・開始/終了・休憩・技能・出発時刻、住民の活動・出発/帰路予定・身体条件・人数を変えない。W128既存商店・診療所の代替は本人の選択成立を条件とする。新規職員は一人も追加せず、別担当の匿名求人不足台帳は現実に成立した雇用と区別する。','',
'|条件|帰宅|経路なし|施設待ち|帰路待ち|職員到達|定刻|職員帰宅|全経路待ち 人・分|職員充足 施設・分|稼働可能 施設・分|中断在席 人・分|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for k,n in zip(order,names):
 if k not in m:continue
 a=m[k];t=a['totals'];g=a['gates_minutes'];lines.append('|'+n+'|'+'|'.join(str(t.get(k,0)) for k in ['home_returned','out_no_path','out_facility_queue','return_edge_queue','staff_reached','staff_on_time','staff_home'])+f"|{t['all_edge_wait_person_ticks']/12:.1f}|{g['staff_gate_ticks']:.1f}|{g['service_gate_ticks']:.1f}|{g['public_service_interruption_person_ticks']:.1f}|")
lines+=['','## 結果・トレードオフ','',
'- 新しい受動的な曲折路の実再生で通常12件の経路回復、25件は残留。人員増なしで施設待ち188件は残留。実地形足元、安全、権利、施工と運用は別ゲート。新経路は歩行距離を短縮すると断定しない。',
'- 新経路通常は職員充足9,497.9→9,827.0施設分、中断在席25,251.3→17,211.3人分だが経路待ち193,727→197,609人×5秒。停電ケースの中断在席は58,215.8→70,329.1人分へ悪化。新経路の便益と追加移動・停電負担は区別する。',
'- 歴史重み2倍は経路キー179/506件の選択を変えたが、帰宅・定刻に影響なし、新経路ありの総待ち197,609→197,150人×5秒（約0.23%減）のみ。予告停電助言は経路変更0/506件、帰宅・待ちとも変化なし。限定的な反証として保存し、優先解とはしない。',
'- 前日平均実通過待ちを0.5/1/2倍（最大30分）で経路探索の重みとし、物理移動時間を上書きせずに感度比較。基準の日の集計のみ利用し、その日の将来到着は予知しない。時刻別・個人別の予測や実際の案内への追従は未計測。案内に従う候補の仮定である。',
'- 予告停電のあるリフトを終日避ける別路が存在し、経路スコア増分30分以内の場合に助言。開館前後の通常停止だけでは対象にしない。代替不能者は元経路と待ちのまま。突然停電時の現場退避・動的再計画ではない。',
'- 遅刻の物理移動下限は、実経路の5秒刻み歩行と実リフト移動を計上し、予定運転待ちと列待ちを除く。実移動から下限の差は時刻待ち・列処理等であり、個別の原因とは断定しない。通常定刻340/371、遅刻31人のうち下限だけで遅れる人は0。停電時の遅刻107人、時間差の大幅累積を確認。予定勤務変更は行わない。',
'- 帰宅は往復成立のモデルであり実際の教育・雇用・診療成果とは異なる。新規雇用は確証なし、供給容量や技能閾値を緩和しない。','',
'## 再現・監査','',
'同名の先行原本を復元、gzip展開後、親から sh w129-daily/run_all.sh。audit.py は入力SHA、経路連続・許可プロファイル・実移動時間、勤務イベント、技能/供給ゲート、乗降上限・方向周期・停電通過を独立に検査。compare/cohort_audit は役割・身体・個人ID・元コホートと勤務時刻を照合。temporal.py は到着遅延の移動下限を再構築。test_events.py は勤務・供給・施設置換・歴史重みのガードを検査。']
(P/'README.md').write_text('\n'.join(lines)+'\n')
aud=json.load(open(P/'audit.json'));d={}
for q in aud['results']:
 for path,sha in q['source_sha256'].items():
  assert path not in d or d[path]==sha;d[path]=sha
(P/'source-provenance.json').write_text(json.dumps(d,indent=2)+'\n')
print({k:sum(r['validation'][k] for r in aud['results']) for k in ['hubs','facility_ticks','staff_events','station_events','lift_departures','routes','route_edges']})
