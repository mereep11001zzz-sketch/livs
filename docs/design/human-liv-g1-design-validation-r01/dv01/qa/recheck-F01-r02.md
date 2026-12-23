# F01 r02｜足裏の接触報告を再検証

**両姿勢とも誤検出。指定された2枚の三角形間の最短距離は約 1.659596 mm。** 形状、床高さ、計算の許容幅は変えていない。床に触れる足裏のうち、離れた2面を同じ体表内での接触と誤判定していた。

## 独立した距離計算

[固定撮影版](../F01/r02/study.blend) を別起動の Blender 4.3.2 で読み、[検算コード](floor_check.py) で `Body` の三角形 A = 574140、B = 575709（0始まり）を抽出。変換行列は単位行列。保存された座標を二進値のまま有理数に変換してから mm に換算した。フレーム1・2の全頂点と全三角形番号の SHA-256 は各監査結果と一致。[実座標・分数・照合値](F01-r02-floor-proof.json) に保存した。

最近点は A の頂点287803と B の辺287808→288590上の点。辺の始点からの比は 5646195438 / 6428960597。両点の差を d とする。両面の全9通りの頂点差 v について、内積 d·v が d·d 以上であることを有理数で確認した。面上の任意の2点の差はこの9通りの凸結合なので長さは |d| 以上になる。実際に上の2点で等号が成り立つ。距離の二乗は両姿勢で 623010101070519793265625 / 226198941789287511752704 mm²。

## 誤検出の理由と再検査

- 旧版の[制作版](floor-history/source-audit.json) と[撮影版](floor-history/audit.json) は両姿勢で `touch` 各1組。2面の外接箱は重なる。A の1頂点は床上約 3.93 × 10⁻⁸ mm。ほぼ平行な2面で一部の頂点を面上とみなした結果、交線方向に投影した区間を過大に見積もった。このため体表が不正とされ、別部品の距離の内外判定も保留された。
- [修正版](mesh_check.cpp) は `touch` 候補に限って、各面の法線と各辺の外積方向に両面を投影する。いずれかの軸に従来の 10⁻⁷ mm を超す隙間があれば接触を除外する。横断、同一平面の重なり、重複の判定は変更なし。一般の数値限界は[検査範囲](README.md)参照。
- [回帰試験](test_audit.py) は離れた斜めの2面とその順序反転、実際の点接触、辺接触、浅い横断を追加。旧版では離れた2面の試験が失敗。修正後は[従来49件と追加5件](synthetic-r02.json)がすべて通った。
- 新たに別起動で検査した[制作版](F01-r02-source-recheck.json)・[撮影版](F01-r02-recheck.json) は両姿勢で接触0組。別部品の全頂点・全三角形重心でも体表の内部や内外未解決の標本なし。統括の再実行結果 [制作版](../F01/r02/source-audit.json)・[撮影版](../F01/r02/audit.json) とそれぞれバイト一致。原画との外観判定は別に行う。

## 手順

`dv01` で実行する。r02 の制作版は SHA-256 `03cadbc7b23b5d3607f58196c1589308085f7e746b039bdb3b86bcdc0ea897e1` の `F01/source.blend` を使用する。後継版に切り替えた場合も固定の撮影版から距離検算は単独で行える。旧版再現は [04513df7 の検査器](https://github.com/mereep11001zzz-sketch/livs/tree/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01/qa) を手元に置いた場合の手順。旧版・修正版とも保存済みの判定を上書きしない。

```sh
set -eu
out=$(mktemp -d)
run_check() {
  blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 -P "$@"
}
run_check qa/floor_check.py -- F01/r02/study.blend "$out/proof.json"
cmp "$out/proof.json" qa/F01-r02-floor-proof.json
python3 -B qa/test_audit.py "$out/tests.json" --stress
cmp "$out/tests.json" qa/synthetic-r02.json
audit_both() {
  mkdir -p "$2"
  run_check "$1" -- F01/source.blend "$2/source-audit.json" --person F01
  run_check "$1" -- F01/r02/study.blend "$2/audit.json" --person F01 \
    --revision r02 --source-report "$2/source-audit.json" --readback F01/r02/readback.json
}
audit_both qa/audit.py "$out/new"
cmp "$out/new/source-audit.json" qa/F01-r02-source-recheck.json
cmp "$out/new/audit.json" qa/F01-r02-recheck.json
# 旧版の qa ディレクトリを OLD_QA で指定した場合のみ誤検出を再現
if [ -n "${OLD_QA:-}" ]; then
  audit_both "${OLD_QA}/audit.py" "$out/old"
  cmp "$out/old/source-audit.json" qa/floor-history/source-audit.json
  cmp "$out/old/audit.json" qa/floor-history/audit.json
fi
```

r01 の保存結果は旧版のまま。修正版での[初版断面検算](verify_sections.py)は727,516点すべてについて同一結果で、[初版の出力](section-test-r01.json)との違いは `mesh_check.cpp` の SHA-256 のみ。r01 の JSON をバイト一致で再現する場合は 04513df7 を使用する。
