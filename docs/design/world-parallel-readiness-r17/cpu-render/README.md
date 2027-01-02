# R17 E2：同一リヴ・会場暦・観測と描画の負荷比較

## 正本・実装
R16の同一リヴ物理カプセル（別の旧球体は描かない）、AVX2の正確な画素処理、同一フレーム再利用を保持。R17では会場の年境界・開催条件と閲覧者の時差表示が追加された。物理/AI/時計の権威を描画から変更しない。CPUのみ、R16原本・不利な測定も保持。

- 実Dの r17_render.hpp SHA256 b5c49491537076ec4192a283d4ad6c9c6812051aee41896ec1925a3eb842d513。Contextの第四引数 0 duplicate、1 rank-unique、2 adaptive。rank-uniqueは以前のマスクではなく、元のrank区間から動的pixelを書いたか判定し、復元をpixel1回以下に限定。すべて同じ深度・描画先着順位。adaptiveは直前の完成cache描画のraw/unique比を使う。重複がrawの1/3以上またはraw>画素数/16が3フレーム継続でrank側、重複<1/5かつraw<画素数/32の3フレーム継続でduplicate側。ホストのwall時間で権威を変えない。adaptiveがduplicateを選ぶ間はrankの復元上限保証を主張しない。rankのみ上限256,000 entries。通常とストレスを別検証。
- 実Dの r17_observe.hpp SHA256 7b777b0722fc71a5e307c95968079568cea90182a5f453c4ef8402f89362439d。同一リヴ連続座標eye（自身のカプセル除外）、実動的占有、同じ視野/FOV/LOS/current projected-cell安全判定。R16で独立検証した静的占有・ray原点変換再利用をR17の実nativeに接続。observeReference() はR16直接参照を保持。静的前計算は共有Context初期化でありquery時間に含めない。観測で未知セルを公開しない。
- 会場＋120分、閲覧者−180分または＋120分の civil tupleは閲覧者表示のみ。描画のgeometry、物理権威や開催条件のキーには入れない。実PPMには日時のHUD文字をまだ描かないため、画素一致とcivil表示メタデータ一致を混同しない。

## 凍結R16による独立比較
R16 A-mainの実440姿勢、通常6条件（連続2描画を含む）×3経路＝9,240 RGB/depth raw-bit照合、追加のズーム/物体存在変化ストレス1,320＝計10,560差0。通常native RGB440一致。通常viewのadaptiveはすべてduplicate側（実overlap約20%）。別ストレスは同じtick/姿勢から表示用copyにzoom3.5/.35や物体2点非表示を適用した診断で、実物理タスクではない。adaptiveは1回切換、216 rank work frames/3 duplicate、復帰までは未成立。
旧R16固定restore raw2,521,212→rank2,000,776（20.6%減）、固定CPU ms/frame adaptive/rank/duplicate .281/.217/.311、短期 .376/.328/.485。ストレスは1.238/1.291/1.181、wall p95 2.930/2.922/2.617でadaptive/rank遅化。比較全結果を保存。観測30 query、749,700 grid bytes、旧R16参照と実hash/counters差0、CPU18.310→9.299ms、合計constructor wall3.110ms別。54旧入力hash。再現 ./replay-geometry.sh ../contract-R16 /tmp/r17-heldout r16。

## 実R17同一リヴ・暦と観測
A-finish 439 ticks（初期含む440姿勢）。同じ実body2 ID本人、整数player座標は物理カプセルの診断丸め。通常と同じストレス条件を各3経路で再描画、実姿勢通常9,240 raw RGB/depth照合、別ストレス1,320で計10,560差0、通常native RGB440一致。absolute q=5,832,819,600+24×tick、最終5,832,830,136、venue year close=5,832,828,000（tick350）。会場2301/12/31 23:59:14 +110/185秒→2302/1/1 00:00:11 +101/185秒、閲覧者−180分は2301/12/31 18:59:14→19:00:11のまま。独立観測query30、749,700 bytes、実hash及び直接参照差0、CPU30.104→13.491ms（2.23倍）。合計constructor wall15.8348msはquery時間に含めない。

全20実native profile（11 validation）4,238描画すべてRGB/depth/nativeの33検査差0、独立civil oracleで8,197 ledger行・8,308 trace行、365日12か月（閏なし）・環暦2301起点、185q/world秒、local_q=q+offset_minutes×60×185 を再計算し一致。正しいbody2 IDと丸め投影、q=origin+24×tick を毎行照合。viewer +120と−180 profileはviewer2フィールドのみ除いてcanonical ledger/trace/task-stats、物理/route/stateと境界PPM同一（126比較）。cadence0は中間描画をしない2 endpoint frames、cadence1は440、cadence2は879、同一の権威状態/時刻/PPM（同じ画角条件）。fast/reference全31 grid files（meta含む）byte一致。Dの346/346 PASSはD本体確認でありE2独立証拠とは区別する。

