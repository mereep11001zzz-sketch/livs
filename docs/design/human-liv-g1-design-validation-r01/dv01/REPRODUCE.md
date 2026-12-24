# 第9稿を開く・照合する・再生成する

[資料集](output/pdf/review.pdf) ・ [設計項目の索引](EVIDENCE.md) ・ [実行時の環境](START.md) ・ [撮影条件と使ったスキル](qa/render-contract-r09.md) ・ [原本の技術検査](qa/review-r09-technical.md)

## まず形を見る

1. [M01 の撮影版](M01/r09/study.blend) と [F01 の撮影版](F01/r09/study.blend) を別のフォルダーに保存して、Blender 4.3.2 で開く。1 が自然立位、2 が A 姿勢。2つの静止形状の検証に限る。シーンの長さは m、台帳は mm。+X は本人右、+Y は前、+Z は上。
2. 最初は全身正面。テンキー 0 でカメラ表示、F12 でレンダー。カメラと照明は作業表示を遮らないよう非表示。**シーンプロパティのカメラ欄**で `DV.art_head` を選び、フレーム 1 にすると原画角が見られる。左右35°は `DV.head_q35` と `DV.head_q-35`。正投影は `DV.head_front`、`DV.head_right`、`DV.head_back`、`DV.head_left`。全身用は `head` を `body` に置き換える。
3. 解像度は手動でカメラを変えただけでは切り替わらない。保存時の正面は 1408 角、原画角の顔は 1000 角、頭部四面と左右35°は 896 角。出力プロパティで横・縦ともその値、100% に設定。各カメラの `dv_pixels`・`dv_frame`、[M01](M01/r09/renders.csv)・[F01](F01/r09/renders.csv) の n と frame に従う。局所用は手前・奥の切断位置が異なるため、全身の穴の有無を局所用だけで判断しない。
4. 原形を見るには [M01 の編集版](M01/source.blend) または [F01 の編集版](F01/source.blend) を使う。カメラを置いていない。F01 は初期の視点が離れている。3D ビュー上で Home キーを使うと表示中の全体に寄れる。Body と左右の Eye、男性の Trunks または女性の Bra と Briefs が別オブジェクト。編集はコピーで行う。

[4ファイルを直接開いた記録](qa/open-files.json)は各ファイル別プロセスでの検査。両姿勢、表示対象、単位、カメラの割当、80台と90の撮影条件を読んだ。追加で、撮影処理を呼ばずに 1 を描画して正面画像と RGBA 一致。PNG の日付と処理時間は異なる。Blender の GUI 操作自体は未試験。

## 閲覧と再計算の入口

- [原画比較](output/portraits.html) は二人の9版を、瞳の位置を基準に重ねられる。直接見える点・推定点・遮蔽を分ける。両瞳は登録用なので比較点数に含めない。
- [断面](output/sections.html) は人物、稿、姿勢、平面、輪郭の順に選ぶ。局所名が足でも頭部を横切ることがある。高さ、選んだ輪の `role`、基準点を必ず照合する。投影図の幅と断面の周長、片側の実質区間と全幅は区別する。
- 両 HTML はデータを埋め込んだ単一ファイル。保存して展開したファイルをブラウザーで開く。[顔](output/portrait-check.json)・[断面](output/browser-check.json)とも Chromium のオフライン環境で実ファイルの内容を `set_content` へ渡し、デスクトップ幅・携帯幅で一連の操作を試した。実端末や `file://` からの直接起動は未確認。PDF の外部リンクには通信が必要。

以下はリポジトリの `docs/design/human-liv-g1-design-validation-r01/dv01` から Bash で実行する。**保存済みの資料を読むだけなら再生成は不要**。手元のファイルを読み、照合値と比較する最短の検査には Python 3.12、Pillow と PyMuPDF を使う。

```bash
python3 -B qa/release_check.py
```

この検査は PDF のページ、リンク先のパスと固定版、全参照元、両 HTML の内容、180枚の PNG、原本・撮影版・台帳・独立検査の保存済み照合値を調べる。Blender の再実行、外観判断、ネットワーク接続は行わない。

