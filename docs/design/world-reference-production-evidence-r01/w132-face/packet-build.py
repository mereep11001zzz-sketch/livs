import csv,json,collections
from pathlib import Path
p=Path(__file__).resolve().parent
src=p/'source/docs__design__human-liv-individuality-r01__vr01-vr02-reference-r01__face-axis-review.csv'
rows=list(csv.DictReader(src.open()))
# shared packets, not one image per axis
packets={
'F01':('全頭・髪なし','頭蓋＋下顎＋首・頭皮','正面/左右真横/背面/上下/左右35°','正中・眼窩横断・後頭/後頸','頭長/頭幅/頭高、顎/頬・後頭の奥行、輪郭','同一頭部ID、縮尺、耳と後頭を隠さない'),
'F02':('全頭・支持構造','頭蓋骨、眼窩、鼻骨、上顎、下顎、頸、耳支持・軟組織','正面/左右側面/下/35°、骨・皮膚切替','正中、冠状、水平、眼/耳/顎傍矢状','支持体〜表皮の距離、各座標・接続ID','別画像の骨を重ねず同一原本; 空洞別'),
'F03':('眼球と眼窩','眼球/角膜/虹彩/強膜、眼窩、周囲脂肪・眉稜','正面/左右35°/左右真横/上下局所','両眼水平・両眼冠状・各眼球中心傍矢状','見える虹彩上下縁、瞳間、眼球と眼窩中心・奥行','色/陰影/まつ毛無しでも別組織を検査'),
'F04':('まぶたと眼角','上・下瞼縁/瞼板/皮膚折れ/内外眼角/涙袋/涙溝/頬/支持体、まつ毛別','正面/左右35°/真横/斜め下・上/閉眼','内・中央・外の3傍矢状＋瞼縁に沿う接線断面','瞼開口/弧、折れ幅・高さ、眼球被覆・間隙・厚み、法線、涙袋の隆起と涙溝の凹み','瞬き閉→開、眼球回転、上瞼・下瞼、目頭と目尻を別; 無理な隙間/交差を禁止'),
'F05':('眉稜・鼻頬','眉稜/眉間/鼻根/鼻梁/鼻尖/鼻翼/鼻柱/鼻孔/頬骨/頬部/人中','正面/左右35°/真横/鼻底/斜め上','鼻正中、左右鼻翼、眼窩→頬の複数連続断面','鼻根高さ・鼻翼/鼻柱への接線、鼻孔通路、頬の張り/凹部','暗点だけを鼻孔と解釈しない; 眉毛は別の表面・毛'),
'F06':('口唇・顎','上唇/下唇/赤唇境/口角/人中/オトガイ/顎角/歯列/舌/口腔','正面/左右35°/真横/下/口開き','正中・左右口角、上下唇断面、両顎頭','唇厚/上下巻込・閉鎖、口腔の独立、歯列とリグ相対位置','発話・笑い・咀嚼; 固定上顎と下顎の両顎頭並進＋回転'),
'F07':('耳介と耳根','耳輪/対耳輪/耳珠/耳甲介/耳垂/耳根/耳道/頭皮','左右個別正面/外側/後ろ/下/上35°','耳介水平層、耳根縦横、外耳道中心線垂直','耳輪/耳垂の位置差、耳甲介深さ、耳根面連続、独立空洞','髪に隠れた耳輪は推測; 見える耳垂を一律移動しない'),
'VR04':('機能状態','同一頭部の皮膚・筋/関節・眼球・口腔','全頭/局所の静止と連続、法線・単一材','各動作の開始/中間/終点・接触断面','眼瞼閉鎖、眼球回転、発話/咀嚼・表情、変形量','静止画の再生成で動作にしない、リグ実測'),
'VR05':('局所差/A/B','同一原本、1パラメータ＋組合せ','全方向共通撮影・局所拡大','編集対象と外周の連続断面','対象変化・非対象不変・左右独立・ held-out','体格/年齢/個体IDの意味保持'),
'VR06':('毛髪と頭皮','生来髪質/生え際・毛流/頭皮','髪なし合格後に同姿勢髪あり、前後左右上下','生え際・頭皮/耳/首の境界','接触・遮蔽・毛束の連続、形状を隠していない','毛髪自体の造形・物理・材料は別ゲート')
}
assert len(rows)==117 and len({r['axis_id'] for r in rows})==117
for r in rows:
 for k in r['next_packet'].split('/'):assert k in packets
 r['w132_packet_gate']='NOT_RUN_REAL_3D'
 r['w132_required_bundle']='固定ID/版・校正カメラ・中立単一材+反転光・原画角(可視のみ)・断面+単位・1軸編集前後・再読込'
with (p/'face-117-crosswalk.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with (p/'reference-packets.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['packet','target','components','views','sections','measurements','fail_condition','status','existing_2d_or_structure'])
 for k,v in packets.items():w.writerow([k,*v,'NOT_RUN_REAL_3D','既存採用原画/補助図/頭部定量/旧R09を用途別に参照、同一原本の最新版比較なし'])
status=collections.Counter(r['reference_status'] for r in rows)
(p/'packet-results.json').write_text(json.dumps(dict(axis_count=len(rows),unique=len({r['axis_id'] for r in rows}),packet_count=len(packets),reference_status=dict(status),game_pass=0,real_3d_axis_pass=0),ensure_ascii=False,indent=2)+'\n')
