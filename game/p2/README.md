# LIVS P2.21 ｜ ヒトリヴの全身・個体差・リグ

![成人男女の皮膚つき全身。正面、髪なし](evidence/measure21/FRONT.jpg)

| 横 | 背面 | 斜め |
|---|---|---|
| ![側面](evidence/measure21/PROFILE.jpg) | ![背面](evidence/measure21/BACK.jpg) | ![斜め](evidence/measure21/3-4.jpg) |

| 同じ成人の骨格 | 筋腱を表示 | 脂肪・支持の代理形状 | 皮膚 |
|---|---|---|---|
| ![骨](evidence/measure21/Bone.jpg) | ![筋](evidence/measure21/Muscle.jpg) | ![支持](evidence/measure21/Support.jpg) | ![表面](evidence/measure21/Surface.jpg) |

| 顔 | 耳 | 手 | 足 |
|---|---|---|---|
| ![顔](evidence/measure21/FACE.jpg) | ![耳](evidence/measure21/EAR.jpg) | ![手](evidence/measure21/HAND.jpg) | ![足](evidence/measure21/FEET.jpg) |

| 同一個体・髪なし | 短髪 | 長髪 | カール |
|---|---|---|---|
| ![素顔](evidence/measure21/bare.jpg) | ![短髪](evidence/measure21/hair-1.jpg) | ![長髪](evidence/measure21/hair-2.jpg) | ![カール](evidence/measure21/hair-3.jpg) |

**中間試遊版。P2未完了。** 画像はエディターを介さずWindowsで起動した版の描画。成人MとFは互いの変形で作っていない。Blender Studioの別々のCC0外皮ケージを使用し、支点・形態・内部の代理形状を個別に構築した。人体・顔はスタイライズド、髪のみ写実寄りを目指す。頭髪の表現と人体の自然さは要修正。正式採用とP3は保留。

