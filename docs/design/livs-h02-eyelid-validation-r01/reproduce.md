# H02 R01　原本の操作と追試

[概要と図](README.md) ・ [実測と失敗](results.md) ・ [事前条件](protocol.md)。設計起点 `fce053c62b1493c76842658ab6485d6f1463e55b`。作業枝 `work/livs-h02-eyelid-validation-r01` のこのディレクトリ以外に書き込むものは新規の一時作業先のみ。

## Blenderで目を確認する

1. Blender 4.3.2 の自動実行を無効にし、[男性](focus/M01-base.blend) または [女性](focus/F01-base.blend) を開く。Blenderのカメラビューで正面、F12で実レンダー。正投影の撮影幅128設計mm。シーンの1単位を1設計mmとした。カメラ正面は −Y 側、上は +Z。本人右を R、本人左を L とする。
2. フレーム1を中立、12を閉眼途中、14を閉眼、37を上向き、63を下向き、96を復帰として見比べる。全面被覆で早めに戻りの皮膚を解放する試作は [M01](glide/M01-mono.blend) と [F01](glide/F01-mono.blend)。同じ時刻で [終盤だけの解放](release/) と比較する。静止専用の `tone`、`corner`、`edge`、`paired` などには動作用の変形を入れていない。
3. `H02.Surface` の頂点グループは左右ごとに後縁、前縁、瞼板の床、折れ、戻り、眼窩移行、固定領域がある。動作版ではシェイプキーとグラフエディターで形状と時刻を確認できる。眼球は `Globe.L/R`、眉の土台と毛は `Brow` と `Locks`、睫毛は `Lashes`。内部のコレクション `H02.L2 | reveal for dissection` は表示と撮影を初期状態で無効にしている。内部を調べるにはその表示を有効にして皮膚と必要に応じて眼球を隠す。実際に撮影に使った切り替えは [shoot.py](src/shoot.py)。
4. `H02.study.json` は生成時のベース入力の写し。編集画面の全てを駆動するスクリプトではない。保存時は別名を使う。手で動かした頂点は生成レシピに逆変換されない。追加工程の制御値は下表のソースと入力を正とする。

## そのままの保存版を検査する

リポジトリの対象コミットのルートから実行する。出力先は毎回空いている新しい名前を選ぶ。元の検証フォルダ内や既存の出力先は受け付けない。`verify`、`regenerate`、`full` は段階を含むため、必要な一つだけを実行すればよい。

```bash
D=docs/design/livs-h02-eyelid-validation-r01
work=$(mktemp -d)
bash "$D/run.sh" "$work/check" verify
```

|モード|確認することと主な出力|
|---|---|
|`verify`|SHA256、原画、表と、撮影192枚の軸・入力、動作映像、姿勢と局所色の対応を検査。初期灰色2件と現行38件を再読込。原本ごとに頂点・面・材質・状態を照合。`read/reopen.csv`、`read/details.csv`、`read/tone/fixed.csv`、`read/action/links.csv`、`logs/` を参照|
|`regenerate`|上記の後、入力とソースから38件を再作成。動作・頂点・接続の照合、編集と拒否、形状の軽量化、支持の取り付けを再実行。`fresh/`、`rebuilt/`、`pixels.csv`、`tone-pixels.csv` などに保存。正面・拡大・閉眼と材質試作の合計8枚をデコード比較|
|`blink`|[全面被覆の接写](blink.md)を単独で再現。追加の40枚、先行する24枚との対応、16時刻を3形で計測。最後の2フレームの1/8時刻で測定下端の違いを比較。`blink/` を参照|
|`full`|さらに全軸・全動作・動画・各姿勢・断面と追加試験を撮影。[実行順](src/full.sh)と[比較対象](src/full_diff.py)を参照。`media/` のPNG全件を再構成し、`all-pixels.csv` に画素差を出す。過去の失敗静止画と灰色初稿は保管画像を履歴図に使用。初稿の形状を後の制御で再生成しない。時間列は一致判定から除く。CPUでは長時間かかる|

