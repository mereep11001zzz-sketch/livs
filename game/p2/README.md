# LIVS P2.08 ｜ ヒトリヴの全身・個体差・リグ

![成人男女の皮膚つき全身。正面、髪なし](evidence/views/FRONT.jpg)

| 横 | 背面 | 斜め |
|---|---|---|
| ![側面](evidence/views/PROFILE.jpg) | ![背面](evidence/views/BACK.jpg) | ![斜め](evidence/views/3-4.jpg) |

| 同じ成人の骨格 | 筋腱を表示 | 脂肪・支持の代理形状 | 皮膚 |
|---|---|---|---|
| ![骨](evidence/views/Bone.jpg) | ![筋](evidence/views/Muscle.jpg) | ![支持](evidence/views/Support.jpg) | ![表面](evidence/views/Surface.jpg) |

| 顔 | 耳 | 手 | 足 |
|---|---|---|---|
| ![顔](evidence/views/FACE.jpg) | ![耳](evidence/views/EAR.jpg) | ![手](evidence/views/HAND.jpg) | ![足](evidence/views/FEET.jpg) |

| 同一個体・髪なし | 短髪 | 長髪 | カール |
|---|---|---|---|
| ![素顔](evidence/views/bare.jpg) | ![短髪](evidence/views/hair-1.jpg) | ![長髪](evidence/views/hair-2.jpg) | ![カール](evidence/views/hair-3.jpg) |

**中間試遊版。P2未完了。** 画像はエディターを介さずWindowsで起動した版の描画。成人MとFは互いの変形で作っていない。Blender Studioの別々のCC0外皮ケージを使用し、支点・形態・内部の代理形状を個別に構築した。人体・顔はスタイライズド、髪のみ写実寄りを目指す。頭髪の表現と人体の自然さは要修正。正式採用とP3は保留。

[試遊ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3873a412c6ba80b9c97343e3e8825be92f670620/game/p2/dist/LIVS-P2.08-Win64.zip)　[実機操作動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3873a412c6ba80b9c97343e3e8825be92f670620/game/p2/evidence/P2.mp4)　[試験の検算](evidence/audit.log)　[資料台帳](PROTOCOL.md)　[制作と再現](REPRODUCE.md)　[失敗と修正](CHECKPOINTS.md)

## 試遊

ZIP内の全5ファイルを新規フォルダーへ展開し、`LIVS.exe` を起動。右上寄りの `P2.08` を確認する。Dの常設版は維持する。Godotエディターは不要。パネルはキーの案内。

| 操作 | キー |
|---|---|
| 選択と表示 | Tab で編集対象M/F、V でペア・単独。F2 正面、F3 横、F4 背面、F5 斜め、F6 顔、F7 手、F8 足、F9 耳 |
| カメラ | 右ドラッグ、ホイール、Spaceで現在の構図へ戻す |
| 編集 | [ と ] で項目、− と ＋ で0.25ずつ変更。0 で選択中の体型・顔設定を中立にする |
| 比較 | L で皮膚→骨格→筋腱→支持。N で近遠用形状、P で簡略表現。Y は選択中の髪を順に切替、U は Cutout → Hash → Blend |
| 動作 | W 歩行、C しゃがみ、R 腕上げ、T ひねり、H 手の開閉、B 瞬き、J 開閉口、Q 頭を振る。瞬き以外は同じキーで戻す |
| 把持 | F1 接触視点。G 接近、Hold後に K 運搬、G 解放、G 初期化。接触しない場合は No contact。動作中は操作を制限する |
| 専用比較 | A 成長比率の計測モデル、X 右前腕の専用形状。もう一度押すと元に戻る。専用形状には内部層なし |
| 保存と終了 | F10 保存、F11 読込、Esc 終了。通常はP2専用保存先。AとPは一時比較用 |

## 判定

