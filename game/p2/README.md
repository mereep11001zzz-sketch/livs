# LIVS P2.16 ｜ ヒトリヴの全身・個体差・リグ

![成人男女の皮膚つき全身。正面、髪なし](evidence/body16/FRONT.jpg)

| 横 | 背面 | 斜め |
|---|---|---|
| ![側面](evidence/body16/PROFILE.jpg) | ![背面](evidence/body16/BACK.jpg) | ![斜め](evidence/body16/3-4.jpg) |

| 同じ成人の骨格 | 筋腱を表示 | 脂肪・支持の代理形状 | 皮膚 |
|---|---|---|---|
| ![骨](evidence/body16/Bone.jpg) | ![筋](evidence/body16/Muscle.jpg) | ![支持](evidence/body16/Support.jpg) | ![表面](evidence/body16/Surface.jpg) |

| 顔 | 耳 | 手 | 足 |
|---|---|---|---|
| ![顔](evidence/body16/FACE.jpg) | ![耳](evidence/body16/EAR.jpg) | ![手](evidence/body16/HAND.jpg) | ![足](evidence/body16/FEET.jpg) |

| 同一個体・髪なし | 短髪 | 長髪 | カール |
|---|---|---|---|
| ![素顔](evidence/body16/bare.jpg) | ![短髪](evidence/body16/hair-1.jpg) | ![長髪](evidence/body16/hair-2.jpg) | ![カール](evidence/body16/hair-3.jpg) |

**中間試遊版。P2未完了。** 画像はエディターを介さずWindowsで起動した版の描画。成人MとFは互いの変形で作っていない。Blender Studioの別々のCC0外皮ケージを使用し、支点・形態・内部の代理形状を個別に構築した。人体・顔はスタイライズド、髪のみ写実寄りを目指す。頭髪の表現と人体の自然さは要修正。正式採用とP3は保留。

