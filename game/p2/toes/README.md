# P2-01〜04・06　H08、H09　足指と蹴り出し

開始時は[レビュー枝のP2.36](https://github.com/mereep11001zzz-sketch/livs/tree/3d997fe75493f89617c801659f17ff86729346c3/game/p2)と手元の履歴が一致し、変更なし。[元のWin64試験](../evidence/foot36/live.csv)から定常歩行の支持足を[抽出](previous.py)した[旧版の結果](before.csv)。支持側の1歩の終盤（進行率0.90以上）でも踵は床から最大1.496 mm。足指が足の剛体に含まれ、前足と踵の離床時期を分けられなかった。

## 根拠と検査の区分

- [Malhotra、Davda、Singh、EFORT Open Reviews 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5367573/) の小趾側の解剖、図1を説明する本文。短趾屈筋は中節骨側、長趾屈筋は末節骨側へ向かう。第2〜5趾で付け根と2つの指節間関節を区別し、短い屈筋の経路が追従するか調べる。母趾は[足底図](../foot/README.md)の2節を引き継ぐ。P2-01・03。
- [Nawoczenskiほか、JBJS Am 1999、81巻3号370〜376頁](https://pubmed.ncbi.nlm.nih.gov/10199275/) の抄録、MethodsとResults。33人での母趾の歩行中の背屈と踵上げでの背屈の平均が異なるため、能動操作の上限を歩行の実測値に流用しない。歩行中の平均42度は参照値で個体別の目標値ではない。P2-03・H09。PMC4266096 は直開き時に認証表示のため本文未確認。どれも文献の参照のみ。文章・図・外部モデルの同梱なし。
- [P2.33の支持足の条件](../gait/README.md)を継続する。支持中は前足の高さ±2 mm、同じ接触点の1枚間と接地区間での水平差2 mm以内を検査する。踵は離床を許す区間と平らに接地する区間を区別。1歩の終盤で踵が20 mm以上離れた画面を男女・左右・近遠で確認する。20 mmはLIVSの試験上の最低値。荷重や床反力の測定を意味しない。
- P2-02・03・04・06。体型変更後の骨の支点追従と局所の動作、静止・歩行・しゃがみと停止、近遠の外皮と内部の交差、保存後の一時姿勢解除を調べる。形状の試験用入力と、その後の別入力を区分する。

## 原本と歩行の変更

[編集工程](../src/toe_rig.py)で通常成人と専用前腕の両方に片足14個の可動支点を追加。[骨端と重み](../src/toes.py)を個体ごとに作り、各足の向きに沿って屈伸する。支点は中足骨と基節骨の間、指節骨同士の間に設定。付け根の背屈と指節の屈曲を分けた。母趾は指節間1か所、第2〜5趾は2か所。屈曲に連れて短い屈筋の末端を追従させる。動作用の短母趾・短趾屈筋の簡略形状は通常成人の内部層にのみ含まれる。

- 歩行の開始と定常時、1歩の58％から踵を上げ、足指の付け根を最大30度反対に回す。続くステップ序盤の10％まで前足を残してから遊脚へ移行する。[歩行側のIK](../app/stride.gd)で左右別の足首位置を膝と股関節の解に渡す。[足裏補正](../app/toe_roll.gd)は、体型ごとに前足の頂点を骨の重みで合成して回転時の最低点の高さを求める。前後ずれを補う外皮形状を左右別に持ち、足裏側の支持層を最大20％圧縮する。20％は試作の交差回避量で、生体計測値ではない。実荷重・筋力と接触圧は計算していない。
- [途中の交差と同条件の再試験](faults.csv)。web は最初の310画面の指間の折れ。外皮を整理した後に指の重みを求め、指間の末端に隙間を確保した。旧版の女性の外くるぶし・脛と皮膚も交差しており、皮膚の横断範囲に合わせた。足首を細くした男性で残る腓骨の交差（shank）は外側の軸を別に調整した。
- 旧版の肘の補正基準を外皮変更と同期しないと書き出しが停止した。肘以外の更新もポーズ見本とその比較元に同量反映。足先を保護して元の総頂点数に削ると、他所の簡略化が進み、女性の軽量版でしゃがみの補正上限を超えた。足首より上の頂点数を維持するよう軽量化の比率を変更。男性の軽量版の内くるぶし（ankle）は局所の三角形を保持するよう追加修正した。
- 支持中の前足で、接触し続ける各頂点の水平差の最大がM 4.05 mm、F 4.37 mmと目標を超えた。足裏の前後のずれを補正すると、前足パッドと外皮の交差が発生した（support）。歩行時に支持層も変形するようにし、同じ562画面で検査。表示変更や近遠切替をまたいだ別の画面同士を連続接地と扱う測定ミスも修正。ヘッドレスではブレンドシェイプの描画用配列を読めず、切断表示だけを除外。実描画は別に試す。
- 個別の指を確認する操作量は、反らすときは付け根17度、曲げるときは付け根13度の背屈と指節間23度（小趾側の末端は14.03度）。踏み込んで曲げる動作や、文献と同一の歩行の再現は未達。

## P2.37　検査結果

- [Windows自動操作](../evidence/toes37/foot-run.jsonl)、[座標と骨行列](../evidence/toes37/foot.npz)、[三角面・関節角・移動量](../evidence/toes37/live.csv)。足首より下の皮膚とその近傍を含む安静時高さ230 mm未満の頂点を追跡。左右の足をそれぞれ検査し、骨・筋腱・支持層と皮膚の交差、非隣接の皮膚面、内部同士と下腿骨遠位の交差は836画面×4足で0。皮膚の頂点共有面は自己交差検査の対象外。左右の脚の干渉は下記の別試験で検査。足の各支点を親骨と子骨でワールド変換した差は最大0.00048 mm。支持層を表示したときは、補正後の実行時の内部頂点と、編集値および角度から再計算した座標が最大0.000017 mm差。
- [足の動画](../evidence/toes37/foot.mp4)の0始まりの[画面番号](../evidence/toes37/foot-stills.json)。25で付け根を反らし、79で指節を曲げた。130・168・206・244・282が母趾から小趾まで1本ずつ反らした画面。足首基準で、左右・男女の選択した指先の標本点は最小13.21 mm移動し、残り4本の先端の移動は最大0.00001 mm。指節を曲げた時にも同じ5通りを測定。指の水かきに相当する根元の皮膚は隣の指にも影響する。独立した形状パラメーターは未実装。
- 356は近景、482は軽量版の左足の蹴り出し。371と497で右足も検査。該当する8例の後足は床から40.38〜45.25 mm、前足は0.01 mm以内。後足の値はかかと側の領域の最低点で、踵骨の中心ではない。634・646・658・670は歩行を速度1/4から一時停止し、同じ位相で層を切り替えた。歩行中の支持側の前足高は最大0.011 mm。連続画面で同じ前足頂点が床から2 mm以内の場合、1枚間の水平移動は最大1.387 mm、接地開始からは最大1.334 mm。追尾表示用の移動を差し引き、カメラ変更・近遠切替・非連続画面はつながない。歩行速度はゲーム内の更新刻みを基準とし、撮影中の実時間とは分けた。
- [足の保存設定](../evidence/toes37/edited.json)はMとFで別々の6項目。835で足指の最大屈曲23度。836から別プロセスで設定を復元。指角度が0度になり、一時停止や切断表示は残らない。 [実機の起動・再起動と操作](../evidence/toes37/audit.log)。P2.36と同じ専用ショートカット・exeのパス・実行ファイルのハッシュ、異なるPCKと画面IDを確認。[操作前](../evidence/toes37/before.png)と[操作後](../evidence/toes37/after.png)の矢印とI字カーソルは一致。本人試遊は未検証。
- [男性](../evidence/toes37/limitsM.csv)・[女性](../evidence/toes37/limitsF.csv)は91組の体型で左右、近遠、安静・反らす・曲げるを交差させた2,184件。ソース固定後にSHA先頭12桁から生成した16組で[男性](../evidence/toes37/newM.csv)・[女性](../evidence/toes37/newF.csv)を384件追加。足と下腿骨遠位、外皮の対象面に交差なし。立位の姿勢で形状と関節を計算した検査。これら全例の実機歩行は未検証。
- P2.33と共通のヘッドレス歩行で[通常・複合・体節差](../evidence/toes37/stride-base.csv)、[しゃがみ](../evidence/toes37/stride-bend.csv)、[両端](../evidence/toes37/stride-bounds.csv)、[専用前腕と成長比較](../evidence/toes37/stride-variant.csv)、[24・60・120 Hz](../evidence/toes37/stride-timing.csv)の計4,334画面。両脚を含む皮膚の非隣接面の交差0、前足の連続接地開始からの水平移動最大1.44 mm。成長比較には成人の指を転用していない。専用前腕は左手右手の差を持つ原本で、両足に新しい関節を備える。
- 軽量版の皮膚頂点はM 6,689→7,360、F 7,376→7,938。原本の外皮は各12,502。手と前足に加えて内くるぶしを保護したため、軽量版でも一部の負荷は上がった。[18条件各140区間](../evidence/toes37/bench-run.jsonl)と[プロセス別の標本](../evidence/toes37/os.json)を参照。作業用の旧髪バイナリと書き出しの差は[軽量版の頭皮への固定位置](../evidence/toes37/roots.csv)で、Mの最大1.364 mm。近景とFの差は0。頭髪の原本は変更していない。胸郭拡大と基準で集計値が一致したため、両者の入力座標が別であることも再取得ログにSHA-256で残した。再変換後のヘッドレスで3髪型、頭部3条件、近遠、男女、各12姿勢を[基準](../evidence/toes37/hair-base.csv)と[胸郭拡大](../evidence/toes37/hair-chest.csv)で調べた。合計864件で毛根と皮膚の距離は最大0.00013 mm、毛根の固定区間を除く毛幹・下地と皮膚の交差は0件。髪同士の重なりや毛先の自然さは別判定。

## 手順

原本から生成する場合、作業先を空にして [P2.36](../foot/README.md) のコマンドで旧版を prior、旧版の12ファイルを baked36 に準備する。repo は [P2.37の検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/f10d781b8958b409a7db51290e0752b439a138c6/game/p2)。新しい原本は既存ファイルに上書きせず、次のように作る。配布版は保存済みの master から書き出した。Blender 4.4.0、Godot 4.5.1 stable と同版のWindowsテンプレートを使用。`$godot` はGodotコンソール版、`$ff` はFFmpegのパス。

```powershell
$g='repo/game/p2'
foreach($a in 'Adults','Forearm'){
 blender --factory-startup -b -Y "prior/game/p2/master/$a.blend" --python-exit-code 1 --python "$g/src/toe_rig.py" -- baked36 "next/$a.blend"
}
python "$g/build.py" --godot $godot --out export37
```

[ZIP内の5ファイル](../dist/LIVS-P2.37-Win64.json)を展開し照合。Dドライブの試験専用フォルダーだけを一式差し替える。専用リンクの変更なし。常設版や実データは使用せず、新規の試験フォルダーを使う。画面操作の直前と直後に専用作業先から `python repo/game/p0/tests/cursors.py` で矢印・I字の白黒背景の実描画を確認。異常や未確認のまま操作しない。補助ポインターを維持する。

```powershell
foreach($s in 'bench','foot','restore'){
 python "$g/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.37 "runs37/body/$s" --suite $s
}
foreach($s in 'full','restore'){
 python "$g/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.37 "runs37/$s" --suite $s
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/toes/replay.py" -- runs37/body/foot foot.npz
```

[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/f16890b0fc10ea1fcad00ac7eb81f80d9088340b/game/p2)を取得し、[前版と共通のベイク手順](../foot/README.md)で当該版の原本から作った12ファイルを baked に置く。audit は Python、NumPy、Pillow、FFmpeg で動く。replay は実機のバイナリ座標と行列を照合し、同じ[測定表](../evidence/toes37/live.csv)を出力する。静止画と動画の収集処理は [collect.py](collect.py)。既存動画を上書きしない。

```powershell
$ev="$g/evidence/toes37"
$seed='f10d781b8958b409a7db51290e0752b439a138c6'
python "$g/toes/audit.py" $ff
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/toes/replay.py" -- baked "$ev/foot-run.jsonl" "$ev/foot.npz" live.csv
foreach($s in 'M','F'){
 blender --factory-startup -b -Y --python-exit-code 1 --python "$g/toes/limits.py" -- baked "limits$s.csv" $s
 blender --factory-startup -b -Y --python-exit-code 1 --python "$g/toes/limits.py" -- baked "new$s.csv" $s $seed
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/toes/knee_baseline.py" -- baked knee.csv
python "$g/toes/roots.py" baked36 baked roots.csv
python "$g/toes/hair.py" $godot baked haircheck
Copy-Item -Recurse "$g/app" scratch
Copy-Item baked/*.bin scratch/
foreach($key in 'base','bend','bounds','variant','timing'){
 $env:LIVS_GAIT=(New-Item -ItemType Directory "run-$key").FullName
 $env:LIVS_GAIT_EXTRA=$key
 & $godot --headless --path scratch -s (Resolve-Path "$g/gait/sample.gd")
 blender --factory-startup -b -Y --python-exit-code 1 --python "$g/toes/gait.py" -- baked "run-$key" "stride-$key.csv"
}
```

[再取得と再計算の記録](../evidence/toes37/retrieval.log)。残る課題は足首の筋腱の連動、[膝蓋骨の代理形状と皮膚の交差](../evidence/toes37/knee.csv)（[別検査](knee_baseline.py)で安静時に片膝38〜52組）、荷重時の足底と指の変形、体幹と腕振りの自然さ。手の筋腱、親指、髪の写実感の判定も引き続き必要。
