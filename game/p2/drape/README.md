# P2.45 肩と胸に沿う長髪

出発点は [P2.44](https://github.com/mereep11001zzz-sketch/livs/tree/50ed30e49b0537a89ebf9c14578f3d085f614ecf/game/p2)。前版は首を振った姿勢に備えた余白が安静時にも残り、横から見ると前後の毛先が体から離れていた。

- DP-1。長髪の原本の自由端を、男女別の首・肩・胸・背の輪郭に合わせる。根元と次の点、短髪、カール、人体の原本は維持。静止時の実行用の帯で頭部支点から70、110、150、190、230 mm下の水平面を横切る中心線から、変形後の皮膚三角形までの最短距離を測る。前後・男女・通常と軽量を分け、同じ高さでの中央値を前版と比較。目標は全40区分で減少。値は中心線の離隔で、見た目の合格基準ではない。
- DP-2。首の傾きに応じた垂れ方、肩の動きと体型による余裕を別のモーフで与える。ゲームのキー入力で8体型、男女、通常・軽量を操作し、首振り、腕上げ、瞬き、開閉口から復帰する。各72フレームの全2,304件で最終姿勢の皮膚、毛束の元の頂点と各変形、頭の変換を実行版から取得。頭皮に固定する第一帯と残りを分け、残りと裏地の皮膚交差0、同じ帯の隣接面の向きの差90°超0を目標とする。
- DP-3。[前版の基本・胸変更・動作](../strips/README.md)の3,456件を別に再検証。4透過方式、艶、動画、保存、操作、負荷18条件と予算は従来どおり。

## 参照と適用

[AMD GPUOpen、TressFX 4 simulation changes](https://gpuopen.com/news/tressfx-4-simulation-changes/)、2017年7月20日の Bone-based Skinning と Signed Distance Field Collisions。根元を動かす仕組みと動く体表との衝突を分ける考え方をDP-1とDP-2に適用。ここでは頭部座標系への固定、変形量の調整、変形後の三角形とのオフライン検査を行う。実時間の距離場ソルバーは未実装。AMDの著作物は参照のみ。記事、コード、デモ、素材の同梱なし。方向と光の資料は[毛束の検査](../strips/README.md)と[艶の対照](../filaments/README.md)を継承。

## 失敗と変更

最初の試作では、腕上げと首振りを重ねた8体型の予備検査（12フレームずつ）で384件中25件が交差。首の傾きで髪が前後に振られた。前後を同じ強さで補正し、背面も寄せた試作では39件に増加。背側は傾きの影響を小さくし、胸側と分離した。さらに背中に近づけた試作では女性の基本条件で13件が交差。背側の余裕を戻し、沈み込む側だけを中心に体型や挙上で補う。係数はこの原本と検査のための調整値であり、実在の人体の標準値ではない。

## Windows 実行版の判定

|試験|結果|根拠|
|---|---|---|
|DP-1|40区分で中央値が縮小|[5つの高さでの最短距離](distance.csv)。下表は通常版の支点下150 mm。各区分で同じ本数の束を使用した。|
|DP-2|2,304件で第一帯外の交差0、裏地の交差0、90°超0|[操作記録](../evidence/drape45/drape-run.jsonl)、[頂点ハッシュと面の検査](../evidence/drape45/live.csv)、[動画フレーム番号](../evidence/drape45/drape-stills.json)。根元中心の最大離隔0.001153 mm、第一帯の交差683〜1,196組、最大角74.79564°。|
|DP-3|従来の3,456件で第一帯外の交差0、裏地の交差0、90°超0|[基本](base.csv)、[胸変更](chest.csv)、[通常の首振り](../evidence/drape45/replay.csv)、[監査](../evidence/drape45/audit.log)。カールの最大角は89.7335°で余裕が小さい。|

|通常版|P2.44 前側|P2.45 前側|P2.44 背側|P2.45 背側|
|---|---:|---:|---:|---:|
|M|87.828 mm|22.397 mm|64.556 mm|20.657 mm|
|F|98.488 mm|33.890 mm|69.233 mm|27.121 mm|

[試験用入力](../app/drape.gd)の順に、基準、短い首と小さい頭、長い首と大きい頭、胸郭と組織の増量、細い胴、姿勢・肩の左右差、反対方向の姿勢と脂肪、複合条件を使った。数値は造形用の係数。動作を重ねても各個体の形態設定を維持した。通常から軽量への切替まで一続きの記録。動画フレームは `(LOD × 8 + 条件番号) × 72 + 動作フレーム`。全て0始まりで、左右にMとFが並ぶ。自動化した試験であり本人の試遊は未検証。

|基準・安静|姿勢と肩の左右差・腕上げ|反対方向の姿勢・首振り|軽量の複合条件・停止後|
|---|---|---|---|
|![安静](../evidence/drape45/drape-0-0-0.jpg)|![肩](../evidence/drape45/drape-0-5-19.jpg)|![振り](../evidence/drape45/drape-0-6-28.jpg)|![停止](../evidence/drape45/drape-1-7-71.jpg)|

### 残る問題

前後の毛束が分かれすぎ、首振り中に側頭部の隙間が目立つ。複合体型で肩と毛先の距離も大きくなる。[正面の暖色領域](../evidence/drape45/paired.csv)の近遠の一致度は長髪でMが91.566%から88.886%、Fが93.009%から88.253%へ低下。眉や影も含むため個体識別や髪だけの測定とは分ける。次は同じ束数・同じ画角を保ち、軽量用に残す位置と幅を検討する。毛髪全体の写実感は未達。

[透過4方式](../evidence/drape45/optics.csv)の6条件平均で、Fringeの明度二階差は5.237、欠落率は0.606%、描画順を逆にしたときの明度差12超は0.635%。Cutoutの二階差8.149は下回った。欠落率は前版0.563%から微増した。髪の自然さはこの数値だけでは判定しない。

## 再現と失敗記録

検証時はWindowsの[開始前](../evidence/drape45/before.png)・[終了後](../evidence/drape45/after.png)に標準の矢印とI字を実描画した。未確認や異常時は画面操作を行わない。試験用の独立したショートカットと保存先を使い、常設版や本人セーブは使わない。操作中の記録用に一時的に大きな頂点列が出る。通常の試遊では記録しない。

1. game/p2 から[編集・変換手順](../filaments/README.md)で Blender 4.4.0、Godot 4.5.1 stable、同版テンプレートを使う。配布一式の再生成はゲームの検証ソースを使う。試験・監査は証拠を含む保存点から実行する。
2. 下記の前半は新しいWindows試験を行う場合のみ。前版の指定と同じ方法で空の専用試験先と試験用リンクを準備し、展開した5ファイルとリンクを照合してから使う。収録中の変形後の皮膚、GPUへ渡す帯の元頂点・変形先と変形量、頭部変換を同じ描画フレームの直前に取得する。ワールド空間の三角形検査はCPUで行う。描画済みのGPUバッファからの読み戻しはしていない。

```powershell
foreach ($case in 'body/bench','body/groom','body/drape','full','restore') {
    python play_win.py $link $exe P2.45 "$runs/$case" --suite ($case.Split('/')[-1])
}
blender --factory-startup -b -Y --python-exit-code 1 --python drape/live.py -- "$runs/body/drape" "$scratch/live.csv"
python -B locks/replay.py $godot $bake "$scratch/check" --drape --record "$runs/body/groom/run.jsonl"
```

3. 取得した保存点の再検査には次を使う。元のWin64実行では読み取った全頂点をSHA-256で固定。生の頂点列をGitに重複保存せず、ログから別の作業先に再構成して2,304件の皮膚ハッシュを照合する。JSON経由の回転量や変形量はゼロ付近に丸め差が出るため、再構成時のみ絶対差1e-7まで許容。試験時の実測値は元の取得結果を使用した。旧版の距離用データはP2.44保存点の `locks/replay.py --strips` が出力する base を指定。

```powershell
python -B locks/audit.py $ff --drape
python -B locks/replay.py $godot $bake "$scratch/replay" --drape
blender --factory-startup -b -Y --python-exit-code 1 --python drape/distance.py -- "$scratch/distance.csv" 44 "$oldReplay/base" "$oldReplay/base" 45 "$scratch/replay/base" "$scratch/replay/base"
$env:LIVS_P2_SUITE='drape'
$env:LIVS_REPLAY=(Resolve-Path evidence/drape45/drape-run.jsonl).Path
$env:LIVS_GROOM_OUT=(New-Item -ItemType Directory "$scratch/rebuild").FullName
& $godot --headless --path $bake -s (Resolve-Path drape/reconstruct.gd) --quit-after 90
blender --factory-startup -b -Y --python-exit-code 1 --python drape/live.py -- "$scratch/rebuild" "$scratch/regenerated.csv" --reconstructed $env:LIVS_REPLAY
python drape/compare.py "$scratch/regenerated.csv"
```

再取り込み後、旧検査は全髪型の変形数を5として停止した。旧版の5・5・5と新版の5・7・5を明示し、長髪の追加2成分も使って再実行。距離計算の変数参照誤りも修正後に全区分を再計算した。試験用スクリプトの修正によるゲーム本体の変更なし。[再取得結果](../evidence/drape45/retrieval.log)を参照。