## 保存版を別起動で検査

以後の例は共通の空の作業先を使う。環境の実測値は [受入記録](START.md)。Blender 4.3.2、g++ 14.2、NumPy、SciPy、scikit-image 0.25.2、Pillow を使用。共通処理は [撮影](shared/studio.py) と [照明](shared/lighting.py)、静止検査は [別実装](qa/README.md)。MCP の関節試験用形状や柵のノードは人体の入力にしていない。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
out=$(mktemp -d)
b=(blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P)
python3 -B qa/open_blends.py "$out/entry"
for p in M01 F01; do
  "${b[@]}" qa/audit.py -- "$p/source.blend" "$out/$p-source.json" --person "$p"
  "${b[@]}" qa/audit.py -- "$p/r09/study.blend" "$out/$p-study.json" \
    --person "$p" --revision r09 --source-report "$out/$p-source.json" \
    --readback "$p/r09/readback.json"
done
"${b[@]}" qa/verify_sections.py -- "$out/cuts.json" M01/r09 F01/r09
cmp "$out/cuts.json" qa/section-test-r09.json
```

直接の読み込みは正面2枚を再描画する。`open-files.json` の `changed_pixels` と `max_channel_delta` は今回ともに0。別の機器での完全一致を保証しない。断面は `center + u × U + v × V` で三次元へ戻し、同版の体表に対する距離と丸め誤差を検査する。表の中心と基底は各 `measure/sections-1.json` と `sections-2.json`、UV座標は同名 NPZ。生の点の検査は人体の組織構成を証明しない。

## 空の作業先で再生成する

[男性の曲面処理](M01/README.md)と[女性の曲面処理](F01/README.md)は異なる。下は記録に残した生成コードの固定コミットから、造形元の .blend を渡さずに再生成・照合する例。リポジトリの Git 履歴と上の共通設定が必要。F01 の Python には記録した scikit-image を用いる。作業先にだけ置いた場合はその Python のみに検索先を設定する。Blender の Python とは分ける。

```bash
prefix=docs/design/human-liv-g1-design-validation-r01/dv01
repo=$(git rev-parse --show-toplevel)
for p in M01 F01; do
  d="$out/$p"
  mkdir -p "$d/code"
  id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["source_commit"])' "qa/replay-$p-r09.json")
  if [ "$p" = M01 ]; then
    git -C "$repo" archive "$id:$prefix/$p" -- '*.py' | tar -x -C "$d/code"
    python3 -B "$d/code/build.py" "$d/build"
  else
    git -C "$repo" archive "$id:$prefix/$p" -- '*.py' build.sh anchors8.json anchors9.json | tar -x -C "$d/code"
    (cd "$d/code" && bash build.sh "$d/build")
  fi
  "${b[@]}" qa/audit.py -- "$d/build/source.blend" "$d/audit.json" --person "$p"
  "${b[@]}" qa/replay.py -- "$p/r09" "$d" "$d/replay.json" "$id"
done
```

[男性の再生成](qa/replay-M01-r09.json) ・ [女性の再生成](qa/replay-F01-r09.json)。編集、撮影、再生成の順に両姿勢の頂点、面とループ、材質区分と形状属性を照合した。.blend のシリアライズ結果や制作時刻の同一性は要求していない。

## 同じ個体から投影・計測

手早く保存版の任意のビューを描画するなら次の1コマンドでカメラと解像度も切り替わる。結果は作業先に出す。ファイルを開いたまま保存し直す処理はない。

```bash
"${b[@]}" shared/studio.py -- render M01 M01/r09 --cache "$out/selected" \
  --frames 1 --views art_head head_q35 head_q-35 body_front body_right body_back body_left
