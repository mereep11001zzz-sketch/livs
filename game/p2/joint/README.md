# P2　肘の骨端の検査

[3b360b0](https://github.com/mereep11001zzz-sketch/livs/tree/3b360b0a2211e5ccc0b2954a0d213fe26bbe5eda/game/p2)のローカル・リモートの先端と未変更を確認して再開。P2-01・03、H02・H08。成人男女の左肘。前段の[腕の三角形検査](../arm/README.md)では把持中に女性の上腕骨と橈骨が交差した。

## 判定と根拠

2026-12-20 JST、radiocapitellar articulation flexion elbow radial head capitellum flexion axis で検索。[Clinical anatomy and biomechanics of the elbow、2021年版](https://pmc.ncbi.nlm.nih.gov/articles/PMC8258984/)の図2、3周辺の本文。上腕骨小頭と滑車の面、回転軸、前腕の回旋に伴う橈骨頭の移動を区別する。論文の記述参照のみ。画像と3Dデータの使用なし。単一方向の回転で全員の生体関節を代替できるとは判断しない。

[Godotで頂点採取](scan.gd) → [三角形の検査](scan.py)。手に追従させていない既存の固定小物へ接近する51段階と運搬30段階。基準体と、上腕長・前腕長を逆方向に動かし肩幅と手首幅も変える2体型の計3種類。男女で計486件。骨は近遠共通。支点と手の軌道を変えず、骨端の形と位置を調整して次を調べる。

- HR 上腕骨と橈骨、HU 上腕骨と尺骨、UR 尺骨と橈骨。全三角形の交差ペア数0を狙う。骨端の64頂点ずつから相手の最近接面への距離を両方向で調べる。signed は外向き法線を考慮した最小値、nearest は符号なしの最小標本、単位は mm。角度はForeLの局所回転量。生体測定値とは区別。
- 骨を離すだけでも交差は消える。そこで全姿勢でHRとHUの骨端の最小標本を各0〜3 mmに収めることも試作の目標とする。面の隙間と稜線同士の最短距離は別。軟骨厚、靱帯、接触圧は未検証。
- 皮膚、他の組織、手指の接触への影響を別に判定する。生体の自然さとH02・08全体の合格は保留。

[修正前](before.csv)。F基準のステップ22、50.1406°で上腕骨と橈骨の交差が始まり、最小標本は−2.7547 mm。3体型で176件。Mでは交差が出ない一方、尺骨との最小標本は基準で最大18.9337 mm離れる。

## P2.25　実装と再現

[編集原本](../master/Adults.blend)のStructureM・FとMuscleM・Fを変更。肩から肘までを一律に短縮せず、末端で外へ張り出す部分と前腕骨側の受けを編集した。骨端の各輪は16頂点。上腕骨5段、橈骨と尺骨を各4段、左右で各原本416頂点。駆動リグのForeL・Rで上腕と前腕を接続し、骨端付近の面が回転するようにした。これは形状の近似で、関節軟骨や靱帯による拘束はない。

- [作成コード](../src/condyle.py)はP2.24の原本に1度だけ適用する。肩と肘の筋経路のうち、上腕二頭筋・上腕筋・上腕三頭筋・前腕の屈筋側などの端を個別に調整。基準・到達・保持・運搬での頂点と相手の面の距離から調整量を試し、支持層との重なりも見ながら手直しした数値を保存。同じ姿勢での再試験は独立した評価ではない。
- [骨だけを変更した段階](bones-only.csv)で筋と骨の交差が再発。[経路を調整した途中版](tendons.csv)ではFの上腕二頭筋短頭が支持層と交差し、軽量版の運搬時に上腕三頭筋の端が皮膚を通過した。短頭の収束、尺骨に向かう三頭筋の経路を再調整。記録は[前段の検査項目](../arm/README.md)と同じ。
- [皮膚と支点の照合](same.log)で、男女各2段階の外皮、支点、手のデータ、前腕骨を回す補助骨はP2.24と一致。作用する骨端と筋の経路を変更した。把持の成功判定は引き続き手の接触面と保持力で行う。
- [実機用の拡大表示](../app/joint.gd)はゲーム本体と同じStructureから左腕3本のインデックス、頂点、法線、骨の重みを取り出し、同じSkeleton3Dとスキンで描画する。上腕骨を淡黄、尺骨を緑、橈骨を赤にした。ForeLの局所回転角は比較用。腕の挙上角や臨床の屈曲角とは異なる。

### 手順

[前段の変換手順](../arm/README.md)で現行の原本から `$stage` を生成して、以下をリポジトリ直下から実行。前版の原本から変更を再現する場合に限り、`blender --factory-startup -b -Y 旧版/Adults.blend --python-exit-code 1 --python game/p2/src/condyle.py -- 新規/Adults.blend` を先に実行。変換データの比較用に前版も別フォルダーへ変換する。

```powershell
$env:LIVS_JOINT = "$root/joint.jsonl"
& $godot --headless --path $stage -s (Resolve-Path "$g/joint/scan.gd") --quit-after 100
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/joint/scan.py" -- $stage $env:LIVS_JOINT "$root/after.csv"
python "$g/joint/same.py" $previousStage $stage
```
