# H02｜目・まぶた・目周りの可変設計 R01
2026-12-24 11:24–26 JST。本人「二重幅やまぶた、目の形など他も細かく変化」「全てそうするというより…細かくできるところはできるように」「左右差はBで」、D07 B。目的は個体差と直感的な詳細編集で、操作項目の数を増やすこと自体ではない。**32入力・目標・内部状態の候補**を[可変台帳](axis-ledger.csv)で分離した。32個すべてをプレイヤーに出す指示ではない。値域は未確定、実造形・UIは未実施。

## 1. 形と構造
- 目全体の位置・大きさ・縦横幅・傾きは通常直接編集の候補。詳細で目頭/目尻、上下瞼のカーブ・厚み、二重幅を内側/中央/外側で調整、内眼角のひだ、下瞼から頬のつながり、眉・睫毛の形/色/毛質。瞳や虹彩などは視覚に意味のある範囲で編集可能。眼窩/眼球/瞼板・挙筋腱膜・脂肪/支持/筋と接触は下位構造から自然に連動し、細部を全部操作させない。
- 一重・奥二重・二重は異なる人の固定パーツ貼替ではなく、折れ/皮膚被覆・支持位置・脂肪厚/分布等の解剖パラメータから現れる形。折れ目を線として描くだけでなく面の形と陰影を変える。見える二重幅は中立開眼時の瞼縁から見える折れの局所距離（正面投影値と断面の実距離を別に記録）。皮膚が覆う場合や折れが見えない場合は未観測/非可視とし、0mmという内部構造の意味にしない。内・中・外の三点は曲線全体を補う操作目標。フィットで互いに連動し、完全独立な任意の曲線を保証しない。
- D06 左右同時編集は元の非対称性を保持する相対的な変更を基本とし、片側を選択して微調整。片側の入力が反対側へ無断伝播しないこと。両側の同時編集が成立しない場合は理由/適用候補を示し、片側だけ無言で制限しない。
- D07 通常の3D直接操作→ズーム・部位選択→詳細の候補/操作。D04/D05で候補は同一本人の独立入力から実3Dを生成し比較＋即時プレビューする構想。通常/詳細/生成内部/状態変化の役割を分ける。家系・年齢・元個体性と解剖成立域を守る。

## 2. 比較と画像（すべて制作条件、未合格）
各独立編集軸の下限/基準/上限と複合形、左右差、目頭・目尻から鼻根、頬骨/下瞼頬接続、皮膚と眼球の位置。原画B男女の顔を作風の基準、原画で見える正面と補完候補を区別。眼だけの局所図（正・左右・斜・上/下、眼瞼と眼球の矢状/横断、層）。一重/奥二重/狭幅/広幅・折れ目曲線の相違は同じ独立原本で他入力を固定して比較。眼の幅/高さ/角度、厚さ/折れ、目頭内側の被覆などの軸を単独比較後、意味のある複合テストを選ぶ。非成立ケースは説明を返し前の正当状態を保持。最低2つの独立成人個体で入力前後を照合し、同じ顔に収束させない。候補画像は寸法・内部構造・単一3Dの証拠ではない。
- 表情・瞬目は個体の中立造形と別。瞼が眼球表面に沿って閉じ、上/下瞼接触、皮膚/角膜への不正な貫通、断面・厚み・局所法線の異常、瞬き後の同一中立復帰、目の上下視線への追従を実原本で確認。多状態の眼球・虹彩/瞳孔/眼の反射も独立確認。意図したまぶたのひだを一律スムーズで消さない。
- 直接編集/候補→ドラッグ・逆順経路が同一の最終入力なら同じ中立曲面/支持・個体差を保持する。取消・再実行・保存・ロード・LODで、目の左右差や非対象鼻/口/体格などを保存。画像の印象だけでなく、元の入力、曲線、接触、複数断面、固定カメラ比較、短い動作映像、性能を保存し独立レビュー。数値閾値は根拠・精度から事前確定。
- 各条件が成功するまで合格扱いしない。どこまで直接編集できるかは範囲を実測して決める。研究での平均値や被験者分類をLIVSの全個体・出生地・性格へ当てはめない。