| [P2試験](../../docs/implementation/phase-spec.md) | 状態 | 実測と不足 |
|---|---|---|
| 01 成人基準 | 未達 | 同一の正投影・姿勢・光で双方の全身と寄りを確認。内部は[骨格](evidence/views/bone-angle.jpg)・[筋束](evidence/views/muscle-angle.jpg)・[支持](evidence/views/support-angle.jpg)の代理形状。全身の組織の厚みと付着から連続皮膚を生成する因果関係は未完成。大腿の交差は4姿勢で再検査。動作全区間は未検証 |
| 02 個体差 | 未達 | 単独・中間・複合・別の組合せを実行。下表の対応範囲に限る。境界全域の検査と年齢別原本は不足 |
| 03 動作・接触 | 未達 | 手の実メッシュと固定小物の両側間隔、運搬、解放を測定。手首・肘に局所変形が残り、指腹の接触面積、他の手寸法、全関節の皮膚の潰れ・貫通は未保証 |
| 04 保存 | 合格（試験範囲） | [体型・顔・髪・視点](evidence/saved.json)を[別PIDで復元](evidence/restore-result.json)。把持・瞬き・一時ポーズは保存せず安静復帰。不正な髪番号・身長を拒否して正常ファイルを維持 |
| 05 頭髪 | 未達 | 3種類を別頭部に装着。根の固定、毛先の遅れ、透過3方式を比較。生え際と分け目の粗さ、動作中の耳・首との干渉、つむじ・艶の写実性が残る |
| 06 軽量版 | 未達 | 実機の速度・メモリ予算は測定範囲で合格。近遠の実指と足裏も検査。全個体の識別性、毛先の欠け、遠景の輪郭一致は未検証 |

## H01〜H10

数値入力はノーマライズした −1〜1 の造形係数。実在者の身体計測値ではない。A、Xは専用の離散切替。正規の設計は[ヒトリヴ](../../docs/design/01-human-liv.md)と[可変素体](../../docs/design/01-human-liv-adaptation.md)を参照。

| ID | 変更・確認したもの | 不変条件と追従・不足 |
|---|---|---|
| H01 未達 | [成長比率](evidence/views/growth.jpg)と[歩行](evidence/views/growth-walk.jpg)、[加齢と姿勢](evidence/views/older.jpg) | 計測モデルは別の体節長、頭蓋、顎と骨支点を使用。子どもの解剖学的な専用造形、加齢の組織差は未完成 |
| H02 未達 | Height [中間](evidence/views/Height-mid.jpg)と[上限](evidence/views/Height-end.jpg)。Femur で脚内配分 | 全高は縦方向倍率、股関節から膝とすねの配分変更で足首の高さを維持。首・胴・前腕など全長の独立調整が不足 |
| H03 未達 | [肩幅](evidence/views/Shoulders-end.jpg)、骨盤幅、胸郭奥行き | 肩と股関節の支点が独立追従。手首・足首の独立寸法は不足 |
| H04 未達 | [上腕単独](evidence/views/Biceps-end.jpg)・[複合](evidence/views/muscular.jpg)・[筋束](evidence/views/trained-muscle.jpg) | 他個体の入力・外皮差分は不変。筋力に連動しない。個々の筋端と皮膚の連動は部分的 |
| H05 未達 | [脂肪](evidence/views/Fat-end.jpg)・[筋量に加算](evidence/views/muscle-fat.jpg)・[配分変更](evidence/views/distribution.jpg) | 総量係数と腹部・脚への配分を分離。体積保存、独立した上腕配分は未確認 |
| H06 未達 | RibDepth、Pectoral、Chest、ChestHeight、Abdominal | 胸郭・胸筋・乳房・腹部を別係数に分けた。幅と位置の全組合せ、支持組織の挙動は不足 |
| H07 未達 | [頭蓋](evidence/views/Skull.jpg)、[頬](evidence/views/Cheek.jpg)、[顎](evidence/views/shape-Jaw.jpg)、[耳](evidence/views/shape-Ear.jpg)、[まぶた](evidence/views/Lid.jpg)、[眉](evidence/views/Brow.jpg)、[鼻](evidence/views/Nose.jpg)、[口](evidence/views/Lip.jpg) | 表情中も入力を維持。顔の変更は順次加算。顎骨・唇の自然な開閉、眉付着は要修正 |
| H08 未達 | [手幅・指](evidence/views/hand-mix.jpg)、[足幅・足先](evidence/views/foot-mix.jpg) | 手足の骨以下を変形し再計測。足底の支持高は追従。親指根元・かかとの独立調整、変更後の把持が不足 |
| H09 未達 | Posture と Asymmetry。左右の肩の高さと体幹角度を一時ポーズから分離 | 胸郭と手首は姿勢に追従。左右荷重移動と骨盤制御は不足 |
| H10 未達 | [専用前腕](evidence/views/forearm.jpg)、[挙上・ひねり](evidence/views/forearm-raised.jpg)、[軽量](evidence/views/forearm-far.jpg) | 右手と指の骨を削除し前腕末端を新設。左手は保持。専用形状での把持・保存・日常動作の網羅は未検証 |

