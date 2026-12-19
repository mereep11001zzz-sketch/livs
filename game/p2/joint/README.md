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

### 判定の範囲

[修正後の486件](after.csv)でHR・HU・URの組合せに交差なし。骨端からの距離標本はHRで0.4265〜2.7737 mm、HUで1.2335〜2.3257 mm。URの最小標本は約3.2〜4.7 mmで、尺骨と橈骨の関節面や前腕の回旋には追加調整が必要。3 mmはこの試作の上腕骨側だけに設定した目標。

[静止208件](report.csv)では追加した腕の組織間と、腕内部・皮膚間の交差0。動作中に上腕二頭筋短頭が上腕筋に重なった[途中の測定](rigid.csv)をもとに、Fの左肘の屈曲時だけ短頭の通り方を補正した。[動作72件](motion.csv)で骨同士の交差は12件から0件。筋束同士10件から4件、筋と骨36件から20件に減少。筋と支持層の交差は38件のまま。全項目の合格には至らない。動作の数字はヘッドレスで9姿勢を抽出した検査。実機の連続記録は次の別試験。

### 実機の記録

P2.24の専用試験先の5ファイルとリンクを検査して、P2.25のZIP全体を別の場所に展開し、5点の照合後に検査先だけを交換。[開始前](../evidence/joint25/before.png)と[終了後](../evidence/joint25/after.png)の矢印・I字の白黒背景の実描画を確認。補助ポインター、常設版と本人のセーブを維持。本人による試遊は未検証。

[Windows実行の前提と安全確認](../arm/README.md)を満たす場合のみ、同じ試験専用リンクと未使用の記録先で次を実行。動作は自動操作。Gの後にFで内部、Kで運搬、Lで筋を重ね、Lで戻し、右ドラッグとホイールで比較、Fで体表、Eで手、Gで解放してからFで関節へ戻す。関節位置に追従するカメラで、上腕と前腕の一部だけを表示する。

```powershell
foreach ($s in "bench","joint") {
    python "$g/play_win.py" $link $exe P2.25 "$runs/body/$s" --suite $s
}
foreach ($s in "full","restore") {
    python "$g/play_win.py" $link $exe P2.25 "$runs/$s" --suite $s
}
```

[取得済みのログ](../evidence/joint25/joint-run.jsonl)と[joints.npz](../evidence/joint25/joints.npz)のフレーム番号は0始まり。カメラに映っていない間も、3本の骨に対して描画直前の骨姿勢と重みを反映したワールド座標を採取。端から端まで同じフレーム順で動画化した。保存した頂点から[実機の骨端の表](../evidence/joint25/live.csv)を生成。表のviewは骨の拡大表示中が1、皮膚・手の表示中が0。骨の座標はCPUで再計算した値で、GPU画素からの推定はしていない。

既存の証拠から独立に検算する手順。実行用12点を再変換し、同梱物と実機証拠を確認した[再取得ログ](../evidence/joint25/retrieval.log)も参照。

```powershell
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/joint/runtime.py" -- "$root/live.csv"
if ((Get-FileHash "$root/live.csv").Hash -ne (Get-FileHash "$g/evidence/joint25/live.csv").Hash) {throw "live.csv"}
python "$g/joint/audit.py" ffmpeg
```

### 実機結果

[実測ログ](../evidence/joint25/audit.log)の live.csv は全628フレーム。左肘の3組に三角形の交差0。HRの距離標本0.4805〜2.6328 mm、HU 1.2698〜2.3769 mm、UR 3.3334〜4.6315 mm。姿勢ごとの角度と距離は[実測表](../evidence/joint25/live.csv)に収録。フレーム間の接触は未判定。右手の運搬、関節面の自然さ、周囲の筋・腱・支持組織との交差は別課題。

最初の検算では carry 区間の先頭も運搬終点にあると仮定して失敗した。M0の52番は移動中で、68番で終点にある。[検算コード](audit.py)で運搬の進行量から毎フレームの期待位置を求め、終点、皮膚表示、筋表示、回転、手元表示で最終位置を維持することを同じ記録から再検査。手の実接触面の符号付き隙間と小物の内部への交差も同時に検査。

記録を新規作成する場合は、既存の証拠と別の作業用コピーで空の evidence/joint25 に操作前後のカーソル確認画像を保存し、`python game/p2/joint/collect.py $runs ffmpeg $stage` を実行。Blenderで上記の runtime.py の出力を evidence/joint25/live.csv に置き、検算する。アーカイブには生成元、取得コミット、ZIP、動画と静止画の照合先を[README](../README.md)に記録した。
