# DV01　補完四面を使う範囲

2026-12-24 07:57 JST の追加決定を、[初版の独立レビュー](../qa/review-r01.md) を保存した時点から適用。初版 [04513df7](https://github.com/mereep11001zzz-sketch/livs/tree/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01) はそのまま保持する。初版に後から四面の入力を帰属させない。

## 入力を確認する

作業起点は a75259de。追加参照の固定版は [9d0d920d](https://github.com/mereep11001zzz-sketch/livs/tree/9d0d920d715d77c243efc0890fc014a18120ec8c/docs/design)。対象の3ディレクトリは起点と同内容。原画、整列図と各元画像を開き、補完の左右・背面、下着と体操着の差を作者と確認した。作業枝に参照枝の変更は取り込まない。`python3 -B views/intake.py` で [17件のファイルと4対の過去のマスク](inputs.json) を検証できる。

- [採用原画](../../../human-liv-adult-reference-r02/original-concept.png) と作風の観測できる範囲が最優先。次が解剖上のつながりと既決の設計寸法。横顔、耳や背面、髪や服から見えない位置は補完として記録する。
- [R03の整列図](../../../human-liv-baseline-r03/turnaround-aligned-r03.png) を目視し、測定は縮小・文字入れ前の [正面](../../../human-liv-adult-reference-r02/original-hair-off-draft.png)・[男性の横と後](../../../human-liv-baseline-r03/M01-hidden-angle-draft.png)・[女性の横と後](../../../human-liv-baseline-r03/F01-hidden-angle-draft.png) で行う。正面の髪なし補完にも原画との差がある。
- [R02の全身と頭部](../../../human-liv-adult-reference-r02/README.md) を別条件として扱う。全身は [男性](../../../human-liv-adult-reference-r02/male-body-r02.png)・[女性](../../../human-liv-adult-reference-r02/female-body-r02.png)、頭部は [男性](../../../human-liv-adult-reference-r02/male-head-r02.png)・[女性](../../../human-liv-adult-reference-r02/female-head-r02.png)。全身の肩幅、肘や指の前後位置、下着の脚口は R03 と異なる。
- [既存の対向面監査](../../../human-liv-silhouette-audit-r02/README.md) の閾値32、2 mm 格子、頭頂20 mm と足元40 mm を除くマスクを再読込した。正背の IoU は男性88.98%、女性85.64%、両側面は男性94.93%、女性96.21%。各画像に別々の形、姿勢と投影が含まれる。過去の占有上限値、旧3D、相手の体表は使用しない。一つの輪郭に見える腕と腰から骨盤の奥行を逆算しない。
