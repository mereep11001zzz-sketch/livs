# LIVS P2.14 ｜ ヒトリヴの全身・個体差・リグ

![成人男女の皮膚つき全身。正面、髪なし](evidence/face14/FRONT.jpg)

| 横 | 背面 | 斜め |
|---|---|---|
| ![側面](evidence/face14/PROFILE.jpg) | ![背面](evidence/face14/BACK.jpg) | ![斜め](evidence/face14/3-4.jpg) |

| 同じ成人の骨格 | 筋腱を表示 | 脂肪・支持の代理形状 | 皮膚 |
|---|---|---|---|
| ![骨](evidence/face14/Bone.jpg) | ![筋](evidence/face14/Muscle.jpg) | ![支持](evidence/face14/Support.jpg) | ![表面](evidence/face14/Surface.jpg) |

| 顔 | 耳 | 手 | 足 |
|---|---|---|---|
| ![顔](evidence/face14/FACE.jpg) | ![耳](evidence/face14/EAR.jpg) | ![手](evidence/face14/HAND.jpg) | ![足](evidence/face14/FEET.jpg) |

| 同一個体・髪なし | 短髪 | 長髪 | カール |
|---|---|---|---|
| ![素顔](evidence/face14/bare.jpg) | ![短髪](evidence/face14/hair-1.jpg) | ![長髪](evidence/face14/hair-2.jpg) | ![カール](evidence/face14/hair-3.jpg) |

**中間試遊版。P2未完了。** 画像はエディターを介さずWindowsで起動した版の描画。成人MとFは互いの変形で作っていない。Blender Studioの別々のCC0外皮ケージを使用し、支点・形態・内部の代理形状を個別に構築した。人体・顔はスタイライズド、髪のみ写実寄りを目指す。頭髪の表現と人体の自然さは要修正。正式採用とP3は保留。

