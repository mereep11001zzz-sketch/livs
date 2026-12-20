# LIVS Native — 画像から3D素材を作る Cloud 作業手順

このレーンの成果は、編集できる Blender 原本と独自エンジンに渡す GLB。Godot / UE は原本作成、書き出し、検品の依存にしない。ネイティブ実装側の GLB 取り込み、描画、アニメーションは別の合格ゲート。GLB を作れたことをゲーム内で表示できたことにはしない。

## 標準制作方式：Blender MCP＋プロシージャルモデリング

LIVS のモデル制作は **Blender MCP を実行窓口にしたプロシージャル制作**を基本とする。形状・骨・リグ・材質の処理はリポジトリで管理する Blender Python、Geometry Nodes、シェーダーノードに分け、レビューできるパラメータから再生成する。MCP は信頼済みの処理だけを起動・検査する。外部から渡された任意 Python の実行、未信頼原本の自動実行、ネット公開の MCP、採用原本の上書きは行わない。

| 工程 | 標準の受け渡し |
|---|---|
| 造形 | 単位、寸法、部位名、採用原本の識別子、パラメータとシード。道具・建築・植生などはパーツ/ルールを組み替える。人物は造形した部位・ボディタイプの原本と、骨格・筋肉・脂肪などの差を組み合わせる。一つの素体を伸ばす／全身を膨らませるだけでは合格にしない。 |
| ボーン・リグ | 骨の定義、バインド・ウェイト、補正ポーズを分ける。同じ骨の名前や接続を使えても、関節位置や形まで一律に固定しない。 |
| シェーディング | 肌・髪・布を別のノード群と設定で管理。髪は採用済みの細い流れを守り、造形と動作を別工程にする。制作ノードとゲーム用テクスチャ・マテリアルを区別する。 |
| 検証・出力 | 編集可能な `.blend`、生成レシピと版、同条件の比較画像、対象エンジン用の出力を残す。手作業の造形・補正は別レイヤーまたは承認済み原本に記録し、再生成時に隠れて失われないこと。 |

**合格条件**：版・原本・設定・シードを固定し、空の出力先で2回生成して主要寸法、部位構造、必要な材質と見た目が再現できる。1箇所の設定を変えた試験で意図した部位だけが変わり、無関係な部位と合格済みの曲げに退行がない。保存→再読込→GLB出力を確認し、独自ランタイムでのロード・表示は別の検証として記録する。

現行のローカル stdio MCP には、既存の `model_blockout`、`define_bones`、`bind_rig`、`inspect_rig`、`shade_pbr`、`export_glb`、`inspect_approved` に加え、Geometry Nodes の固定レシピ `geometry_fence_v1`、`check_fence_v1`、`export_fence_v1` がある。対象は小型フィクスチャのため、任意の人物・衣服・建築の制作、Codex クライアントへの常設登録、独自エンジンでの同モデルの表示は別確認。

### 対象はすべての3D素材

人物に限定しない。**動物リヴ・植物リヴ・菌類リヴ、髪・服・装備、道具・家具、建築・街並み、地形・岩・植生、3D演出用の形状**もこの方式を標準とする。アセットごとにすべての工程を強制するのではなく、必要な工程と検査を割り当てる。例：建物なら寸法・開口・接続と当たり判定、動物なら骨・四肢の接地、衣服なら体型別のフィットと貫通、植生ならシード再現と密度・LOD。静止物にボーンは不要。

特徴的な造形を手で作る場合も、編集原本・補正・差分を残し、MCP経由の生成と検査に組み込む。プロシージャル化は、見た目を一種類にそろえることではない。GLB以外が適切なデータ（例：地形の高さ・配置、演出の設定）は用途別の明示した契約で渡す。音楽・2D UIなど3Dでない素材には本方式を強制しない。

### ノードと技術の選定

