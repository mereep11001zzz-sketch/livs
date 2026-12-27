# WORLD141 独立監査
独自事前登録 `preregister.json` SHA4fbf3cf… に従う。Git操作なし。復旧したW139/W140 ZIP固定pin、全展開パス・内部manifest・独立QA gzipを再検証（旧Git原本照合は過去記録の範囲）。
- P03 W140限定skillの独立新規実入力。4ファイルのバイナリ/Unicode/空/FX01 A/B状態を別原本から期待値を固定しSTORE/DEFLATEで再利用。改変、重複、親パス、pin、破損DEFLATEを実CLIで拒否。10 PASS。
- M25 独自Blender非対称四面体を親・単独負行列・二重負行列へ追加し、ソース行列、三角形、逆転向きに対する正常、材質を別解読器で照合。6独立変異を実CLIで拒否。W140正規入力回帰、負反転は拒否。FX01閉・開の0.95m水平半径、別IDを照合。静的原本契約に限定。
- V06 36×4実視点の独立同次座標と奥行きマスク/線断面、隠れmarker、未知camera、矛盾断面/姿勢/反転の区別。283 PASS。実写真・人体外観・自由camera推定未検証。
- E15/E16 独立128掃引ケースのポリゴンサンプル/Lipschitz保証、意図的中間障害・接線/クリア、許可・鍵・別A/B・revision・重複/競合・未来拒否時刻、3実プロセスcrash/reload、6同時request、SQL hash replay。163 PASS。水平矩形と円形障害の限定契約。
- 静的adapter R1：旧45mm偏った厚みは接続不合格、別原本40mm中心矩形の2D水平寸法を照合。独立実SQLiteでA37°/B0°、actual GLBへ復元・実頂点世界位置、バイト不変、重複ID拒否。12 PASS。実ゲーム・3D高さ/取っ手/人物/枠/連続animationなし。
- 人体：実表面閉曲面、材料格子・境界共有・体積/質量/接続の照合。数値実験の形状/支持不合格をそのまま保存、実人体や作風の採用なし。
- 気候：整数時計と物理時間の独立Fraction、4系列各70部分commitとsave/load、365/56日比較・反転風の独立実MUSCL。R0の非整数/boolean入力量受理失敗3件を保存し、修正後再実行。全球や実天候ではなく固定風・液相のみの合成局所ring。凍結域未完了は棄却、物理収支と実天候は別。
再現：各 `python w141-qa/common.py baseline|zip|asset|ledger|visual|adapter|body|hydro`、Blender実原本 own holdout生成 `blender -b -t 1 --factory-startup --python w141-qa/create-asset.py -- <absolute destination>`、BVH `blender -b -t 1 --python w141-qa/bvh.py`、`merge.py`。保存中の不足・未着はNOT_VERIFIEDとして記録する。
追補：静的M25 R2はBLEND、emissive、実doubleSided反転、負scene選択、未対応channel/texture、重複JSONキー、overflow数値の独立8変異を誤受理し、棄却。別契約のR3 strict preflightで同じ8変異すべて構造化拒否、独自陽性fixture受理を再実行。R2の旧失敗は台帳に保持。R3は静的原本/opaque PBR/明示export sidednessの限定候補であり、UV/rig/animation/engine等を含まない。人体A/A2/B/CはBVH非隣接全0だが87件の事前数値ゲート不合格。365日物理時間の粗・細刻み・反転風holdoutは液相凍結条件で実停止し全3件棄却。56日時計・物理時刻の正確な変換、非整数型を拒否する修正版は独立再実行済み。
追加D独立実体：A/A2/B/C/D全BVH0。D外殻は実閉鎖・縮退0・最大法線角7.69893°で技術改善。支持格子/外殻体積差0.23817%が事前閾値0.2%超、5組織分断、14材質境界非2辺の合計20D不合格。全候補数値不合格合計107。Dも正式人体採用なし。厳格時計最終版a527698…のcaller型不正拒否と別の実18,119秒calendar入力の4モードcoast数値実行/不規則分割/再読込を独立比較しbit同一。ROOTの176,543秒結果を独立Fractionで照合。狭い時計契約のみ支持。