[Win64一式](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/617776c08029cb800424afb4f1a36540af5d21af/game/p2/dist/LIVS-P2.16-Win64.zip)　[体型と再起動 18.63秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/617776c08029cb800424afb4f1a36540af5d21af/game/p2/evidence/body16/volume.mp4)　[操作と回帰 41.1秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/617776c08029cb800424afb4f1a36540af5d21af/game/p2/evidence/body16/P2.16.mp4)　[資料台帳](PROTOCOL.md)　[再現手順](volume/README.md#再現)　[再取得検算](evidence/body16/retrieval.log)

## 体型と配分の比較

| 基準 | 上腕の筋量 | 大腿の筋量 | 脂肪の総量 |
|---|---|---|---|
| ![基準](evidence/body16/rest.jpg) | ![上腕](evidence/body16/Biceps-4.jpg) | ![大腿](evidence/body16/Quadriceps-4.jpg) | ![脂肪](evidence/body16/Fat-4.jpg) |

| 大腿から腹へ | 大腿から上腕へ | 上腕の支持層 | 上腕配分の軽量版 |
|---|---|---|---|
| ![腹配分](evidence/body16/Distribution-4.jpg) | ![上腕配分](evidence/body16/ArmShare-4.jpg) | ![支持](evidence/body16/ArmShare-4-support.jpg) | ![軽量](evidence/body16/ArmShare-4-far.jpg) |

| 腹から大腿へ | 基準 | 大腿から腹へ |
|---|---|---|
| ![脚](evidence/body16/side--4.jpg) | ![中立](evidence/body16/side-0.jpg) | ![腹](evidence/body16/side-4.jpg) |

**D** で胴体へ。Fat は総量、Distribution は大腿と腹、ArmShare は大腿と上腕の間で配分を変える。上腕へ移したとき、前後幅は中心断面でMが4.51 mm、Fが5.31 mm増え、腹は不変。[部位ごとの実測](volume/README.md)を参照。安静時の外皮が囲む体積の差を検査している。人体の脂肪量や内部組織の厚さを測定した値には使えない。

| 歩行 | しゃがみ | 手を閉じる | 手を開く |
|---|---|---|---|
| ![歩行](evidence/body16/motion-W.jpg) | ![しゃがみ](evidence/body16/squat-side.jpg) | ![指を曲げる](evidence/body16/close.jpg) | ![戻す](evidence/body16/open.jpg) |

Windowsの自動操作で、両者の歩行・しゃがみ、腕と手、瞬き、顎、首振り、固定小物の把持・移動・解放、別PIDでの保存復元を再試験。[ログ](evidence/body16/audit.log)には実行パス、PID、足底と指腹の測定、性能試験を収録。本人による試遊は未実施。

[P2.14の固定記録](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2)に、[表情866フレーム](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/face)、[頭髪の透過と干渉](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/groom)、[把持の摩擦対照](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/grip)を保存した。P2.16では体型・表示の変更に関係する経路を再試験。旧版の全条件を今回の合格には含めない。

## 試遊

ZIP内の全5ファイルを新規フォルダーへ展開し、`LIVS.exe` を起動。右上寄りの `P2.16` を確認する。Dの常設版は維持する。Godotエディターは不要。パネルはキーの案内。

| 操作 | キー |
|---|---|
| 選択と表示 | Tab で編集対象M/F、V でペア・単独。F2 正面、F3 横、F4 背面、F5 斜め、F6 顔、F7 手、F8 足、F9 耳、O 頭頂、D 胴体 |
| カメラ | 右ドラッグ、ホイール、Spaceで現在の構図へ戻す |
| 編集 | [ と ] で項目、− と ＋ で0.25ずつ変更。0 で選択中の体型・顔設定を中立にする |
| 比較 | L で皮膚→骨格→筋腱→支持。N で近遠用形状、P で簡略表現。Y は選択中の髪を順に切替、U は Blend → Cutout → Dither |
| 動作 | W 歩行、C しゃがみ、R 腕上げ、T ひねり、H 手の開閉、B 瞬き、J 開閉口、Q 頭を振る。瞬き以外は同じキーで戻す |
| 把持 | F1 接触視点。G 接近、Hold後に K 運搬、G 解放、G 初期化。開始前に I で低摩擦と通常を切り替える。Slip は摩擦不足。No contact は接触不成立。動作中は操作を制限する |
| 専用比較 | A 成長比率の計測モデル、X 右前腕の専用形状。もう一度押すと元に戻る。専用形状には内部層なし |
| 保存と終了 | F10 保存、F11 読込、Esc 終了。通常はP2専用保存先。AとPは一時比較用 |

## 判定

| [P2試験](../../docs/implementation/phase-spec.md) | 状態 | 実測と不足 |
|---|---|---|
| 01 成人基準 | 未達 | 同一の正投影・姿勢・光で双方の全身と寄りを確認。内部は[骨格](evidence/views/bone-angle.jpg)・[筋束](evidence/views/muscle-angle.jpg)・[支持](evidence/views/support-angle.jpg)の代理形状。全身の組織の厚みと付着から連続皮膚を生成する因果関係は未完成。大腿の交差は4姿勢で再検査。動作全区間は未検証 |
| 02 個体差 | 未達 | 単独・中間・複合・別の組合せを実行。下表の対応範囲に限る。境界全域の検査と年齢別原本は不足 |
| 03 動作・接触 | 未達 | 手の実メッシュと固定小物の両側間隔、運搬、解放を測定。指腹の面積・低摩擦対照・手寸法変更の詳細はP2.14。関節の潰れ、手首の自然さ、全身の連続動作での貫通は未保証 |
| 04 保存 | 合格（試験範囲） | [体型・顔・髪・視点](evidence/body16/full-saved.json)を[別PIDで復元](evidence/body16/restore-result.json)。把持・瞬き・一時ポーズは保存せず安静復帰。不正な髪番号・身長を拒否して正常ファイルを維持 |
| 05 頭髪 | 未達 | 3種類を別頭部に装着。毛先の遅れ、透過3方式を比較。根の固定と[外皮との交差試験](groom/README.md)はP2.14の限定範囲で通過。分け目、つむじ、艶の写実性と重なり順に課題 |
| 06 軽量版 | 未達 | 実機の速度・メモリ予算は測定範囲で合格。近遠の実指と足裏も検査。毛先と見かけの密度が近遠で異なる。全個体の識別性と遠景の輪郭は未達 |

[実測](evidence/body16/audit.log)は Core i9-10850K、GeForce RTX 2070 SUPER、1152×648のWindows実機。11条件のうち最大の中央値は11.41 ms、最大のp95は12.08 ms。1体編集条件は最大28.58 ms、編集処理21.79 ms。プロセスの最大RAM 361.90 MiB、専用GPUメモリ156.84 MiB。[予算](PROTOCOL.md)は満たしたが、画面外4体を追加すると負荷が増加した。

## H01〜H10

下表の evidence/views はP2.08の画像。body16 は今回の画像。P2.16で上腕・大腿と配分、支持層を更新。[新版の回帰ログ](evidence/body16/full-run.jsonl)を参照。数値入力はノーマライズした −1〜1 の造形係数。実在者の身体計測値ではない。A、Xは専用の離散切替。正規の設計は[ヒトリヴ](../../docs/design/01-human-liv.md)と[可変素体](../../docs/design/01-human-liv-adaptation.md)を参照。

| ID | 変更・確認したもの | 不変条件と追従・不足 |
|---|---|---|
| H01 未達 | [成長比率](evidence/views/growth.jpg)と[歩行](evidence/views/growth-walk.jpg)、[加齢と姿勢](evidence/views/older.jpg) | 計測モデルは別の体節長、頭蓋、顎と骨支点を使用。子どもの解剖学的な専用造形、加齢の組織差は未完成 |
| H02 未達 | Height [中間](evidence/views/Height-mid.jpg)と[上限](evidence/views/Height-end.jpg)。Femur で脚内配分 | 全高は縦方向倍率、股関節から膝とすねの配分変更で足首の高さを維持。首・胴・前腕など全長の独立調整が不足 |
| H03 未達 | [肩幅](evidence/views/Shoulders-end.jpg)、骨盤幅、胸郭奥行き | 肩と股関節の支点が独立追従。手首・足首の独立寸法は不足 |
| H04 未達 | [上腕単独](evidence/body16/Biceps-4.jpg)・[複合](evidence/views/muscular.jpg)・[筋束](evidence/views/trained-muscle.jpg) | 他個体の入力・外皮差分は不変。筋力に連動しない。個々の筋端と皮膚の連動は部分的 |
| H05 未達 | [脂肪](evidence/body16/Fat-4.jpg)・[筋量に加算](evidence/views/muscle-fat.jpg)・[配分変更](evidence/body16/Distribution-4.jpg) | 腹・[上腕](evidence/body16/ArmShare-4.jpg)・大腿の安静時の移し替えで体積差を保存。全身の組織厚、骨格入力や運動との組合せは不足 |
| H06 未達 | RibDepth、Pectoral、Chest、ChestHeight、Abdominal | 胸郭・胸筋・乳房・腹部を別係数に分けた。幅と位置の全組合せ、支持組織の挙動は不足 |
| H07 未達 | [頭蓋](evidence/views/Skull.jpg)、[頬](evidence/views/Cheek.jpg)、[顎](evidence/views/shape-Jaw.jpg)、[耳](evidence/views/shape-Ear.jpg)、[まぶた](evidence/views/Lid.jpg)、[眉](evidence/views/Brow.jpg)、[鼻](evidence/views/Nose.jpg)、[口](evidence/views/Lip.jpg) | 表情中も入力を維持。顔の変更は順次加算。[眉の形と位置](evidence/face14/h1726.jpg)を外皮から再計算。[まぶたと顎](face/README.md)を別操作。目の配置と横顔の自然さ、目の周囲の厚みに課題。最大幅の[表示余白](evidence/body16/ears.jpg)を修正 |
| H08 未達 | [手幅・指](evidence/views/hand-mix.jpg)、[足幅・足先](evidence/views/foot-mix.jpg) | 手足の骨以下を変形し再計測。足底の支持高は追従。変更後の把持はP2.14の限定条件で通過。親指根元・かかとの独立調整が不足 |
| H09 未達 | Posture と Asymmetry。左右の肩の高さと体幹角度を一時ポーズから分離 | 胸郭と手首は姿勢に追従。左右荷重移動と骨盤制御は不足 |
| H10 未達 | [専用前腕](evidence/views/forearm.jpg)、[挙上・ひねり](evidence/views/forearm-raised.jpg)、[軽量](evidence/views/forearm-far.jpg) | 右手と指の骨を削除し前腕末端を新設。左手は保持。専用形状での把持・保存・日常動作の網羅は未検証 |

[複合例](evidence/views/heldout.jpg)は造形時に使わなかった入力値の組合せ。調整後の再試験なので独立した被験者評価や未知データでの検証には数えない。

## P2.16 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.14の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2)を再取得し、[変更前の誤差](volume/before.csv)と[複合時の失敗](volume/first.csv)を記録。[P2.15でタイトルが重なった例](evidence/body15/torso.jpg)を修正して再試験した。
- [検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/bd87dea049ac2dc11809ed53c23e8eb28cf2276b/game/p2) `bd87dea049ac2dc11809ed53c23e8eb28cf2276b`。原本は[成人男女](master/Adults.blend)、[専用前腕](master/Forearm.blend)、[頭髪](master/Hair.blend)、[成長比較](master/Growth.blend)、[口腔](master/Oral.blend)。[再変換結果と同梱物](dist/LIVS-P2.16-Win64.json)。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/617776c08029cb800424afb4f1a36540af5d21af/game/p2) `617776c08029cb800424afb4f1a36540af5d21af`。[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/617776c08029cb800424afb4f1a36540af5d21af/game/p2/dist/LIVS-P2.16-Win64.zip) は40,915,914バイト。SHA-256 `09466c428e653ca54075a140130850cd88a8e5993ab00784ea763c1ed60ca422`。
- [体型の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/617776c08029cb800424afb4f1a36540af5d21af/game/p2/evidence/body16/volume.mp4) は1,011,990バイト。SHA-256 `df241505c377272dcc454983914c7c2e11132ea125a5b6e4da8388f5ca6f8f6a`。[先頭518枚](evidence/body16/volume-run.jsonl)と[別PIDの41枚](evidence/body16/reload-run.jsonl)。[静止画の番号](evidence/body16/body-stills.json)は0始まり。
- [操作の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/617776c08029cb800424afb4f1a36540af5d21af/game/p2/evidence/body16/P2.16.mp4) は3,511,894バイト。SHA-256 `b216a90284de646a0067092e7b9261a0a6f5c7c4dd78b27fd2f18944c0810301`。[先頭1,192枚](evidence/body16/full-run.jsonl)と[別PIDの41枚](evidence/body16/restore-run.jsonl)。[冒頭画像の番号](evidence/body16/stills.json)は0始まり。

**次の検査**　H06の胸郭・胸筋・乳房・腹部について幅、出幅、位置の独立性と支持層を測る。H04・05で体型を変えた状態の複合動作と屈曲時の干渉、毛束の流れと生え際、遠景の識別も残る。P2は未完了。
