# Cloud での確認と再現

試験ディレクトリは `docs/design/livs-deformable-validation-r01`。対象の履歴と SHA を先に確認する。ここでは同じ Cloud 上で既存のツールのみを使った。人の PC や別エンジンには依存しない。

## 1　隔離取得

| 内容 | 固定コミット |
|---|---|
| 設計枝で指定された起点 | `a29dca5e50356be6a872605d4360dd19feaeaa8f` |
| 最終の Blender と C++ 基準データ | `2015cc21eaef64d35dca21dc63f0eab2bf8e5e63` |
| 初期不良と独立検査 | `52d6dffca94bfff7da2adb4a586e763eb30ce03e` |
| 基準の12図、動画、17件の表まで | `91c7f24654bfed1fb94673357c6eab0dce838476` |
| 追加負例、実行コード、全原本、動画、13図の固定版 | [3096198f173937dd2e7dbff968431d7acec5af49](https://github.com/mereep11001zzz-sketch/livs/tree/3096198f173937dd2e7dbff968431d7acec5af49/docs/design/livs-deformable-validation-r01) |

検証時は設計枝と指定 SHA を GitHub で照合し、未作成だった `work/livs-deformable-validation-r01` を隔離チェックアウトで作成した。下の手順は既存作業を変更しない再取得用。新規のタスクで実行する場合も、他枝の作業ツリーを切り替える必要はない。GitHub からの取得が終わればオフラインで検査できる。

```bash
repo=https://github.com/mereep11001zzz-sketch/livs.git
branch=work/livs-deformable-validation-r01
lab=docs/design/livs-deformable-validation-r01
work=$(mktemp -d)
git clone --no-checkout --no-tags --depth 1 --filter=blob:none --single-branch --branch "$branch" "$repo" "$work/review"
git -C "$work/review" sparse-checkout set --no-cone --stdin <<'PATHS'
/AGENTS.md
/.gitignore
/.agents/skills/
/docs/design/README.md
/docs/design/production-standard.md
/docs/design/livs-deformable-physics-skills-r01/
/docs/design/human-liv-*-quant-r02/README.md
/docs/design/modeling-skill-standard-r01/README.md
/docs/implementation/livs-native-*.md
/tools/cloud/
/docs/design/livs-deformable-validation-r01/
PATHS
rev=$(git -C "$work/review" rev-parse HEAD)
git -C "$work/review" checkout --detach "$rev"
git -C "$work/review" rev-parse HEAD
cd "$work/review/$lab"
bash run.sh check "$work/check"
```

この例は取得時の作業枝先端を固定する。後続コミットがある場合に実測時のコードと証拠だけに戻したいときは、上の `rev=$(...)` の行を次の2行に置き換える。以下の版を新規取得した照合記録を、同じコード・同じ試料のまま後続の索引に追加した。

```bash
rev=3096198f173937dd2e7dbff968431d7acec5af49
git -C "$work/review" fetch --no-tags --depth=1 --filter=blob:none origin "$rev"
```

## 2　環境と入口

[実測環境](evidence/environment.json) は Linux x86-64、AMD EPYC 9V74、CPU 親和性 5、割当は 4 CPU 相当、メモリ上限 16 GiB。GPU デバイスは検出せず、Cycles の列挙も CPU のみ。Blender 4.3.2 内蔵 Python 3.13.5、外側 Python 3.12.14、G++ 14.2.0 の `__cplusplus=201703` を実行確認。数値処理には環境内の NumPy 2.3.5・SciPy 1.17.0、図版には Pillow 13.0.0、Noto Sans CJK と DejaVu Sans Mono、動画は FFmpeg / FFprobe 7.1.5 と libx264 を使用した。ダウンロード・インストール・ネット接続処理は試験コードに含まない。フル検査は同じ構成を想定した厳密比較。別バージョンで差が出たときに期待値を上書きしない。

[入口 run.sh](run.sh) の出力先は、公開フォルダーの外にある**未作成の絶対パス**にする。既存フォルダーを渡すと終了する。モードごとに独立して選べる。

| コマンド | 用途 |
|---|---|
| `bash run.sh inspect` | [SHA256SUMS](SHA256SUMS)、索引、CSV、gzip、PNG、MP4 の全フレームを検査 |
| `bash run.sh check "$work/check2"` | 上記、環境列挙、11原本の反転読出し、布と毛の基準・保存復帰・風なし、初期交差拒否、短時間接触の再計算。GitHubからの実試験はこのモード |
| `bash run.sh native "$work/native"` | 保存済みの静止入力を使って C++17 の基準、復帰、風なしと初期交差拒否のみを照合 |
| `bash run.sh pulse "$work/contact"` | [1/60秒の負例](pulse/README.md) のみを再実行し、130設定の検出結果・速度・侵入と図を出力 |
| `bash run.sh rebuild "$work/rebuild"` | 11原本を一から作り、独立リピート、幾何検査、39条件、状態復帰、負例まで再構成 |
| `bash run.sh film "$work/film"` | 保存した原本を再読込、C++ の全系列を再生成し、撮影779枚、13図、無音動画を新しい出力先に作成 |

CPU 試験は出力側でコンパイルする。CPU の6実行では過去の `frames.f64` を入力に使わない。生データは実行先のみに生成される。試験後も Git のツリーに生成物を書き戻さない。C++ に必要なのは標準ライブラリのみで、入口スクリプトと解析側には上記の Python 環境が必要。画面のない Cloud でも `-b --factory-startup --disable-autoexec` で Blender の原本を開ける。

## 3　段階別に再現する場合

次のコマンドは [run.sh](run.sh) に組んだ主要処理。全てを確認した後に同じ試験を重ねて実行する必要はない。作業場所はこのディレクトリ、`work` は上記の一時領域とする。

```bash
python3 -B src/probe.py
python3 -B src/gateway.py fresh "$work/source"
python3 -B src/audit.py "$work/source"
python3 -B src/readback.py rebuilt "$work/source"
python3 -B src/study.py "$work/source/contract" "$work/solver"
python3 -B src/readback.py full "$work/solver"
mkdir "$work/derived"
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 -P src/tangles.py -- "$work/solver" "$work/derived/cloth_intersections.csv"
python3 -B src/independent.py "$work/solver" "$work/source" "$work/derived"
python3 -B src/pulse.py "$work/single-contact"
```

個別原本の修正時は `python3 -B src/gateway.py fresh "$work/one" hair` のように末尾に条件を指定できる。全条件を前提にする `audit.py` はこの単体出力では動作しない。C++ 単体の系列は `python3 -B src/study.py contract "$work/only-hair" --kind hair` で選べる。実測時も修正後の毛の3原本と毛の19条件を差し替え、先に確定していた布のログを再使用した。新しい `.blend` ファイル自体には保存時のメタデータ差があり得る。再作成時は契約と全座標を比較し、公開済みファイル取得時にはファイル自体の SHA も検査する。

C++ 実行ファイルの直接起動例は次の通り。[全コマンド](native/run.log) では作業用パスを相対化した。

```bash
g++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -pedantic -Werror src/xpbd.cpp -o "$work/xpbd"
"$work/xpbd" native/input/cloth_base.shape native/input/cloth_base.cfg native/input/cloth_drive.keys "$work/start"
"$work/xpbd" native/input/cloth_base.shape native/input/cloth_base.cfg native/input/cloth_no_wind.keys "$work/change" "$work/start/fork.txt"
"$work/xpbd" native/input/cloth_base.shape native/input/cloth_base.cfg native/input/cloth_drive.keys "$work/resume" "$work/start/moving.txt"
```

## 4　編集原本とログの読み方

- [assets](assets/) の `.blend` は通常ファイル。GitHub の **Download raw file** で入手し Blender 4.3.2 で開く。ベイクは原本内に保存した。タイムラインの 1～61 を確認できる。編集時は自分の試験用コピーで `Specimen` の Cloth キャッシュを解放し、先頭から計算する。Hair Curves の動力学を変える場合は代理リボンを編集する。原本には評価用の固定カメラを焼き込んでいない。撮影は [film.py](src/film.py) と [cpu_film.py](src/cpu_film.py) で構成し、原本を再保存しない。
- ペアは `disk_soft / disk_firm`、`pin / pin_off`、`warp / weft`、`layers / layers_off` と `hair / hair_calm / hair_free`。pin_off は自己接触だけ無効。hair_free は球への応答だけ無効。hair_calm は風のみ停止。パラメータと境界条件の定義は [計測方法](methods.md) にある。
- 既存の `livs-blender` 0.2.0 には生地・毛の専用操作がなかった。既存サーバーは初期化と10操作の列挙に限定し、変更していない。[試験用のローカル標準入出力 MCP](src/gateway.py) は条件名だけを受け付け、作成・開き直し・再計算または抽出から選ぶ。パス、コード、未登録条件の入力を拒否する3件も実施した。通常の環境設定や許可を拡張しない。
- [実行ログ](evidence/blender.log)、[全フレーム](evidence/blender.csv)、[毛の計測](evidence/guides.csv)、[毛先対照](evidence/hair_controls.csv)、[C++ 計算履歴](native/traces/)、[独立再測定](evidence/derived/)、[撮影台帳](evidence/shots/) を収録。gzip は `gzip -dc` で展開できる。CPU の `frames.f64` は 60 Hz、行、列、XYZ と速度 XYZ の順で little-endian double。Blender の `.f32` は 30 Hz、頂点、XYZ の順で little-endian float。未加工の中間キャッシュは Git へ追加していない。
- [別取得時のログ](evidence/readback.log) と [抽出履歴](evidence/restore.jsonl) は上記の実行固定版で `bash run.sh check` を通した結果。抽出段階には比較元がないため `match` は null。直後に個別のダイジェストを照合し、`MATCH` 行で成否を記録する。撮影と全新規作成は段階別に実行済み。まとめた `film` と `rebuild` モードでの全再実行は重複を避けて省いた。ポータブル性、別GPU、別OSでの一致は未検証。