## 3. 一次資料（根拠として参照、数値の転用ではない）
- [上まぶたの筋・筋膜の解剖研究](https://pubmed.ncbi.nlm.nih.gov/24450257/)：ひだは複数組織の連結で成立することの根拠候補。
- [一重と二重の超音波比較](https://pubmed.ncbi.nlm.nih.gov/26914446/)・[MRIと折れ目の形状](https://pubmed.ncbi.nlm.nih.gov/17891644/)：表面形状と内部組織を分離して調べる。特定標本の値を全個体の固定条件にしない。
- [三次元の瞼縁や折れの形態計測](https://pubmed.ncbi.nlm.nih.gov/31942303/)、[目周囲の2D/3D/直接計測比較](https://pubmed.ncbi.nlm.nih.gov/31809350/)：輪郭・折れ・位置を別に測定し精度を区別する。
- [自然瞬目の時系列計測](https://pubmed.ncbi.nlm.nih.gov/24481511/)、[三次元の局所軟部変化](https://pubmed.ncbi.nlm.nih.gov/38831063/)：動き、年齢や個体の形状・軟部との相互作用の検証参考。医学的診断や手術手技として使用しない。

## 上瞼折れの視覚候補 R01（生成補助図）
![男女の折れの可視性と幅の比較候補](eyelid-crease-comparison-r01.png)
原画B成人の目周囲を参照した8候補（M01/F01各4）。折れ線を無くす、被覆/狭い露出、中・広い露出の比較を意図。**男性は形の差が見えやすいが、女性の「NO VISIBLE CREASE」には薄い折れ線が残る。眼の開き、瞼縁/眉や皮膚質感が完全に固定されたことも証明されていない。** この画像は不完全な補完候補で、可変範囲・形状別の確定見本・実3Dの数値には使用不可。女性一重候補の実形状、閉眼/側面/断面、分離した各幅と厚み/眼角、同一原本の各軸・複合変形をCloudで再構築して比較する。原画の同一性を変えない。生成候補をユーザーへ直接送信済み、採用未承認。

## 12:04 JST｜独立H02 Cloud実制作の途中確認
[実Blender局所基準レンダー](https://github.com/mereep11001zzz-sketch/livs/blob/251f47b384db9b0bd3f364fcab7f8ba81f41f724/docs/design/livs-h02-eyelid-validation-r01/stages/coverage/F01-base-detail.png)・[折れが見えにくい候補](https://github.com/mereep11001zzz-sketch/livs/blob/251f47b384db9b0bd3f364fcab7f8ba81f41f724/docs/design/livs-h02-eyelid-validation-r01/stages/coverage/F01-mono-detail.png)を固定コミットから取得し、Git blob SHA照合。以前の画像生成候補と異なる実3Dの制作途中。折れの帯が局所で弱まることは確認したが目頭/眼球/瞼のつながり、上瞼の内側に残る段、厚み/睫毛、原画の自然な量感・色材質、一重の成立/機能の実証は未合格。目の拡大だけで全顔同一性を判断しない。元の原画と同じ倍率、局所断面、閉眼から開眼・視線、軸の単独/複合と2個体比較を続ける。別作業のG1 R08 [独立採点](https://github.com/mereep11001zzz-sketch/livs/blob/a0aa6284026bf6796e7bc6071ce779b726f18b10/docs/design/human-liv-g1-design-validation-r01/dv01/qa/review-r08-initial.md)では体幹の接続溝や目尻などに改善が一部あるが、男女外観とも不合格、目の局所も要修正。G1へH02実原本をそのまま移植しない。独立技術・入力/支持/曲面の確認として結ぶ。今回の2画像を本人に添付済み。

## 12:20 JST｜実測の再集計と独立局所→全身の座標契約（技術検証中）
- 独立H02：固定[再読込台帳](https://github.com/mereep11001zzz-sketch/livs/blob/ef4f1260644f33ceac47e0f1f09665f2175dce20/docs/design/livs-h02-eyelid-validation-r01/logs/inventory.log)では男女各8候補のBlender原本16点／各23オブジェクト。瞳2点で原画正面に登録した[登録CSV](https://github.com/mereep11001zzz-sketch/livs/blob/ef4f1260644f33ceac47e0f1f09665f2175dce20/docs/design/livs-h02-eyelid-validation-r01/data/registration.csv)の独立比較点32中31が設定読取半径内、F01.L眉峰3.009916px/半径3pxは範囲外。登録用瞳4点を比較点に数えない。奥行・全顔同一性・独立盲検の証明ではない。
- [内部支持層CSV](https://github.com/mereep11001zzz-sketch/livs/blob/ef4f1260644f33ceac47e0f1f09665f2175dce20/docs/design/livs-h02-eyelid-validation-r01/logs/layers-before.csv)の560行、40個体/候補/フレーム組×左右×7層を再集計。Padの自己交差候補56/80（最大14ペア）、内外側アンカーの皮膚交差候補各80/80（意図した接続か侵入かを分類する必要）、Lift最小球間隔−0.022497設計mm。外観が妥当に見えても内部を合格にしない。[瞼縁厚みログ](https://github.com/mereep11001zzz-sketch/livs/blob/ef4f1260644f33ceac47e0f1f09665f2175dce20/docs/design/livs-h02-eyelid-validation-r01/logs/lips-before.csv)は160行、測定幅0.563644〜5.646827設計mm。支持／皮膚間の意図的な付着と不要な交差の区別、閉眼時の形状・復帰、原画との連続性の再検証を継続。上記は途中のbeforeログ、最終結果ではない。
- G1 R08：2種類の瞬目手法の[男性従来](https://github.com/mereep11001zzz-sketch/livs/blob/62298a1580a9c563033ef63d374a1d9fcc526d94/docs/design/human-liv-g1-design-validation-r01/dv01/parts/h02/test/M01/summary.csv)・[女性従来](https://github.com/mereep11001zzz-sketch/livs/blob/62298a1580a9c563033ef63d374a1d9fcc526d94/docs/design/human-liv-g1-design-validation-r01/dv01/parts/h02/test/F01/summary.csv)・[男性rim](https://github.com/mereep11001zzz-sketch/livs/blob/62298a1580a9c563033ef63d374a1d9fcc526d94/docs/design/human-liv-g1-design-validation-r01/dv01/parts/h02/rim/M01/summary.csv)・[女性rim](https://github.com/mereep11001zzz-sketch/livs/blob/62298a1580a9c563033ef63d374a1d9fcc526d94/docs/design/human-liv-g1-design-validation-r01/dv01/parts/h02/rim/F01/summary.csv)を再取得。100%閉眼は両手法 男女左右全8行 reject-intersection。rim 98%で残る最大開口は男性0.593〜0.723mm、女性0.564〜0.685mm。閉眼の合格を主張しない。[局所追加レビュー](https://github.com/mereep11001zzz-sketch/livs/blob/62298a1580a9c563033ef63d374a1d9fcc526d94/docs/design/human-liv-g1-design-validation-r01/dv01/qa/review-r08-late-trials.md)では眉弓と瞼の照明対照・外観は引き続き保留。
- 座標の確認：[独立H02のプロトコル](https://github.com/mereep11001zzz-sketch/livs/blob/251f47b384db9b0bd3f364fcab7f8ba81f41f724/docs/design/livs-h02-eyelid-validation-r01/protocol.md)、[左右定義](https://github.com/mereep11001zzz-sketch/livs/blob/251f47b384db9b0bd3f364fcab7f8ba81f41f724/docs/design/livs-h02-eyelid-validation-r01/src/eye.py)、[G1全身契約](https://github.com/mereep11001zzz-sketch/livs/blob/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01/CONTRACT.md)。H02の組立済みCartesian座標は画面右+X、前−Y、上+Z、本人R−X/L+X。G1は本人R+X/L−X、前+Y、上+Z。対応する**方向だけ**の変換は T(x,y,z)=(-x,-y,z)、det=+1（Z周り180度回転）。鏡映・R/Lラベル交換ではない。原画画素・内部の奥行スカラーD・相対入力へ一律適用しない。H02の原画上1.25px/設計mmと瞳中点はG1の実寸mm/床原点とは異なる。スケール・平行移動・個体登録は未確定、座標を直接移植しない。技術/条件のみ共有し検証用メッシュを流用しない。
- 非対称の人工座標試験を実行（7/7論理一致、実リグやメッシュの検証ではない）。R=(-32.6,-4,3)→(32.6,4,3)、L=(32.6,-2,1)→(-32.6,2,1)。Rのみ(-34.6,-5,4)へ変更してもL不変。前方向(0,-5,0)→(0,5,0)、上(0,0,4)→(0,0,4)。往復2回で一致、行列式+1。実際の共有前には、原点/単位/左右/座標枠ID・点/方向を明記し、左右非対称の標識・片側操作・往復と断面/接触を実原本で試す。左右対称の瞳だけでは誤った鏡映を見逃す。現時点で誤った移植が生じた証拠はない。

## 13:06 JST｜折れ目の部分的な可視状態（独立局所検証）
[H02 partial固定台帳](https://github.com/mereep11001zzz-sketch/livs/blob/2a5280842737f729de43bae705245a1ff06c2838/docs/design/livs-h02-eyelid-validation-r01/data/partial/relief.csv)の16行を再取得。可視サンプル数は基準61・一重候補0、部分可視候補 M01右23/左21、F01右17/左18、部分は全4側で001パターン/1遷移。部分候補の眼球最小間隔はM0.090609/F0.090218設計mm。閉鎖フラグ0であり、閉眼・動作全域の合格ではない。これらの可視判定は局所の定義依存で実際の顔全体の自然さ・原画一致とは別。G1の観測定義とも同一ではない。新しい部分候補2原本の保存を確認したが、独立目視/連続動作/内部層の再検査を待つ。

## 13:22 JST｜実Blender画像の目視と照明分離
- [G1 R09 瞳の反射・照明固定比較](https://github.com/mereep11001zzz-sketch/livs/blob/243aaac0834db1d265eebfc75164912b9b3d6f6f/docs/design/human-liv-g1-design-validation-r01/dv01/qa/eye-light-observation.md) の[男性](https://github.com/mereep11001zzz-sketch/livs/blob/243aaac0834db1d265eebfc75164912b9b3d6f6f/docs/design/human-liv-g1-design-validation-r01/dv01/qa/eye-light/M01-light.jpg)・[女性](https://github.com/mereep11001zzz-sketch/livs/blob/243aaac0834db1d265eebfc75164912b9b3d6f6f/docs/design/human-liv-g1-design-validation-r01/dv01/qa/eye-light/F01-light.jpg)を実取得して目視。右前35°の男性奥左瞳の表示明度中央値は保存光105→反射0で17。女性奥左瞳62→5。形状/眼球位置/虹彩区分固定。反射を切れば暗くなるが実眼の光学/材質採用ではない。男女とも眉が硬い塊状に見え、目頭の急な面、女性の外眼角・眼球の周囲の陰に違和感が残る。照明だけで十分にはならない。
- [H02 13:19の焦点比較](https://github.com/mereep11001zzz-sketch/livs/tree/3d84973fe101e65e8771baaf366daf555c286973/docs/design/livs-h02-eyelid-validation-r01/media/focus) F01基準/一重、M01基準の寄りを取得して旧251f47bの女性基準/一重と比較。女性一重候補の目頭横に伸びていた短い折れ陰が弱まった。上瞼の局所差は読める。下睫毛が短くなったが上睫毛は先端に集中、まぶたと眼球境界の黒い線、下瞼縁の段差・男性眉が厚い塊状に見える点、全顔原画一致は未合格。局所形状/材質/照明を切り分け続ける。閉眼・支持層・眼球接触・独立造形の合格はこの画像から出さない。