```

新たな撮影版も組み立てる場合は、次の例で第9稿編集版と固定カメラを入力する。各人90枚を描画する。再生成した形を使うときだけ `--source "$out/$p/build"` を prepare と audit の呼び出しに追加する。

```bash
for p in M01 F01; do
  snapshot="$out/$p/study"
  cache="$out/$p/work"
  python3 -B shared/pipeline.py "$p" r09 "$snapshot" "$cache" prepare collect \
    --threads 2 --fixed "$p/r01/cameras.json"
  cmp "$p/r09/cameras.json" "$snapshot/cameras.json"
  python3 -B shared/pipeline.py "$p" r09 "$snapshot" "$cache" \
    measure limits inventory markers audit --threads 1
  python3 -B shared/intersections.py "$snapshot" "$snapshot/internal/sections"
  python3 -B shared/local_span.py "$snapshot" "$cache/meshes"
  python3 -B shared/pipeline.py "$p" r09 "$snapshot" "$cache" priority identity final --threads 2
  python3 -B qa/match_recorded_pixels.py "$snapshot" "$cache/renders" "$snapshot/render-points.json"
  python3 -B shared/identity.py "$snapshot" "$cache/renders" --read "$snapshot/render-points.json"
  python3 -B shared/checkpoint.py "$snapshot" "$cache/renders" --archive
done
```

[原画角の再撮影結果](qa/reading-retest.json) では、撮影版から男女の顔・全身を各1枚再描画し、全画素が一致した。残りの撮影は保存画像を使い、顔の位置と比率、体格の輪郭2表と四面入りの比較図を再計算した。男女とも同じバイト列になった。照合値が異なると仮定した検査でも再使用を拒否した。独立した人による読み直しとは区別する。

顔点は [男性の読取位置](M01/r09/render-points.json) と [女性の読取位置](F01/r09/render-points.json) に元画像のハッシュごと保存した。新しい PNG は保存時刻が変わる。[読取点の再使用](qa/match_recorded_pixels.py) は両姿勢の形、目印、カメラと撮影記録を照合し、元の顔画像と RGBA が全画素一致した場合だけ同じ値を記録する。結果が違えば処理は止まる。そのときは透視のグリッドと新画像を読んだ結果だけを `shared/identity.py` の `--read` へ渡す。視覚評価は [別担当の初読](qa/index-r09.md) を残してから幅や断面と突き合わせた。

## 比較、図版、資料集の再計算

独立した作業コピーで行う。履歴のない ZIP には他枝の資料は含まれない。生成済みの比較を読むだけなら他枝の取得は不要。

- [補完四面の固定版と位置合わせ](views/README.md) ・ [同じ姿勢の差分](views/changes.py) ・ [全230対](qa/paired_views_r09.py) ・ [面の向きと実断面](qa/surface/README.md)
- [目の開き・閉眼](parts/h02/README.md) ・ [折れだけの変化](parts/h02/fold/README.md) ・ [男女の構造試作](qa/support/README.md) ・ [瞳と照明](qa/eye-light/README.md)
- `python3 -B qa/coverage.py` は [断面と投影を区別した対応表](coverage.csv) を更新する。固定起点と追加資料 `eac30abf27dc9aaaa283bd2ecc0d2d90f2d0e426` が Git 内に必要。[出典一覧](qa/coverage-sources.json) を照合する。

閲覧用ファイルを出力するには Chromium、Playwright、PyMuPDF、Noto Sans CJK を使用。PDF には固定コミットと照合できた実データを載せる。収録する証拠の版を更新するときは、旧コミットに新しい内容を混ぜない。

```bash
python3 -B publication/portraits.py "$out/portraits.html"
python3 -B publication/reader.py "$out/sections.html"
python3 -B publication/check_portraits.py "$out/portraits.html" "$out/portrait-trial"
python3 -B publication/check_reader.py "$out/sections.html" "$out/section-trial"
ref=$(python3 -c 'import json; print(json.load(open("output/pdf/sources.json"))["commit"])')
python3 -B publication/atlas.py "$out/pdf" --rev r09 --commit "$ref"
```

照合先は [顔](output/portrait-check.json) ・ [断面](output/browser-check.json) ・ [資料集](output/pdf/sources.json)。ページや画像、内部リンク、データ出典の一致を確認する。HTML の直接起動、別環境、GUI、アニメーションや実ゲームは結果に含めない。
