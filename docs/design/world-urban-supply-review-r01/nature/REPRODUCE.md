# WORLD105 自然監査：再現手順

既存Git原本を変更せず、別作業ディレクトリで実行する。Python 3.12、NumPy 2.3.5、SciPy 1.17.0、Pillow、Matplotlib（日本語Noto CJK）を使用した。

必要な入力はGitの固定 `dfdb08593ba1fd0f22d278876f67952019c9668c` の地図参照・アトラスと、WORLD101の復元物、WORLD104 R4候補、WORLD105人口グリッドおよび都市候補である。WORLD101の分割保存されたNPZは先に既存の復元手順で元の `docs/design` 配下に再構成し、SHAを照合する。WORLD101の元バイナリ全体の一致を前提とせず、保存済み復元台帳のSHAを使う。

環境変数：
- `LIVS_PROJECT_DESIGN`：固定Git checkoutの `docs/design`（world-borders、world-minashiro、world-cities、world-land-use 等）
- `LIVS_W101_DESIGN`：復元済み自然原本 `docs/design`（world-elevation、world-water-terrain、world-climate-fronts、world-water-network、world-soil、world-resources、W62/W65計算コード等）
- `LIVS_W101_MANIFEST`：WORLD101 recovery-manifest.json（復元NPZに対するSHA台帳）
- `LIVS_W101_COUNTRY_DIR`：WORLD101 country-ledger.json.gz のディレクトリ
- `LIVS_W104_DIR`：WORLD104 N08-R4-detail.npz、R4-review.json のディレクトリ
- `LIVS_W105_POP_DIR`：WORLD105 country-grid-summary.json、population-candidate.npz、validation.json のディレクトリ
- `LIVS_W105_URBAN_DIR`：WORLD105 local-hubs-for-global.json、validation.json のディレクトリ
- `LIVS_W105_OUT`：この監査用の出力先。既存原本と異なるディレクトリを指定する

実行例（変数は実際の復元場所に差し替え）：

```bash
mkdir -p "$LIVS_W105_OUT"
git -C /path/to/LIVS show dfdb08593ba1fd0f22d278876f67952019c9668c:docs/design/world-map-draft-r03/landmask-rle.json > "$LIVS_W105_OUT/r03-landmask-reference.json"
git -C /path/to/LIVS show dfdb08593ba1fd0f22d278876f67952019c9668c:docs/design/world-map-draft-r03/earth-hybrid.py > "$LIVS_W105_OUT/earth-hybrid-fixed.py"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR="$LIVS_W105_OUT/mpl"
python /path/to/audit/reference-replay.py
python /path/to/audit/diagnose.py
python /path/to/audit/reconcile-w105.py
```

R03陸マスクSHA: `45a7723efdf2f1badb7a3d6dd5d5592a0743e725285aeb3bb2808dbc41b032c0`。再計算ラスタ core/filled のSHAは元アトラス記録に完全一致する。旧人口数値は保持し、最後のreconcileでW105候補を別フィールドとして付加する。再実行順序は上記の通り（reconcileの単独繰り返しではなくdiagnoseから再作成）。元R03 mask と earth-hybrid はGitに存在するため重複保存不要。reference-raster.npz は再生成結果であり、元バイナリの完全一致は主張しない。

全て設計・監査診断のみで、実地理、政治的領域、実水源や実供給、土地利用の正式採用は行わない。