### 公開GitHubから固定コミットを別取得する

```bash
# 報告された完全SHAをチェックアウトした状態から実行する
D=docs/design/livs-h02-eyelid-validation-r01
sha=$(git rev-parse HEAD)
work=$(mktemp -d)
bash "$D/readback.sh" "$sha" "$work/online" regenerate
```

[readback.sh](readback.sh) は空のGitリポジトリへ指定した完全SHAを取り込み、取得した版の [run.sh](run.sh) を実行する。対象ディレクトリと原画B、リポジトリ内のMCPサーバー2ファイルだけを展開する。別クローンのオブジェクトを参照しない。ネットワークが必要なのはこの取得。`run.sh` は揃ったチェックアウト内の材料だけを使う。`SHA256SUMS` 自身のハッシュは含めず、Gitのコミットとツリーで固定した。

### 例　同じ照明で個別の姿勢を撮る

```bash
cd docs/design/livs-h02-eyelid-validation-r01
work=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
blender -b --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 \
  --python src/studio.py -- "$work/exposures" expose --source "$PWD/focus" \
  --persons F01 --cases mono --shots front detail --frames 1 12 14 37 63 96 \
  --res 840 400 --samples 16
```

[制作スクリプト](src/studio.py) は `orig` で原本を新規生成、`verify` で評価済み形状を測定、`proof` で規定の多方向、`expose` で指定の画角と時刻、`axes` で各軸を出力。`corner`、`edge`、`tone` は面の接続が変わるので別の生成・検査経路を使用する。

## 原本と再生成の対応

|作業と対象|入力・ソース|検査と条件|
|---|---|---|
|原画Bの座標と登録|[座標・SHA](inputs/registration.json)、[投影](src/registration.py)|[原画](../human-liv-adult-reference-r02/original-concept.png)は測定・比較のみ。造形側に画像を貼り込まない|
|別の2人に共通の制御と個体差|[入力・範囲・8構成](inputs/study.json)、[局所の盛り引き](inputs/sculpt.json)、[面生成](src/eye.py)、[内部](src/support.py)|[最初の原本16件](originals/)、[各状態](data/scene/)、[未修正の交差](data/sections/)|
|時間・マテリアル・撮影|[時間](inputs/timeline.json)、[キー](src/motion.py)、[色と毛](src/finish.py)、[ノード](src/look.py)、[画角・光](src/scene.py)|[動作フレーム](media/film-frames.csv)、[撮影時間](logs/motion.log)、[復号](src/film.py)|
|眉・睫毛と内部の補正|[眉と毛の入力](inputs/groom.json)、[段階編集](src/groom.py)、[検査](src/groom_check.py)|[条件](focus.md)、[原本4件](focus/)、[計測](data/focus/)、[眼角の取り付け](docks.md)|
|部分被覆の再分布と眉の保持|[初回](src/hood.py)、[眉との接続](src/anchor.py)|[条件](partial.md)、[追加条件](brow.md)、[交差が残る2件](partial/)、[同じ眉で再比較した4件](paired/)|
|瞬き中の皮膚の戻り|[閉眼時の解放](src/release.py)、[時間検査](src/release_check.py)、[谷の測定](src/interval.py)|[終盤の2件](release/)、[早い解放の2件](glide/)、[閉眼条件](release.md)、[途中条件](interval.md)|
|開眼時の目頭と頬|[追加面](src/corner.py)、[端の丸み](src/edge.py)|[条件](corner.md)、[初回2件](corner/)、[形を変えた2件](edge/)|
|材質だけを調整|[ノード・点色](src/tone.py)、[補正前後の測定](src/appearance.py)|[条件](tone.md)、[静止2件](tone/)、[局所の比較](media/tone-regions.png)|
|仕上げた動作の材質|[共通の材質と動作照合](src/action.py)、[撮影と時系列](src/action_proof.py)|[原本2件](action/)、[比較と失敗](action.md)、[860眼時点](action/links.csv)|
|全面被覆の途中|[一回の開閉](src/blink_movie.py)、[測定下端](src/window.py)|[無音動画](blink/H02-blink.mp4)、[16時刻](blink/overview.png)、[下端と1/8コマの影響](blink/bounds.png)|
|編集・軽量表示|[入力と保存](src/edit.py)、[面の距離](src/lod.py)、[比較撮影](src/preview.py)|[変更履歴](data/edits/)、[画像差](data/preview/pixels.csv)|