- **Geometry Nodes を標準の選択肢にする。** 家具・建築は寸法と接続、自然物は配置・密度・ばらつき、髪はカーブと毛流れなど、ルールを何度も使う箇所ではまずノードグループを使う。入力の単位・上下限、シード、Blender版、ノードグループの版を記録する。作品に不要なノードまで追加することは要件ではない。[Blender公式：Geometry Node Editor](https://docs.blender.org/manual/en/latest/editors/geometry_node.html)
- **制作とゲーム中の処理を混ぜない。** 造形の自動化は Geometry Nodes と Blender Python、質感は Shader Nodes、動作はボーン・ウェイト・補正形状、必要なら布・髪・接触のシミュレーションやベイクを使う。採用原本にノードを残し、独自ランタイムには検証済みメッシュ・テクスチャ・リグ等の変換結果を渡す。ゲーム中に揺れる髪・布などは、制作時にベイクする成分と独自エンジンで更新する成分を分ける。Geometry Nodes や Blender のノードツリー自体をゲームの実行時依存にしない。
- **採用前に既存の一次資料・オープンソースを比較する。** 例：Blender Studio の Hair Assets は毛流れの制作手順、Khronos glTF Validator は出力検査、COLMAP は同じ実物の写真からの復元、Z-Anatomy は構造参照。目的が合わない場合は採用しない。コード・素材・学習済み重みは別々に、出典URL、固定版またはSHA、ライセンス、商用配布・改変・再配布条件、帰属表記を記録する。条件未確認は参考止まり。公開枝や配布版に私的な資料や許諾未確認素材を入れない。
- **最初の実物検証。** MCPから版固定済み処理だけを実行し、寸法可変の小物、シードで再現する植生、毛流れを調整できる髪をそれぞれ一例作る。同条件で再生成、入力一つだけ変更、別プロセスで原本を開き直す、出力検査、ゲーム内で比較、の順に合格させる。全工程を一括合格扱いしない。外部依存を追加する場合は入手不可時の経路も記録する。

### 実装済みの Geometry Nodes 1例：寸法可変の柵

`geometry_fence_v1` は柱数（2–12）、柱間隔（0.25–2.0 m）、高さ（0.5–2.5 m）を変えられる編集原本 `fence-v1.blend` を作る。編集可能な22ノード・29リンクで柱と横桟を組み、Blender の床 z=0 に接地。MCP からコードやファイルパスは受け取らない。`check_fence_v1` は別プロセスで原本を開き直して評価結果を JSON に、`export_fence_v1` は評価済みの形状を静止 GLB に変換する。既存原本は上書きしない。

```bash
python3 -B tools/cloud/mcp/test_geometry_nodes.py
```

Cloud の Blender 4.3.2 で、基準・再生成の一致、高さだけ・間隔だけ・柱数だけを変えた比較の計5件を保存→再読込→GLB検査まで確認。画像からの一般的な形状生成、シード植生、髪、ネイティブ描画はこの試験の合格範囲外。

## 入力に応じて選ぶ

| 入力 | 作業方法 | 確認 |
|---|---|---|
| イラストや写真が1枚 | シルエットを Blender で起こす。必要なら TripoSR で立体ラフを比較する。 | 裏面と厚みは推定。原画に見える範囲と、制作側で補った範囲を分ける。 |
| 寸法図、三面図や建築写真 | 寸法と断面で Blender のパーツを組む。斜め写真の消失点で fSpy を使う。 | 幅、高さ、奥行き、開口、可動部と原点。カメラ合わせは奥行きや絶対寸法の証明ではない。 |
| 同じ実物の多視点写真 | COLMAP / Meshroom で復元し、Blender で整理する。 | 重複のある同一物体の写真のみ。個別生成した三面図を実測写真として扱わない。 |

ディレクションの正本・多角度の参考・生成ラフ・採用候補を区別する。LIVS の成人造形は指定済みの B の顔・体と A の細い髪の流れ。元データが見つからない状態では公開可能な自作検証形状だけを使い、代用モデルを採用扱いにしない。

## v1 のハンドオフ（静止メッシュ）

- Blender は 1 unit = 1 m。標準 GLB 2.0 軸に変換し、+Y up。前後の軸は各資産の用途に合わせて原本と同時に記録する。床に置く物は接地面を y=0 とする。
- ルートシーンに一意な名前のメッシュノード、三角形、埋め込んだ BIN と必要に応じ PNG/JPEG。外部 URI・要求拡張・Draco・モーフ・スキン・カメラ・アニメーションは本契約外。素材の正式な出荷ルールではなく最初の静止メッシュ受け渡し範囲。
- 原本は `.blend` のまま保存し、入力画像、制作方法・版・出典、修正前後の同条件画像（正面・斜め・横・背面）、GLB と分ける。第三者資料を開く際は自動 Python 実行を無効にする。
- `art_glb.py verify` は形式とこの制限の最低限の照合。Khronos Validator、ゲームでの取り込み、マテリアルの実表示や外観の採否を代替しない。

リポジトリルートで、小さい自作フィクスチャを1個書き出す：

```bash
set -eu
out="$(mktemp -d)/livs-unit-cube.glb"
blender --background --factory-startup --disable-autoexec \
  --python-exit-code 1 --python tools/cloud/art_glb.py -- export "$out"
python3 -B tools/cloud/art_glb.py verify "$out"
```

既存原本からは末尾を `-- export "$out" --blend /private/authoring/asset.blend --node Prop` に変更する。出力パスは新規ファイルを選ぶ。原本の別名保存や変更はこの CLI は行わない。機密保持された原本・コンセプト、未承認モデルのウェイト、環境トークン、巨大キャッシュは公開枝に入れない。

## 合格ゲートと拡張順

1. **道具**：検証キューブ → マグ。取っ手の穴、空洞、接地と持ち手を確認。単画像生成と寸法加工を、修正を含む総時間で比較。キューブで通るのは CLI とファイル契約だけ。
2. **建築**：窓付き外壁。寸法、開口、裏面、当たり判定を確認。表示メッシュと当たり判定を混同しない。
3. **人物**：M01/F01 の髪なし顔と体、次に髪と服。目・口・耳と後頭部を同条件で確認し、瞬きや口開きで崩れないこと。人物のスキンやモーフは静止 v1 では運ばない。次の契約で独自エンジンのスキン読み込みを試験してから歩行・衣装を評価する。その後に四足や布を加える。

CPU 基本ルートは Blender の形状編集、GLB 書き出し、固定角度の低解像度レンダー（Cycles CPU を実測して使用）。GPU 推論と高解像度レンダーは、実際の Cloud タスクでモデル名・メモリ・CUDA テンソル実行・試しの1枚の推論を別々に記録する。GPUが見えない、依存取得不可、推論失敗、未実施を区別し、無断で有料 GPU や外部の画像送信を使わない。TripoSR（既定で約6 GB）と TRELLIS.2（公式で24 GB以上）は任意の比較で、常時インストールを必須にしない。

## 一次資料

- [Blender CLI](https://docs.blender.org/manual/en/4.5/advanced/command_line/index.html)、[glTF 2.0 出力](https://docs.blender.org/manual/ja/4.5/addons/import_export/scene_gltf2.html)、[Khronos Validator](https://github.com/KhronosGroup/glTF-Validator)
- [TripoSR ソース](https://github.com/VAST-AI-Research/TripoSR)、[公式重みの MIT 表記](https://huggingface.co/stabilityai/TripoSR)、[TRELLIS.2](https://github.com/microsoft/trellis.2)
- [fSpy の合わせ方](https://fspy.io/tutorial/)、[COLMAP 撮影と復元](https://colmap.github.io/tutorial)、[Meshroom の実演](https://www.youtube.com/watch?v=v_O6tYKQEBA)
- [Blender Studio: Snow の頭部](https://studio.blender.org/training/stylized-character-workflow/timelapse-sculpting-snows-head/)、[顔の面構成](https://studio.blender.org/training/stylized-character-workflow/live-face-retopology/)、[Hair Assets](https://studio.blender.org/training/geometry-nodes-from-scratch/introducing-hair-assets-in-blender-35/)
- [Blender の CC0 素体](https://www.blender.org/download/demo-files/)は土台候補、[Z-Anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy)は解剖の参照のみ。