[Win64一式](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b3891450137e848751925af1d6dae55bd05b468b/game/p2/dist/LIVS-P2.21-Win64.zip)　[体節と到達の比較動画 31.9秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b3891450137e848751925af1d6dae55bd05b468b/game/p2/evidence/measure21/measure.mp4)　[操作と回帰 41.1秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b3891450137e848751925af1d6dae55bd05b468b/game/p2/evidence/measure21/P2.21.mp4)　[資料台帳](PROTOCOL.md)　[再現手順](measure/README.md#再現)　[再取得検算](evidence/measure21/retrieval.log)

## P2.21　体節と支点を比べる

**M** で肩・肘・手首を金色、股関節・膝・足首を水色で表示する。**[ ]** で変更する項目を選び、**− / ＋** で調整する。**Height** は全高を変える。**Femur** は全高を保って大腿と下腿の配分を変える。**UpperArm** は上腕の長さを変え、前腕と指先を移動する。

| 基準 | 上腕 −1 | 上腕 ＋1 |
|---|---|---|
| ![支点](evidence/measure21/seg-reference.jpg) | ![短い上腕](evidence/measure21/seg-UpperArm-low.jpg) | ![長い上腕](evidence/measure21/seg-UpperArm-high.jpg) |

| 複合体型 | 同じ設定の軽量版 | 腕上げと回旋 |
|---|---|---|
| ![複合](evidence/measure21/seg-athlete.jpg) | ![軽量](evidence/measure21/seg-light.jpg) | ![挙上](evidence/measure21/seg-lift.jpg) |

| Mの保持 | Fの軽量版で運搬 | 届かず運搬を拒否 |
|---|---|---|
| ![保持](evidence/measure21/seg-pass-0-0-hold.jpg) | ![運搬](evidence/measure21/seg-pass-1-1-carry.jpg) | ![到達限界](evidence/measure21/seg-denied-1.jpg) |

[680件の体節測定](measure/after.csv)で全高を保つ条件の差は最大0.061 mm。前腕の回旋と軽量版の変形を修正し、[同じ588姿勢](measure/travel.csv)で外皮の交差がある姿勢は38件から0件になった。[実機の133件](measure/real.csv)のうち共通の床を使う117件で接地を検査。顔・手などを上下に揃えた16件は床の判定から外した。手首の曲げ方と肘の輪郭は要修正。

| P2.20の復元失敗 | P2.21で保存 | P2.21の別プロセス起動 |
|---|---|---|
| ![旧版の初期化](evidence/measure20/restart.jpg) | ![設定を保存](evidence/measure21/seg-saved-segments.jpg) | ![別PIDで復元](evidence/measure21/reload.jpg) |

## P2.19で調べた胸郭、胸筋、乳房の支持と腹部

**D** で胴体に寄り、**Z** で横断と縦断を同時に見る。形態を変更すると、安静時の外皮、骨、筋、支持層を同じ位置で切り直す。薄青は変更前の外皮。もう一度 **Z** で戻る。上腕・腹・大腿の配分は[P2.16の比較](https://github.com/mereep11001zzz-sketch/livs/tree/59c0f46f1230958c03e4c2e18fb8afa7c63d225b/game/p2/volume)も参照。

| 基準 | 胸郭の幅 | 胸筋 | 複合 |
|---|---|---|---|
| ![基準](evidence/thorax19/section.jpg) | ![胸郭](evidence/thorax19/RibWidth-cut.jpg) | ![胸筋](evidence/thorax19/Pectoral-cut.jpg) | ![複合](evidence/thorax19/mixed-cut.jpg) |

| 同じ複合設定・外皮 | 骨 | 筋 | 支持 |
|---|---|---|---|
| ![外皮](evidence/thorax19/mixed.jpg) | ![骨格](evidence/thorax19/ribs.jpg) | ![胸筋](evidence/thorax19/fan.jpg) | ![支持](evidence/thorax19/fascia.jpg) |

| 出幅 −1 | 基準 | 出幅 ＋1 |
|---|---|---|
| ![下限](evidence/thorax19/side-1.jpg) | ![基準](evidence/thorax19/side0.jpg) | ![上限](evidence/thorax19/side1.jpg) |

| 長髪で回旋 | 同じ時点の軽量版 | 停止後 |
|---|---|---|
| ![回旋](evidence/thorax19/long0-turn.jpg) | ![軽量](evidence/thorax19/long1-turn.jpg) | ![停止](evidence/thorax19/long0-settle.jpg) |

[10項目の測定](thorax/README.md)では胸郭の幅と奥行き、胸筋、乳房の出幅・幅・高さ・間隔・上下の量感、腹部前面、胴幅を検査した。肩帯の重みと長髪を修正し、腕上げと首振りで再検査。幅と位置の連動、層の空白、髪の密度と流れには課題がある。

| 歩行 | しゃがみ | 手を閉じる | 手を開く |
|---|---|---|---|
| ![歩行](evidence/measure21/motion-W.jpg) | ![しゃがみ](evidence/measure21/squat-side.jpg) | ![指を曲げる](evidence/measure21/close.jpg) | ![戻す](evidence/measure21/open.jpg) |

Windowsの自動操作で、両者の歩行・しゃがみ、腕と手、瞬き、顎、首振り、固定小物の把持・移動・解放、別PIDでの保存復元を再試験。[ログ](evidence/measure21/audit.log)には実行パス、PID、足底と指腹の測定、性能試験を収録。本人による試遊は未実施。

[P2.14の固定記録](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2)に、[表情866フレーム](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/face)、[頭髪の透過と干渉](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/groom)、[把持の摩擦対照](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/grip)を保存した。P2.21では体型・表示の変更に関係する経路を再試験。旧版の全条件を今回の合格には含めない。

## 試遊

ZIP内の全5ファイルを新規フォルダーへ展開し、`LIVS.exe` を起動。右上寄りの `P2.21` を確認する。Dの常設版は維持する。Godotエディターは不要。パネルはキーの案内。

| 操作 | キー |
|---|---|
| 選択と表示 | Tab で編集対象M/F、V でペア・単独。F2 正面、F3 横、F4 背面、F5 斜め、F6 顔、F7 手、F8 足、F9 耳、O 頭頂、D 胴体、Z 安静時の断面と通常表示を切替 |
| カメラ | 右ドラッグ、ホイール、Spaceで現在の構図へ戻す |
| 編集 | [ と ] で項目、M で支点と長さ、− と ＋ で0.25ずつ変更。0 で選択中の体型・顔設定を中立にする |
| 比較 | L で皮膚→骨格→筋腱→支持。N で近遠用形状、P で簡略表現。Y は選択中の髪を順に切替、U は Blend → Cutout → Dither |
| 動作 | W 歩行、C しゃがみ、R 腕上げ、T ひねり、H 手の開閉、B 瞬き、J 開閉口、Q 頭を振る。瞬き以外は同じキーで戻す |
| 把持 | F1 接触視点。G 接近、Hold後に K 運搬、G 解放、G 初期化。開始前に I で低摩擦と通常を切り替える。Slip は摩擦不足。No contact は接触不成立。Out of reach は腕が届かない。動作中は操作を制限する |
| 専用比較 | A 成長比率の計測モデル、X 右前腕の専用形状。もう一度押すと元に戻る。専用形状には内部層なし |
| 保存と終了 | F10 保存、F11 読込、Esc 終了。通常はP2専用保存先。AとPは一時比較用 |

## 判定

| [P2試験](../../docs/implementation/phase-spec.md) | 状態 | 実測と不足 |
|---|---|---|
| 01 成人基準 | 未達 | 同一の正投影・姿勢・光で双方の全身と寄りを確認。内部は[骨格](evidence/views/bone-angle.jpg)・[筋束](evidence/views/muscle-angle.jpg)・[支持](evidence/views/support-angle.jpg)の代理形状。全身の組織の厚みと付着から連続皮膚を生成する因果関係は未完成。外皮は複合体型の588姿勢で再検査。動作全区間は未検証 |
| 02 個体差 | 未達 | 単独・中間・複合・別の組合せを実行。下表の対応範囲に限る。境界全域の検査と年齢別原本は不足 |
| 03 動作・接触 | 未達 | 手の実メッシュと固定小物の両側間隔、運搬、解放を測定。指腹の面積・低摩擦対照・手寸法変更の詳細はP2.14。関節の潰れ、手首の自然さ、全身の連続動作での貫通は未保証 |
| 04 保存 | 合格（試験範囲） | [体型・顔・髪・視点](evidence/measure21/full-saved.json)を[別PIDで復元](evidence/measure21/restore-result.json)。把持・瞬き・一時ポーズは保存せず安静復帰。不正な髪番号・身長を拒否して正常ファイルを維持 |
| 05 頭髪 | 未達 | 3種類を別頭部に装着。毛先の遅れ、透過3方式を比較。[通常・胸部拡大の計864件](measure/README.md)は今回の限定条件で通過。分け目、つむじ、艶の写実性と重なり順に課題 |
| 06 軽量版 | 未達 | 実機の速度・メモリ予算は測定範囲で合格。近遠の実指と足裏も検査。毛先と見かけの密度が近遠で異なる。全個体の識別性と遠景の輪郭は未達 |

[実測](evidence/measure21/audit.log)は Core i9-10850K、GeForce RTX 2070 SUPER、1152×648のWindows実機。12条件の最大中央値は11.53 ms、最大p95は12.44 ms。4体中1体の体節再設定は処理25.77 ms、その試験の最大フレーム時間32.32 ms。作業セットの標本最大378.39 MiB、専用GPUメモリ158.83 MiB。[予算](PROTOCOL.md)内。画面外4体追加で中央値が6.35 msから11.53 msに増加した。

## H01〜H10

下表の evidence/views はP2.08の画像。body16 はP2.16、thorax19 はP2.19、measure21 は今回の画像。P2.19で胸郭から外皮の関係、脇の追従、長髪の補正を更新。[新版の回帰ログ](evidence/measure21/full-run.jsonl)を参照。数値入力はノーマライズした −1〜1 の造形係数。実在者の身体計測値ではない。A、Xは専用の離散切替。正規の設計は[ヒトリヴ](../../docs/design/01-human-liv.md)と[可変素体](../../docs/design/01-human-liv-adaptation.md)を参照。

| ID | 変更・確認したもの | 不変条件と追従・不足 |
|---|---|---|
| H01 未達 | [成長比率](evidence/views/growth.jpg)と[歩行](evidence/views/growth-walk.jpg)、[加齢と姿勢](evidence/views/older.jpg) | 計測モデルは別の体節長、頭蓋、顎と骨支点を使用。子どもの解剖学的な専用造形、加齢の組織差は未完成 |
| H02 未達 | [頭・首・胸郭・胴・骨盤・上腕・前腕・大腿・下腿](measure/README.md)を全高と分けて変更 | 長さの交換、支点追従、到達拒否を確認。全高の変更は鉛直方向の倍率。極端な比率での筋付着や自然な可動域は未検証 |
| H03 未達 | [肩幅](evidence/measure21/seg-Shoulders-high.jpg)、頭蓋・骨盤・胸郭の幅と前後径、[手首](evidence/measure21/seg-Wrist-high.jpg)と[足首](evidence/measure21/seg-Ankle-high.jpg)の周長 | 肩と股関節を左右へ移動して四肢の長さを保持。太さの変更で指先・足先を維持。周囲組織の厚みと複合時の限界を要検査 |
| H04 未達 | [上腕単独](evidence/body16/Biceps-4.jpg)・[複合](evidence/views/muscular.jpg)・[筋束](evidence/views/trained-muscle.jpg) | 他個体の入力・外皮差分は不変。筋力に連動しない。個々の筋端と皮膚の連動は部分的 |
| H05 未達 | [脂肪](evidence/body16/Fat-4.jpg)・[筋量に加算](evidence/views/muscle-fat.jpg)・[配分変更](evidence/body16/Distribution-4.jpg) | 腹・[上腕](evidence/body16/ArmShare-4.jpg)・大腿の安静時の移し替えで体積差を保存。全身の組織厚、骨格入力や運動との組合せは不足 |
| H06 未達 | [胸郭・胸筋・乳房と腹部の10項目](thorax/README.md)、[断面の実測](thorax/sections.csv) | 2,130件の静止検査と88姿勢の挙上で選定部位の交差0。支持層の幅と位置は少し連動。実際の組織厚、全動作の検証は不足 |
| H07 未達 | [頭蓋](evidence/views/Skull.jpg)、[頬](evidence/views/Cheek.jpg)、[顎](evidence/views/shape-Jaw.jpg)、[耳](evidence/views/shape-Ear.jpg)、[まぶた](evidence/views/Lid.jpg)、[眉](evidence/views/Brow.jpg)、[鼻](evidence/views/Nose.jpg)、[口](evidence/views/Lip.jpg) | 表情中も入力を維持。顔の変更は順次加算。[眉の形と位置](evidence/face14/h1726.jpg)を外皮から再計算。[まぶたと顎](face/README.md)を別操作。目の配置と横顔の自然さ、目の周囲の厚みに課題。最大幅の[表示余白](evidence/body16/ears.jpg)を修正 |
| H08 未達 | [手幅・指](evidence/views/hand-mix.jpg)、[足幅・足先](evidence/views/foot-mix.jpg) | 手足の骨以下を変形し再計測。足底の支持高は追従。変更後の把持はP2.14の限定条件で通過。親指根元・かかとの独立調整が不足 |
| H09 未達 | Posture と Asymmetry。左右の肩の高さと体幹角度を一時ポーズから分離 | 胸郭と手首は姿勢に追従。左右荷重移動と骨盤制御は不足 |
| H10 未達 | [専用前腕](evidence/views/forearm.jpg)、[挙上・ひねり](evidence/views/forearm-raised.jpg)、[軽量](evidence/views/forearm-far.jpg) | 右手と指の骨を削除し前腕末端を新設。左手は保持。専用形状での把持・保存・日常動作の網羅は未検証 |

[複合例](evidence/views/heldout.jpg)は造形時に使わなかった入力値の組合せ。調整後の再試験なので独立した被験者評価や未知データでの検証には数えない。

## P2.21 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.19の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/fa3ef318e3ddf8d17782b442066efe708ea5b541/game/p2)から再開。[P2.20の保存失敗](evidence/measure20/restart.jsonl)を保持。
- [検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/6db6e86d81229398e987d0e06362c2a0001dbdde/game/p2) `6db6e86d81229398e987d0e06362c2a0001dbdde`。原本は[成人男女](master/Adults.blend)、[専用前腕](master/Forearm.blend)、[頭髪](master/Hair.blend)、[成長比較](master/Growth.blend)、[口腔](master/Oral.blend)。[再変換データと同梱物](dist/LIVS-P2.21-Win64.json)。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/b3891450137e848751925af1d6dae55bd05b468b/game/p2) `b3891450137e848751925af1d6dae55bd05b468b`。[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b3891450137e848751925af1d6dae55bd05b468b/game/p2/dist/LIVS-P2.21-Win64.zip) は43,291,804バイト。SHA-256 `a82d110a8c6ec9e9d82b664678f0b83a66fb47f95abf30ab7b9cb9618860a917`。
- [体節と到達の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b3891450137e848751925af1d6dae55bd05b468b/game/p2/evidence/measure21/measure.mp4) は2,028,641バイト。SHA-256 `526b563d980ba30c88df5a39cee7368d764d828be2a31adec6cdef97c010f413`。[先頭916枚](evidence/measure21/measure-run.jsonl)と[別PIDの41枚](evidence/measure21/reload-run.jsonl)。[静止画の番号](evidence/measure21/body-stills.json)は0始まり。
- [操作の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b3891450137e848751925af1d6dae55bd05b468b/game/p2/evidence/measure21/P2.21.mp4) は3,505,058バイト。SHA-256 `f8bbfc5e0750738b24f74d5c5b55e8e98df8fb29157b6304898c3fa06f4958e2`。[先頭1,192枚](evidence/measure21/full-run.jsonl)と[別PIDの41枚](evidence/measure21/restore-run.jsonl)。[冒頭画像の番号](evidence/measure21/stills.json)は0始まり。

**次の検査**　到達時に手首が急に曲がる箇所と、肘から指までの皮膚の伸縮を、手の寸法と前腕の長さを変えながら比較する。組織の連続性、自然な立位と荷重、年齢別の原本、髪の生え際・艶、遠景での識別性も残る。P2は未完了。