[複合例](evidence/views/heldout.jpg)は造形時に使わなかった入力値の組合せ。調整後の再試験なので独立した被験者評価や未知データでの検証には数えない。

## 実機結果と見どころ

[動画 41.10秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3873a412c6ba80b9c97343e3e8825be92f670620/game/p2/evidence/P2.mp4) は操作1,192枚と再起動41枚を順に収録。フレーム番号は0始まりで、[対応表](evidence/frames.json)と[入力・姿勢の記録](evidence/full-run.jsonl)を照合できる。本人による試遊は未実施。自動試験で使用した左手は人体メッシュの実指で、P1のグリッパーを使っていない。

| 歩行 | しゃがみ | 挙上 | ひねり |
|---|---|---|---|
| ![歩行](evidence/views/walking.jpg) | ![側面のしゃがみ](evidence/views/squat-side.jpg) | ![挙上](evidence/views/motion-R-223.jpg) | ![ひねり](evidence/views/twist.jpg) |

| 閉じる途中 | 瞬き | 戻り | 開口 |
|---|---|---|---|
| ![閉じる](evidence/views/closing-eye.jpg) | ![閉眼](evidence/views/blink.jpg) | ![開く](evidence/views/opening-eye.jpg) | ![開口](evidence/views/jaw.jpg) |

- **体表**　骨の姿勢と重みから変形した辺の長さを安静時と比較。Mの脇のp95は挙上時2.457 → 1.586、しゃがみ時の膝のp05は0.506 → 0.807。形状の急な伸縮はまだ残る。全身を毎フレーム解剖学的にシミュレーションしていない。
- **交差**　[修正前](evidence/07-crossings.log)はFのしゃがみで対側の脚にかかる候補が24組。[修正後](evidence/08-crossings.log)は安静・挙上・ひねり・しゃがみの4姿勢、男女、近遠の16組で非隣接三角形の交差0組。[オフライン検査](src/overlap.py)の対象は実機記録から復元した基準体の外皮。髪、眼球、異なる形態、動作の途中や全接触面の合格には使わない。
- **足**　左右の足先に属する皮膚頂点の最低点を取り、低い側を基準床に合わせる。収録時に見える個体の支持足は仮予算±2 mm以内。支持高を合わせる処理自体の確認で、荷重の自然さや滑りのなさを証明しない。
- **保存**　フレーム1186の[把持・瞬き中](evidence/views/saved.jpg)にF10。別プロセスの[復元後](evidence/views/restored.jpg)は安静状態。選択F、顔・体型、カール、斜めの視点が同一。[再起動ログ](evidence/restore-run.jsonl)

### 指と小物

