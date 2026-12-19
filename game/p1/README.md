# LIVS P1｜ヒトリヴ検証室

**P1-LAB.05　P1-01〜05 合格**　2026-12-19 JST ・ Windows x64 ・ Godot 4.5.1 stable

[Win64試遊版を取得](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/d2809c1f3df674c19589b3d86feaab1807fe31db/game/p1/dist/LIVS-P1-LAB.05-Win64.zip)　[Windows実機の操作動画 38.47秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/d2809c1f3df674c19589b3d86feaab1807fe31db/game/p1/evidence/P1-LAB.05.mp4)　[再現手順・資料](REPRODUCE.md)　[GitHub再取得ログ](evidence/retrieval.log)

ZIPの5ファイルを同じ新規フォルダーへ展開し、`LIVS.exe` を開く。エディター不要。画面上部で `P1-LAB.05` を確認する。常設の `D:\LIVS\Playtest` には展開しない。

まず **Tab** で幅と高さを比較し、**F6 → B** でまぶたの動きを見る。次に **F9 → 1 → G** で両側が閉じて Holding になるまで待ち、**H** で運び、**G** で離す。**3** に替えて繰り返すと届かない。

## [P1判定表](../../docs/implementation/phase-spec.md) と証拠

| 項目 | 結果 | 確認したこと |
|---|---|---|
| P1-01 比較 | 合格 | A/B各7構図。固定の床・正投影・照明・倍率で比較。右ドラッグ、ホイール、Tabで視点維持、Spaceで復帰。[画面一覧](#ab)と[入力記録](evidence/05-run.jsonl) |
| P1-02 身体・表情 | 合格 | 両体で歩行停止、しゃがみ復帰、腕上げ、瞬きの往復、開閉口、複合動作。足裏と比率を毎フレーム検査。[検算](evidence/audit.log) |
| P1-03 把持・接地 | 合格 | 両体各3条件。初期位置と同量移動で両面接触、保持移動、解放。リヴだけ動かすと拒否。[動画フレーム別の実測](evidence/contacts.csv) |
| P1-04 保存 | 合格 | [保存値](evidence/05-save.json)を[別プロセス](evidence/05-restore.json)で復元。一時動作は解除。不正読込35件と書込2件を拒否し、正常ファイルを維持。[試験ログ](evidence/05-build.log) |
| P1-05 継続試遊 | 合格 | [Codex Cloudで再出力](evidence/P1-LAB05-Cloud-Logs.zip)。Dの同一リンクで .03 → .04 → .05 を起動し、自動操作と終了を確認。[入替前後](evidence/swap.log)と[起動記録](evidence/05-run.json) |

**本人試遊は未実施。** 操作記録はWindows実機上の自動試験。Cloudではヘッドレス試験と書き出しを実施した。Pipは同じ仮リグで、AのXYZ倍率は (1, 1, 1)、Bは (0.79, 1.13, 0.85)。仮の腕先と平行グリッパーで検証し、しゃがみは腰の下降で表した。人体の関節・自然さ、正式造形、作風、エンジン採用は判定外。P2には着手していない。

## キー一覧

| 場面 | 操作 |
|---|---|
| 共通 | Tab でA/B切替、F1 で歩行と比較を切替、Esc で終了 |
| 歩行 | WASD で移動、矢印で視点操作 |
| 比較 | F2 正面、F3 横、F4 背面、F5 斜め、F6 顔、F7 両手、F8 足元、F9 接触 |
| カメラ | 右ドラッグで回転、ホイールでズーム、Space または Home で選択中の構図へ戻す |
| 身体・表情 | 比較中に C しゃがみ、R 腕上げ、B 瞬き、J 開口。瞬き以外は同じキーで戻す |
| 小物 | 比較中に 1 初期位置、2 両方移動、3 リヴだけ移動、G 把持・解放、H 保持移動 |
| 保存 | F10 保存、F11 読込。次の起動でも自動読込。通常の保存先はP1専用の `user://p1-comparison.json` |

<a id="ab"></a>

## A/Bの比較

Windows版の描画をそのまま横に配置。各画像を開くと1152×648で確認できる。画面左上のREC番号は[抜き出し記録](evidence/movie.log)に対応する。

| 構図 | A | B |
|---|---|---|
| 正面 | ![A 正面](evidence/views/A-front.jpg) | ![B 正面](evidence/views/B-front.jpg) |
| 横 | ![A 横](evidence/views/A-side.jpg) | ![B 横](evidence/views/B-side.jpg) |
| 背面 | ![A 背面](evidence/views/A-back.jpg) | ![B 背面](evidence/views/B-back.jpg) |
| 斜め | ![A 斜め](evidence/views/A-oblique.jpg) | ![B 斜め](evidence/views/B-oblique.jpg) |
| 顔 | ![A 顔](evidence/views/A-face.jpg) | ![B 顔](evidence/views/B-face.jpg) |
| 両手 | ![A 両手](evidence/views/A-hands.jpg) | ![B 両手](evidence/views/B-hands.jpg) |
| 足元 | ![A 足元](evidence/views/A-feet.jpg) | ![B 足元](evidence/views/B-feet.jpg) |
| 瞬き | ![A 瞬き](evidence/views/A-blink.jpg) | ![B 瞬き](evidence/views/B-blink.jpg) |
| 接触 | ![A 接触](evidence/views/A-grip.jpg) | ![B 接触](evidence/views/B-grip.jpg) |
| 保持移動 | ![A 保持移動](evidence/views/A-carry.jpg) | ![B 保持移動](evidence/views/B-carry.jpg) |
| 解放後 | ![A 解放後](evidence/views/A-detached.jpg) | ![B 解放後](evidence/views/B-detached.jpg) |

| 把持・表情・ポーズ中に保存 | 別プロセスで安静復帰 |
|---|---|
| ![保存直後](evidence/views/saved.jpg) | ![再起動後](evidence/views/restored.jpg) |

## 動画と計測を照合する

動画は実行画面から得た連続JPEGを1枚ずつ30 fpsのH.264にした無音の記録。収録時の実時間は [JSONL](evidence/05-run.jsonl) の `ms` に残る。フレームは0始まりで、0〜1104は本試験、1105〜1153は[再起動](evidence/05-restore.jsonl)のREC番号に1105を足す。[照合結果](evidence/video-check.log)では24枚の静止画と対応フレームの平均絶対輝度差は最大0.278/255。

- **足裏**　歩行はA 190〜214、B 629〜652。左右各897頂点から足ごとの最低点を測定。支持足と床のずれは全収録区間で最大0.0000 m、許容0.0001 m。歩行中は反対の足を上げる。停止後のしゃがみでAは0.1610 m、Bは0.1819 m下降し復帰した。
- **顔**　Aの目の開きはフレーム286 → 290 → 294 → 296で59% → 4% → 64% → 100%。Bは725 → 728 → 732 → 734で47% → 4% → 52% → 100%。開閉口に続いて、しゃがみ・腕上げ・開口・瞬きを重ねた区間はA 324〜353、B 763〜792。XYZ倍率は不変。
- **保存**　1102でB、斜め、回転0.513 rad、倍率係数0.88を保存。1105で同じ視点と比率に戻り、握り・しゃがみ・腕上げ・開口・瞬きは残らない。F11でも再確認。

### 固定寸法の小物

小物は0.18 × 0.17 × 0.15 m、初期中心は (0.48, 0.76, 1.27) m。リヴの基準は (0, 0, 0.75) m。移動量は (−1.15, 0, 0.26) m。**全条件で G → H → G → H**。下表の番号は各区間の末尾。解放後にHを押しても床上の小物は動かない。

| 試行 | 肩からの距離 m | 接触判定 | 保持移動 | 解放 | 非追従確認 |
|---|---:|---:|---:|---:|---:|
| A 初期 | 0.544621 | 403 | 424 | 449 | 455 |
| A 両方移動 | 0.544621 | 489 | 510 | 535 | 541 |
| A リヴのみ | 1.309699 | 576 拒否 | 597 不動 | 621 不動 | 628 |
| B 初期 | 0.595829 | 842 | 863 | 887 | 894 |
| B 両方移動 | 0.595829 | 928 | 949 | 974 | 980 |
| B リヴのみ | 1.393830 | 1015 拒否 | 1036 不動 | 1060 不動 | 1067 |

到達限界は0.70 m。成立4件の左右の符号付き隙間は絶対値最大0.000000060 m、重なりは左右各0.0174 m²。保持移動は (+0.12, +0.16, −0.08) m。離した後の中心は床から0.085 m。接近と収納を含む本試験1105フレームで、表示中のパッドと小物の貫通は0件。[判定式と再計算](REPRODUCE.md)

## Windowsでの更新

専用の `D:\LIVS-P1-e380f60\trial\LIVS.lnk` から毎回 `D:\LIVS-P1-e380f60\trial\Playtest\LIVS.exe` が起動した。リンクのSHA-256は全回同一。EXEは同一テンプレートなので、プロセスの実パス、画面ID、PCKと全同梱物も照合した。全回Esc、終了コード0。

| 画面 | 起動記録 | 初描画まで | PCK SHA-256先頭 |
|---|---|---:|---|
| [.03 初回](evidence/03-win.jpg) | [PID 29564](evidence/03-run.json) | 2391 ms | ebfce5582f5d |
| [.04 一式更新](evidence/04-win.jpg) | [PID 29004](evidence/04-run.json) | 4282 ms | b4c0a4ea7267 |
| [.05 一式更新](evidence/views/A-front.jpg) | [PID 1532](evidence/05-run.json) | 3891 ms | 13ee50c1418e |
| [.05 再起動](evidence/views/restored.jpg) | [PID 32204](evidence/05-restore.json) | 2515 ms | 13ee50c1418e |

矢印とI字カーソルは[操作前](evidence/before.png)と[終了後](evidence/after.png)の実描画がバイト一致。補助ポインターは停止していない。P0常設版とリンクも[開始前](evidence/p0-before.log)と[終了後](evidence/p0-after.log)で同一。試験セーブは更新先から分離した。

## 版と取得記録

- [起点 e380f60 の旧記録](https://github.com/mereep11001zzz-sketch/livs/blob/e380f6032431262618dd0721a840a7de8b837e28/game/p1/README.md) → [検証ソース 2f06969](https://github.com/mereep11001zzz-sketch/livs/tree/2f069691978376ed517cf828a51db59ac40b517f/game/p1) → [成果物固定 d2809c1](https://github.com/mereep11001zzz-sketch/livs/tree/d2809c1f3df674c19589b3d86feaab1807fe31db/game/p1)。[失敗と修正の時系列](evidence/start.md)も参照。
- [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/d2809c1f3df674c19589b3d86feaab1807fe31db/game/p1/dist/LIVS-P1-LAB.05-Win64.zip) は34,180,851バイト。展開後は97,119,095バイト。[全5ファイルの容量とSHA-256](dist/LIVS-P1-LAB.05-Win64.json)。CloudとWindowsでZIP全体が一致。
- ZIP SHA-256　`3625d59bcd1195a0f78c4666bb967d500b520f73f591309e90fbe28f8be26683`
- [動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/d2809c1f3df674c19589b3d86feaab1807fe31db/game/p1/evidence/P1-LAB.05.mp4) は3,218,034バイト。[画像・動画・ログのSHA-256](evidence/media.sha256)
- MP4 SHA-256　`dcee95e7119e79ab45f4c59865d816875ec38c888ff9ed45319a1415f486d550`
