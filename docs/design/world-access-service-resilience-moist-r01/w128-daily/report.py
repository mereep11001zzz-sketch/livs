from pathlib import Path
import json,gzip,collections,hashlib
P=Path(__file__).parent; B=P.parent
r=json.load(open(P/'comparison.json'));m={a['tag']:a for a in r['rows']}
order=['baseline','route-only','facility-only','facility-all-consent','combined','combined-all-consent','baseline-power','combined-power','baseline-water','combined-water','combined-clinic-reserve']
names=['W127厳格勤務基準','経路改善のみ','買い物・診療先再選択のみ','全役割合意の感度（施設のみ）','統合・通常','全役割合意の感度（統合）','基準停電','統合停電','基準断水','統合断水','断水・診療用水予約']
lines=['# WORLD128 同じ生活需要・勤務で経路・サービス・供給を再生','',
'**条件付き設計候補、実運用・建築・正式採用の証明ではない。** W127 combined-exact-only をバイト完全一致で再現。6地区9,779人、7,414往復要求、264元コホート、stepfree733人、376職員IDを保持。各職員の勤務先・開始/終了・休憩・技能・出発分まで同一。住民の活動・出発/帰路予定・身体条件・人数を変えない。施設候補は本人選択/合意を仮定し、非職員のみ、同役割/元コホート/人数/身体別内訳を照合。買物・診療以外の就業/教育先変更は関係者合意が必要な感度条件に隔離。','',
'|条件|帰宅|経路なし|施設待ち|帰路待ち|職員到達|定刻|職員帰宅|全経路待ち 人・分|職員充足 施設・分|稼働可能 施設・分|中断在席 人・分|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for k,n in zip(order,names):
 a=m[k];t=a['totals'];g=a['gates_minutes'];lines.append('|'+n+'|'+'|'.join(str(t.get(k,0)) for k in ['home_returned','out_no_path','out_facility_queue','return_edge_queue','staff_reached','staff_on_time','staff_home'])+f"|{t['all_edge_wait_person_ticks']/12:.1f}|{g['staff_gate_ticks']:.1f}|{g['service_gate_ticks']:.1f}|{g['public_service_interruption_person_ticks']:.1f}|")
lines+=['','## 結果・トレードオフ','',
'- 2つの非電動地形候補はN18 51件、N25 20件の経路を回復。N21 37件は地形・接続条件を緩めず保留。個体別経路の工学的成立・建設・避難は未確定。残留施設待ちは元の238件から188件へ。通常統合で増分121件、低下0件（原コホート集計）。帰宅未完は225件。',
'- 職員回復18人（351→369）。ただし通常定刻349→339、両方で到達する職員の遅延合計784.25分、最悪37.75分。実通過のみの経路待ち108,379→193,727人×5秒。新規通過・目的地移動の交通競争が生じ、全員の改善ではない。施設・勤務時間を維持しても自由時間が完全に維持されたとは言えない。',
'- 全役割合意感度では7267帰宅（＋199、残147件）だが、定刻332・経路待ち231,834人×5秒。本人・雇用・教育の合意を得ず採用しない。',
'- 停電は統合で7177帰宅（通常より12減）、定刻263、帰路待ち8件。基準停電は7068帰宅、定刻289。停電通常比較で総交通待ち534,553人×5秒、職員充足7721.7施設分、より大きい負担。停電時の代替経路動的再選択や現場退避は未実装。',
'- 断水は既存量・同一外部供給のまま7186帰宅、通常より3減。診療に限った反応型水予約では7189帰宅、実職員充足と給水両条件を満たす診療時間 N18 720→1080、N21 765→1080施設分。とはいえ在席中断人・分は58,711.8→60,796.8、非診療の窓にも影響するので非常時優先順位候補であって全面改善ではない。医療の実アウトカム未計算。',
'- 施設待ちは当日受入不能、帰宅はモデル日内往復成立。受入時間を実サービス生産・健康改善と同一視しない。待ち人時間は実際に通過した人のみ、未到達者を含まない。中断在席人時間は閉鎖中の既存活動者の累計でサービス実損失とは別。','',
'## 検証・再現','',
'原本構造を同名フォルダに復元し、圧縮を展開して親から sh w128-daily/run.sh。audit.pyは全SHA・実職員イベントから勤務充足・供給窓、乗降上限・方向周期・停電通過を独立に検査。compare.py は元コホート別・役割別・身体条件別人数、職員IDを照合。cohort_audit.py は個別職員の勤務/出発/勤務地完全一致、元コホートごとの帰宅増減、到達遅延を照合。test_events.py は元4条件に加えて異役割、人数、身体別、元施設、勤務者の改変試験を拒否。']
(P/'README.md').write_text('\n'.join(lines)+'\n')
# Exact provenance of all independently audited runs.
aud=json.load(open(P/'audit.json'));d={}
for q in aud['results']:
 for path,sha in q['source_sha256'].items():
  assert path not in d or d[path]==sha;d[path]=sha
(P/'source-provenance.json').write_text(json.dumps(d,indent=2)+'\n')
print({k:sum(r['validation'][k] for r in aud['results']) for k in ['hubs','facility_ticks','staff_events','station_events','lift_departures']})