小物は32 × 36 × 85 mm、ワールド中心 (0.255, 1.070, 0.355) m。小物を先に固定し、各体の手首の位置と角度を調整した。実際に表示する手の三角面を小物のY・Z区間で切り、親指側と他指側のX方向の距離を符号付きで測った。手の対象面で0.05 mmを超える貫通を検出しなかった。成立後は手首の移動分に合わせ、解放すると小物は床まで落下する。離した後の中心は床から18 mm。[時系列CSV](evidence/grasp.csv)

| 基準体 | 保持開始 | 運搬末尾 | 解放後 | 保持中の両側最大絶対隙間 |
|---|---:|---:|---:|---:|
| M 近 | 380 | [411](evidence/views/M0-carry.jpg) | 441 | 0.029 mm |
| M 遠 | 466 | [497](evidence/views/M1-carry.jpg) | 527 | 0.292 mm |
| F 近 | 552 | [583](evidence/views/F0-carry.jpg) | 613 | 0.069 mm以下 |
| F 遠 | 638 | [669](evidence/views/F1-carry.jpg) | 699 | 0.240 mm以下 |

### 髪の候補

| 簡略化 | 毛流れを表示 | 首振り | 停止後 |
|---|---|---|---|
| ![形状優先](evidence/views/simplified.jpg) | ![ストランド](evidence/views/detailed.jpg) | ![振り](evidence/views/turn.jpg) | ![復帰](evidence/views/settle.jpg) |

[短髪全身](evidence/views/short-body.jpg)・[長髪全身](evidence/views/long-body.jpg)・[横](evidence/views/long-side.jpg)・[背面](evidence/views/long-back.jpg)・[カール全身](evidence/views/curl-body.jpg)。同じ頭部・照明で3種類を比較した。各720本×17点の編集用曲線からリボンを作り、軽量版は間引く。根元を固定し、毛先だけに回転速度に応じた遅れを与える。停止後の揺れ係数は0.00082まで戻った。

[ガイドの旧検査](evidence/05-groom.log)でM長髪は肩の内側1 mm超に750点。[修正後の安静検査](evidence/06-groom.log)では男女各3種、各10,800点で0点。毛根の面からの最大距離は0.00013 mm。安静時の中心線だけが対象。頭部比率を変えた動作で、描画したリボンの両端が耳・首を避ける保証はない。

[Cutout](evidence/views/alpha-0.jpg)・[Hash](evidence/views/alpha-1.jpg)・[Blend](evidence/views/alpha-2.jpg) は同一の長髪と各12段階の回転入力で比較。Blendでは頭頂の束の隙間が目立ち、CutoutとHashでは生え際の細い毛に段差が残る。初期表示はCutout。Hashは今回のp95が最小だったが、1回の時間差と主観観察だけで決めず、ちらつきの定量評価と毛先の欠落率を残す。

## Windows実機の負荷

Core i9-10850K、GeForce RTX 2070 SUPER 8 GiB、1152×648、VSyncオフ。各条件の先頭42フレームを除く140区間。単位は時間がms、メモリがMiB。人数は画面内と画面外を分けた。メモリはプロセス全体の各条件終了時。非表示の待機モデルとキャッシュも含む。

| 条件 | 内＋外 | 中央値 | p95 | 最大 | RAM | 専用VRAM |
|---|---:|---:|---:|---:|---:|---:|
| 近・髪なし | 1＋0 | 2.30 | 3.47 | 4.65 | 285.09 | 116.64 |
| 近・短髪 | 1＋0 | 2.06 | 2.90 | 3.32 | 289.58 | 118.83 |
| 近・長髪 Cutout | 1＋0 | 2.12 | 3.00 | 3.48 | 287.62 | 124.83 |
| 近・長髪 Hash | 1＋0 | 2.09 | 2.42 | 3.17 | 289.82 | 124.83 |
| 近・長髪 Blend | 1＋0 | 2.13 | 3.44 | 4.12 | 291.00 | 124.83 |
| 遠・髪なし | 1＋0 | 1.47 | 1.70 | 1.84 | 292.86 | 124.83 |
| 遠・長髪 | 1＋0 | 1.47 | 1.72 | 1.92 | 293.53 | 124.83 |
| [同一体型](evidence/views/bench-same4.jpg) | 4＋0 | 5.62 | 6.01 | 6.50 | 293.80 | 132.83 |
| [別体型](evidence/views/bench-mixed4.jpg) | 4＋0 | 5.62 | 6.04 | 6.26 | 308.82 | 144.83 |
| 別体型・画面外も駆動 | 4＋4 | 10.03 | 10.28 | 10.53 | 316.55 | 146.83 |
| 1人だけ形状変更 | 4＋0 | 5.71 | 7.31 | 21.86 | 316.98 | 146.83 |

