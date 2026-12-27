---
name: livs-audit-signed-static-asset
description: LIVS独自の静的三角形原本を、Blender 4.3.2の限定glTF/GLB出力と別途固定したsource truthから検査する。符号付き階層変換、単位、面向き、一定の不透明PBRを照合する。一般glTF、UV付き符号変換、描画・物理は対象外。
---
# 静的符号付き資産の厳密プロファイル検査（限定認定）
対象はプロジェクトで定義したR3閉形式（1 scene index 0、POSITION/NORMAL/indicesのみ、元の独自assetId・単位m・mirrorIntent、定数PBR、不透明・発光なし、実Blender出力で観測したdoubleSided:true）。正のスケールのみのR1とは別。glTF一般で有効な負scale、UV、材質や片面等を不正規格と呼ばず、このプロファイルの対象外として扱う。
1. 独立に作った原本のsource truth（頂点、法線、親、行列、材質、ID、鏡像意図）をエクスポート前に固定し、受入側は信頼できる別ルートでそのSHA256を照合する。出力glTFから期待値を捏造しない。完成済み外部モデルを流用せず、参照元・利用権を別に記録する。
2. `python w141-asset-r3-strict/strict.py FILE.glb SOURCE-TRUTH.json`（または外部buffer .gltf）。終了0と `strict_preflight=true`, `r2.pass=true` を両方必須。プロファイル外・矛盾・負例・解析例外は不受理。規格そのものへの適合、実ゲーム描画やカリングの合格とは別。
3. 実行前に下記SHAの依存原本を確認。グローバル変換determinantが負なら前面巻き順が逆転する。意図的な負scaleと意図しない鏡像を分け、二重鏡も全体determinantで判定する。実画像や動作の合格は独立の試験。
4. 回帰：`w141-asset-r3-strict/test.py` と `w141-qa/strict-asset-check.py` を凍結原本とともに再実行。R2の8独立偽通過を履歴として残す。新要件は新契約を固定してから検証。依存版変更・不合格・未確認の必須項目があれば認定を解除する。

固定実行環境：Python 3.12.16、NumPy 2.3.5、Blender 4.3.2出力。規格参照 [Khronos glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)。LIVS原作コード・原作fixtureを対象にしたものであり、第三者モデルや規格本文を複製していない。