入力を変える場合は複製した作業先で [study.json](inputs/study.json) の `recipes` を編集し、対象だけを再生成する。例として `wide` ではE14からE16に1.25、1.35、1.25を加え、`one` ではL側だけに変更を与えた。眼角を含む複合は `mix`。E13だけは絶対の被覆量。試験範囲の外や成立しない組合せを自動で丸めない。変更した入力は固定版のSHA検査で失敗するため、同一版の再生検査と新しい試作は分ける。

## 環境と乱数

[Cloudの実測](logs/probe.log)はDebian 13、AMD EPYC 9V74、cgroupはCPU換算4コアと16 GiB。GPUデバイスなし。Blender 4.3.2、Cycles CPU、同梱Python 3.13.5・NumPy 2.2.4。ホストPython 3.12.14、NumPy 2.3.5、Pillow 13.0.0、FFmpeg/ffprobe 7.1.5、libx264、Noto Sans CJKとDejaVu Sans Mono。依存追加なし。[このビルドはOpenImageDenoise非対応](logs/denoiser.log)のため、ノイズ除去・適応サンプルを無効化した。特に拡大で粒状感がある。原本ごとの開き直しにBlenderの別プロセスを使用し、一つのプロセスで複数ファイルを順次ロードする。`inspect_approved` は[リポジトリ固定のMCP経由](src/inventory.py)で信頼した原本の一時コピーだけを読んだ。モデル生成・撮影・細部の測定はBlender Python。

Cyclesの乱数は34791、個体の基準はM01＝210499、F01＝178319。正面の大判1280 × 608で56 samples、基本840 × 400で16、動作640 × 304で12、軸比較幅352で8。例外は撮影ログに記載。画素差はPNGを展開したRGBでの差。バイト列には撮影時刻などを含み得る。H.264の映像は圧縮による差を別に測った。

## 初回の失敗と実測した回復

- [初期閉眼での交差](logs/early-contact-failure.log)、[上向き時の局所交差](logs/early-motion.log)、[内部支持](logs/layers-before.csv)、[眉の浮き](logs/brow-gap.csv)、[境界色](logs/targets-before.csv)は修正前のまま残した。[過程の画像](stages/)は当時の見本。[灰色の初稿](stages/primary/)2件は個体IDを追加する前で、[現行用の検査は停止](logs/clay-schema.log)。[初稿専用の開き直し](data/clay.csv)では形・配置・面を確認した。
- [全面被覆の動画の追試](logs/blink-rerun.log)は `2e34742440d85a0e058b18fb140ce5e7de57dd6a` の40枚を再撮影。既存24枚と合わせた64枚はRGB同値、動画は同一バイト列。さらに[下端の追試](logs/window-regeneration.log)では再生成した4原本で位置ごとの測定・集計が同一。
- [最初の取得](logs/readback-first.log)では当時の女性正面・拡大の2ファイル未収録で照合停止。追加後は同じ照合コードで[6枚のRGB差0](data/readback/first-pixels.csv)。
- [別取得の中間版](logs/readback-r2.log) `cfe8625000f4226d53215689b668a33cb95d8219` で869件のSHAを確認し、当時の34原本を再生成。[26件の開き直し](data/readback/r2-read-reopen.csv)と[再生成後](data/readback/r2-rebuilt-reopen.csv)、[静止8件](data/readback/r2-fresh-details.csv)、[6枚の画像](data/readback/r2-pixels.csv)を照合。再生成した目頭の原本から材質試作2件も生成し、[正面の画素](data/readback/tone-pixels.csv)を別途比較した。