実A通常描画のadaptiveは436 cache work framesすべてduplicate、mode切替0。rank固定2,521,212 raw→2,000,776 entries（20.6%減）、短期2,047,169→1,623,663。実姿勢独立描画CPU平均ms/frame adaptive/rank/duplicate固定 .282/.291/.282、短期 .402/.344/.361、連続 .444/.504/.543（この条件は全full routeでdirtyなし）。ストレスはadaptive1.339/rank.949/dup1.301、wall p95 6.862/5.471/8.344。adaptiveはストレス切換1回、常時高速でない。再現 ./replay-geometry.sh ../contract-R17 /tmp/r17-actual r17。

## 実native性能と独立反復
最終実Dから独立O2 build・20 profile×13決定論的出力260 byte一致。347入力hash照合（初回lockのR17 route archiveフォルダ指定を補正、最終検証は全hash一致）。バイナリSHA256 fe94fd2fa3012eb432538d20fde0a6bb04d07dc809ade0617cea0d47ebf82308。全source/libraryの最終hashも変化なし。再現 ./replay-native.sh ../contract-R17 /tmp/r17-native。
実Dの非validation・主A同じ439 ticksのCPU平均ms/tick（描画はcadence1、観測/route別、wall実測p95）:
| 条件 | 全体 | 描画 | 観測 | AI route | wall p95 |
|---|---:|---:|---:|---:|---:|
| 固定 adaptive | 1.262 | .379 | .0271 | .007 | 1.881 |
| 固定 rank | 1.296 | .421 | .0284 | .006 | 2.014 |
| 固定 duplicate | 1.373 | .461 | .0332 | .008 | 2.148 |
| 固定 full | 1.638 | .887 | .0275 | .005 | 2.403 |
| 短期 adaptive | 1.375 | .469 | .0233 | .005 | 2.372 |
| 短期 rank | 1.491 | .557 | .0294 | .008 | 2.522 |
| 短期 duplicate | 1.467 | .547 | .0286 | .007 | 2.166 |
| 連続 adaptive | 2.016 | .941 | .0334 | .008 | 2.938 |
| 固定 reference obs | 1.110 | .290 | .0435 | .005 | 2.106 |

観測fastのCPUはreference比1.6倍だが全体CPUは遅化。独立再生でも観測stage .0288/.0567（1.97倍）、全体1.811/1.720で遅化。独立固定 adaptive/rank/duplicate全体1.811/1.819/1.481、短期1.414/1.912/1.798。これらを残し、同一native state・同一画質で24回の交互/循環追加試験を実行し、288決定論的出力一致。3回平均の中央値:
| 条件 | 全体CPU | 描画CPU | 観測CPU | wall p95 |
|---|---:|---:|---:|---:|
| 固定 adaptive | 1.125 | .304 | .0246 | 1.665 |
| 固定 rank | 1.259 | .408 | .0289 | 1.907 |
| 固定 duplicate | 1.257 | .367 | .0308 | 1.736 |
| 短期 adaptive | 1.303 | .449 | .0303 | 1.844 |
| 短期 rank | 1.389 | .480 | .0305 | 1.938 |
| 短期 duplicate | 1.496 | .554 | .0298 | 2.181 |
| fast obs | 1.287 | .400 | .0291 | 1.828 |
| direct obs | 1.374 | .431 | .0624 | 2.339 |

観測stage2.14倍／全体1.07倍、wall p95中央値改善。ただし初回・独立単回の全体は逆転した。adaptiveは通常ずっとduplicateなので、差を適応切換の効果と断定しない。rank短期は反復で速いが単回D/独立では遅い。条件/環境依存とし普遍的なwall tail改善は不合格。生計測、各反復p95も全件保存。CPU stage比率・AI経路は別測定、経路アルゴリズムをE2が変えたとは主張しない。製品60/120FPS、Windows、非AVX2、大規模scene、実HUD時刻描画は未確認。再現 replay_pairs.py。

## 年境界の独立復帰と再描画
独立最終バイナリでDの実A-finish cut349/350/351（会場年境界の直前・正確な境界・直後）を保存→別プロセス復帰。6実行×13決定論的出力78とfirst最終/resume最初PPM3一致。さらに独立A-finish最終stateを読み、空コマンド、viewer+120、cadence2で再描画。Dとの13出力＋独立最終state/物理/AI/PPM5一致。計99照合。出力trace空、ledger1行、tick439・q5,832,830,136不変、展示時刻2302/1/1 00:00:11+101/185。実PPMと権威状態は同一。新しい表示視点で時計やタスクは進まない。再描画を4,238 live validation framesに加算しない。再現 replay-cut.py と元cut commands/hash。実UIテキストの作成ではない。