[Win64一式](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/dist/LIVS-P2.14-Win64.zip)　[実機操作動画 72.9秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/evidence/face14/P2.14.mp4)　[頭髪動画 57.57秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/evidence/face14/hair.mp4)　[資料台帳](PROTOCOL.md)　[表情動画 28.87秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/evidence/face14/face.mp4)　[新版の再現手順](face/README.md#再現)　[指腹の試験](grip/README.md)　[再取得検算](evidence/face14/retrieval.log)

| 安静 | 閉じ始め | 閉眼 | 戻り途中 |
|---|---|---|---|
| ![安静](evidence/face14/f0005.jpg) | ![閉じ始め](evidence/face14/f0007.jpg) | ![閉眼](evidence/face14/f0012.jpg) | ![戻り](evidence/face14/f0016.jpg) |

| 開口 | 同時操作 | 横から | 安静復帰 |
|---|---|---|---|
| ![開口](evidence/face14/f0037.jpg) | ![瞬きと開口](evidence/face14/f0044.jpg) | ![横から](evidence/face14/f0070.jpg) | ![安静復帰](evidence/face14/f0088.jpg) |

[まぶた・下顎・口腔の試験](face/README.md)で、瞬き中も眼球の半径と開口幅を維持。近景と軽量で閉眼時の中央の隙間は最大0.475 mm。顎を開くと上下の唇の間隔は20.79〜22.88 mm。頭部座標での試作値。全顔項目の上限では[両者の耳が画面上で接近](evidence/face14/f0397.jpg)する。

| 頭頂 | 首振り・瞬き | 反対側 | 停止後 |
|---|---|---|---|
| ![頭頂](evidence/face14/h0574.jpg) | ![瞬き](evidence/face14/h0731.jpg) | ![回旋](evidence/face14/h0741.jpg) | ![停止](evidence/face14/h0784.jpg) |

[実機フレームの照合](evidence/face14/audit.log)では男女・3髪型・近遠・頭部3条件を各72時点で確認。毛根の外皮からの距離は最大0.00013 mm。最初の接続区間を除く帯と下地で体表との交差0件。首振り中に顔の前に毛束がかかることや、他の体型とポーズでの干渉は別の課題。透過方式は[比較方法](groom/README.md)と[今回の18条件](evidence/face14/optics.csv)を参照。

| 男性の把持 | 女性の把持 | 低摩擦で運搬拒否 |
|---|---|---|
| ![M](evidence/face14/0038.jpg) | ![F](evidence/face14/0515.jpg) | ![同じ形のまま保持を拒否](evidence/face14/0236.jpg) |

| 歩行 | しゃがみ | 手を閉じる | 手を開く |
|---|---|---|---|
| ![歩行](evidence/face14/motion-W.jpg) | ![しゃがみ](evidence/face14/squat-side.jpg) | ![指を曲げる](evidence/face14/close.jpg) | ![戻す](evidence/face14/open.jpg) |

[動作中の自己交差と足への影響](motion/README.md)は、[P2.14で再計測](face/motion.log)。手を閉じた時の男性の下腿・足の変位は[0 mm](face/drift.log)。全身の非隣接三角面の交差は、基準体の244姿勢と把持の164姿勢で検出0。複合動作と体型の全範囲には適用できない。

Windows上の自動操作で確認。本人による試遊は未実施。手幅・指長と近遠は[試験条件ごと](evidence/face14/audit.log)に判定した。人間の手の自然さと全身の変形には未達がある。

## 試遊

ZIP内の全5ファイルを新規フォルダーへ展開し、`LIVS.exe` を起動。右上寄りの `P2.14` を確認する。Dの常設版は維持する。Godotエディターは不要。パネルはキーの案内。

| 操作 | キー |
|---|---|
| 選択と表示 | Tab で編集対象M/F、V でペア・単独。F2 正面、F3 横、F4 背面、F5 斜め、F6 顔、F7 手、F8 足、F9 耳、O 頭頂 |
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
| 03 動作・接触 | 未達 | 手の実メッシュと固定小物の両側間隔、運搬、解放を測定。指腹の面積・低摩擦対照・手寸法変更を確認。関節の潰れ、手首の自然さ、全身の連続動作での貫通は未保証 |
| 04 保存 | 合格（試験範囲） | [体型・顔・髪・視点](evidence/face14/saved.json)を[別PIDで復元](evidence/face14/restore-result.json)。把持・瞬き・一時ポーズは保存せず安静復帰。不正な髪番号・身長を拒否して正常ファイルを維持 |
| 05 頭髪 | 未達 | 3種類を別頭部に装着。根の固定、毛先の遅れ、透過3方式を比較。[外皮との交差試験](groom/README.md)は限定範囲で通過。分け目、つむじ、艶の写実性と重なり順に課題 |
| 06 軽量版 | 未達 | 実機の速度・メモリ予算は測定範囲で合格。近遠の実指と足裏も検査。毛先と見かけの密度が近遠で異なる。全個体の識別性と遠景の輪郭は未達 |

[実測](evidence/face14/audit.log)は Core i9-10850K、GeForce RTX 2070 SUPER、1152×648のWindows実機。11条件のうち最大の中央値は11.14 ms、最大のp95は11.61 ms。1体編集条件は最大29.53 ms、編集処理23.20 ms。プロセスの最大RAM 378.03 MiB、専用GPUメモリ154.83 MiB。[予算](PROTOCOL.md)は満たしたが、画面外4体を追加すると負荷が増加した。

## H01〜H10

下表のリンク先の造形比較画像はP2.08の記録。P2.14ではまぶたと顎を外皮と一緒に動かし、眼球と前歯・舌の接触検査を追加。[新版の回帰ログ](evidence/face14/full-run.jsonl)を参照。数値入力はノーマライズした −1〜1 の造形係数。実在者の身体計測値ではない。A、Xは専用の離散切替。正規の設計は[ヒトリヴ](../../docs/design/01-human-liv.md)と[可変素体](../../docs/design/01-human-liv-adaptation.md)を参照。

| ID | 変更・確認したもの | 不変条件と追従・不足 |
|---|---|---|
| H01 未達 | [成長比率](evidence/views/growth.jpg)と[歩行](evidence/views/growth-walk.jpg)、[加齢と姿勢](evidence/views/older.jpg) | 計測モデルは別の体節長、頭蓋、顎と骨支点を使用。子どもの解剖学的な専用造形、加齢の組織差は未完成 |
| H02 未達 | Height [中間](evidence/views/Height-mid.jpg)と[上限](evidence/views/Height-end.jpg)。Femur で脚内配分 | 全高は縦方向倍率、股関節から膝とすねの配分変更で足首の高さを維持。首・胴・前腕など全長の独立調整が不足 |
| H03 未達 | [肩幅](evidence/views/Shoulders-end.jpg)、骨盤幅、胸郭奥行き | 肩と股関節の支点が独立追従。手首・足首の独立寸法は不足 |
| H04 未達 | [上腕単独](evidence/views/Biceps-end.jpg)・[複合](evidence/views/muscular.jpg)・[筋束](evidence/views/trained-muscle.jpg) | 他個体の入力・外皮差分は不変。筋力に連動しない。個々の筋端と皮膚の連動は部分的 |
| H05 未達 | [脂肪](evidence/views/Fat-end.jpg)・[筋量に加算](evidence/views/muscle-fat.jpg)・[配分変更](evidence/views/distribution.jpg) | 総量係数と腹部・脚への配分を分離。体積保存、独立した上腕配分は未確認 |
| H06 未達 | RibDepth、Pectoral、Chest、ChestHeight、Abdominal | 胸郭・胸筋・乳房・腹部を別係数に分けた。幅と位置の全組合せ、支持組織の挙動は不足 |
| H07 未達 | [頭蓋](evidence/views/Skull.jpg)、[頬](evidence/views/Cheek.jpg)、[顎](evidence/views/shape-Jaw.jpg)、[耳](evidence/views/shape-Ear.jpg)、[まぶた](evidence/views/Lid.jpg)、[眉](evidence/views/Brow.jpg)、[鼻](evidence/views/Nose.jpg)、[口](evidence/views/Lip.jpg) | 表情中も入力を維持。顔の変更は順次加算。[眉の形と位置](evidence/face14/h1726.jpg)を外皮から再計算。[まぶたと顎](face/README.md)を別操作。目の配置と横顔の自然さ、最大幅の表示余白に課題 |
| H08 未達 | [手幅・指](evidence/views/hand-mix.jpg)、[足幅・足先](evidence/views/foot-mix.jpg) | 手足の骨以下を変形し再計測。足底の支持高は追従。変更後の把持はP2.14の限定条件で通過。親指根元・かかとの独立調整が不足 |
| H09 未達 | Posture と Asymmetry。左右の肩の高さと体幹角度を一時ポーズから分離 | 胸郭と手首は姿勢に追従。左右荷重移動と骨盤制御は不足 |
| H10 未達 | [専用前腕](evidence/views/forearm.jpg)、[挙上・ひねり](evidence/views/forearm-raised.jpg)、[軽量](evidence/views/forearm-far.jpg) | 右手と指の骨を削除し前腕末端を新設。左手は保持。専用形状での把持・保存・日常動作の網羅は未検証 |

[複合例](evidence/views/heldout.jpg)は造形時に使わなかった入力値の組合せ。調整後の再試験なので独立した被験者評価や未知データでの検証には数えない。

## P2.14 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。指腹検査の再開点 `2bfa794b1ebac6d42182f61634489e0a8cf8cf39`。[P2.08の画像・動画・実測](https://github.com/mereep11001zzz-sketch/livs/tree/2bfa794b1ebac6d42182f61634489e0a8cf8cf39/game/p2)も保持。[P2.10の固定記録](https://github.com/mereep11001zzz-sketch/livs/tree/f244e37d503ad8b48d4cfcb4357fedfc88687fd4/game/p2)の後に、歩行と握りの交差を修正。
- [検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/568ec1439239ecc19aafb68ac3b053aa33a96fb0/game/p2) `568ec1439239ecc19aafb68ac3b053aa33a96fb0`。編集原本は[成人男女](master/Adults.blend)、[髪](master/Hair.blend)、[成長比較](master/Growth.blend)、[専用前腕](master/Forearm.blend)、[口腔](master/Oral.blend)。指の支点・重みの補正は[変換時](src/pinch.py)に行う。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2) `87c6c9de201078462ac671dc60331b37d6d17f5b`。[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/dist/LIVS-P2.14-Win64.zip) は41,216,104バイト。SHA-256 `788b20c803840d4b7cd544616438f34056d9af94eed543cc711e9e205971c6e6`。[同梱物と原本](dist/LIVS-P2.14-Win64.json)
- [実機の操作動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/evidence/face14/P2.14.mp4) は5,637,321バイト。SHA-256 `9f5e72662a5e59a5856c266cae33da4470e9eea8996925baedb897ae0b724f0a`。[フレーム別の入力・面積・摩擦](evidence/face14/pinch-run.jsonl)は先頭の954枚に0始まりで対応。全体試験は954枚目の次から1,192枚、別プロセスは最後の41枚。[冒頭の比較画像の対応](evidence/face14/stills.json)は別の[全体試験](evidence/face14/full-run.jsonl)のフレーム番号。

- [頭髪の比較動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/evidence/face14/hair.mp4) は21,535,850バイト。SHA-256 `26a19335ef5a405b857fab89c89a9c7462dea78fbfe015b37258cb7ff16b165c`。0始まりの1,727枚で[入力・頭部回転の記録](evidence/face14/groom-run.jsonl)と対応。
- [表情の比較動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/evidence/face14/face.mp4) は2,558,711バイト。SHA-256 `c6e3bf7bed33e5e77656f8be9b8a6bc6d2a009bb2129d0515a21ae112a5c7eab`。0始まりの866枚で[表情の記録](evidence/face14/face-run.jsonl)と対応。
- 今回の再開点は [P2.13](https://github.com/mereep11001zzz-sketch/livs/tree/8e0f52ddbb9cb1637ca6d040e161794dbb3e3377/game/p2)。旧チェックポイントの変換と検算は該当コミットで行う。

**再開点**　H04〜06の体積変化と外皮の関係を局所ごとに計測する。握りの深さと体型変更後の複合動作を検証し、体型と筋腱・支持層の関係を直す。頭髪は生え際の密度、長髪の隙間、顔周りの流れと毛束の重なりを優先する。P2は未完了。