## D01〜D10で検証できる境界

[設計決定](../human-liv-part-decomposition-r01/README.md)と[目の仕様](../human-liv-part-decomposition-r01/h02-eye-variation-r01/README.md)に対する局所例。以下は設計全体の完了判定ではない。

|決定|試したこと|この試験からは分からないこと|
|---|---|---|
|D01|32入力で低・基準・高、複合、立体、断面、動作|全ての組合せと全身可変域|
|D02|H02を額・頬・鼻根の部分まで共有頂点で接続し層を分けた|全顔の共通境界や骨格との接続|
|D03|皮膚・眼球・支持の連動と組合せ拒否|画面内の押し引きから入力へ変換する逆問題|
|D04|候補・直接・逆順・取消・復帰で同一形を検査|任意の手動頂点変更を保存する機能|
|D05|両個体で候補の実3Dを生成、仮表示・取消・不成立・古い結果を検査|ゲームの操作画面と実際の同時実行|
|D06|同量の相対変更と片側変更、片側不成立時の全体拒否|全身の非対象領域の不変|
|D07|入力と目標、内部連動、動作状態を区別|通常・詳細をどこで切り替えると操作しやすいか|
|D08|同一個体の瞬き・視線、解除・復帰、保存と一時状態を分離|表情全体・力学・生活動作|
|D09|時刻・視点・照明の一致する同一個体の初回と編集形を撮影|プレイヤーの同期回転・履歴選択UI|
|D10|2解像度で輪郭・近接・共有点・材質・経過時間を比較|専用機の即時表示・実ゲーム性能|

## 手順として実際に使ったスキル

[設計の固定資料](../livs-skill-architecture-r01/nano-code2video-r01/README.md)を読み、次を適用。LIVSのファイルは起点の `.agents/skills/` を直接読んだ。

|読んだ候補|本作業で使った箇所|
|---|---|
|[livs-face-anatomy-sculpt](../../../.agents/skills/livs-face-anatomy-sculpt/SKILL.md)|眼窩・眼角・瞼板・皮膚の立体を分け、鼻根と頬まで含めた多方向確認|
|[livs-anatomical-part-design](../../../.agents/skills/livs-anatomical-part-design/SKILL.md)|H02の独立入力、内部支持、連続幅と動作の台帳|
|[livs-surface-integration](../../../.agents/skills/livs-surface-integration/SKILL.md)|共有境界、面角、目頭の縁を共有する追加面、局所の接触と非対象の保持|
|[livs-procedural-lookdev](../../../.agents/skills/livs-procedural-lookdev/SKILL.md)|個体で共通のノード、カメラ・光・時間表、撮影と復号の実確認|
|[livs-lean-engineering](../../../.agents/skills/livs-lean-engineering/SKILL.md)|生成・編集・試験で同じ入力を利用。再利用する形状、材質、検査と撮影の関数、照合経路を共通化|
|livs-modeling-art-direction、livs-organic-sculpt、livs-reference-reconstruction|原画の観測範囲、段階別の灰色造形、固有の局所曲面と投影|
|livs-anatomical-variation、livs-material-shading|左右と個体で異なる値、同じ作図規則、材質と形を分けた照合|

Cloud環境の案内は `cloud-environment:cloud-environment-runtime` を参照。ネイティブのスキル起動は観測していない。共通の作業状態・回答文脈から独立させた同条件のモデル応答はこの環境で確認できない。以前の接続制限への再試行や、同じ制作者によるA/Bの代演は行っていない。上記の実測は制作手順の比較と再現性であり、技能の効能・費用削減・正式採用の根拠にはしていない。