[測定値](evidence/bench-run.jsonl)・[OS計測](evidence/os.json)。変更処理単体は16.21 ms。1人変更時の最大フレーム間隔21.86 msは事前上限の50 ms以内で、60 fpsの1フレーム分16.67 msを上回った。近景25,000三角形、軽量11,750三角形（基準体の皮膚のみ）。低負荷でも外観や接触は別検査とする。

## 保存点と取得

| 種別 | 保存点 |
|---|---|
| [開始時のレビュー用ブランチ](https://github.com/mereep11001zzz-sketch/livs/tree/bb2e74f66a2e0e174a323995937794d650efd16d) | `bb2e74f66a2e0e174a323995937794d650efd16d` |
| [実行版ソース](https://github.com/mereep11001zzz-sketch/livs/tree/1622a4a700175d9fc2be9f948887699fe38c3dea/game/p2) | `1622a4a700175d9fc2be9f948887699fe38c3dea` |
| [画像・動画・ZIPの固定点](https://github.com/mereep11001zzz-sketch/livs/tree/3873a412c6ba80b9c97343e3e8825be92f670620/game/p2) | `3873a412c6ba80b9c97343e3e8825be92f670620` |
| 編集原本 | [成人](master/Adults.blend) ・ [髪](master/Hair.blend) ・ [専用前腕](master/Forearm.blend) ・ [成長比較](master/Growth.blend) |

- [エディター不要のWin64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3873a412c6ba80b9c97343e3e8825be92f670620/game/p2/dist/LIVS-P2.08-Win64.zip)　41,025,178バイト。SHA-256 `2ac13ca81969ea861dac273c19d7142b250d0e741b9ca59b051c620abc4a65d3`
- [実機動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3873a412c6ba80b9c97343e3e8825be92f670620/game/p2/evidence/P2.mp4)　5,515,265バイト。SHA-256 `0de44b8af668b3563da64535316715f25eacb7d3c62e51b53fbaee19cc666342`
- [同梱物・全原本・変換物の明細](dist/LIVS-P2.08-Win64.json) ・ [媒体ハッシュ](evidence/media.sha256) ・ [再取得ログ](evidence/retrieval.log) ・ [原本の再変換](evidence/rebake.log)
- Windowsの専用リンク `D:\LIVS-P2-bb2e74f\trial\LIVS.lnk` から同じ `trial\Playtest\LIVS.exe` へ .04〜.08を一式で更新。[操作](evidence/full-result.json)・[再起動](evidence/restore-result.json)・[負荷](evidence/bench-result.json)でパスと版、EXE・PCKを照合。3回ともEscで正常終了。[矢印とI字の開始前](evidence/before.png)・[終了後](evidence/after.png)はバイト一致。[既存P0・P1の確認](evidence/retained.log)でもリンクと実行ファイル一式は旧記録と一致した。

**再開点**　まず[手の近景](evidence/views/M0-carry.jpg)で小物の縁への点接触を指腹の面接触に変える。手と指の寸法を単独で振って、保持・荷重・解放を再計測する。次に表面の補正を体型と筋腱・支持層の変化に対応させ、動作途中の交差と首振り時の毛先の干渉を調べる。判断資料が揃うまではこの試遊版を比較基準として残す。
