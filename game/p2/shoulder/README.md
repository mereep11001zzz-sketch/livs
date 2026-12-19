# 腕を動かした時の肩・脇・前腕の組織

P2-01・02・03・06、H02・04・05。起点 [P2.25](https://github.com/mereep11001zzz-sketch/livs/tree/7fc7630f6a1559eb3124f0def1aaf841a482bf13/game/p2)。作業コピーと codex/hl-00-review のリモート先端が一致、未保存の変更なし。前段の実行用12点の再変換記録と、動作の検査表のSHA-256を確認。

## 試験条件と資料

2026-12-20 JST、deltoid wrapping humeral head、shoulder muscle contact、pose space deformation shoulder で調査。

- [Webbほか、2012年オンライン版、PMCの著者原稿](https://pmc.ncbi.nlm.nih.gov/articles/PMC4301591/)の図1の説明と Tissue Interactions 節。骨、筋、隣接組織との接触を分けて評価する。上腕骨との交差だけをなくしても、隣の筋や支持層との交差が増えれば不合格。原稿の記述を参照した。有限要素モデル、物性値、図版は取り込まない。
- [SIGGRAPH 2014 Skinning 講義資料 v1.01、2.1節](https://www.skinning.org/example-based.pdf#page=2)の関節回転と補正形状の関係。上腕挙上・歩行中の振り・把持では別の姿勢を使い、基準形状を変更せず補正を混ぜる。講義の記述のみ参照。いずれも同梱、転載、改変配布は行わない。

## 変更前

[旧72条件](../joint/motion.csv)は男女・2体型・2解像度・9姿勢。[部位ごとの調査](before.csv)は同じ座標の内部形状のみを近景で集計し、交差ありの行を記録。筋束は端から15段、支持は15段の内外2面。ring は最初の頂点が属する段の番号で、支持は偶数が内面、奇数が外面。左右はL・R、末尾の0は上腕、1は前腕。

- 男性は腕上げで三角筋の起始側と上腕骨が交差。肩の裏側は歩行中に上腕三頭筋と上腕骨が交差する。上腕の内側では腕を半分上げると筋端で自己交差。
- 男女とも二頭筋長頭が挙上時に支持層と重なる。男性の運搬時には前腕の伸筋側も重なる。支持の内面を骨に固定して試したところM基準の挙上時に筋との交差は392対から64対へ減ったが、支持同士132対、支持と皮膚84対の交差が発生し不採用。
- 目標は同条件で内部相互、外皮と内部の交差0。追加の中間姿勢も別に記録。脇では肩の支点の81 mm下、半径80 mmの辺長比を測定。0.75〜1.5の中に5〜95パーセンタイルが入ることを今回の造形上の目安とする。生体の変形限界を意味しない。手指の到達、把持、骨端、足裏の接地と以前の体型変更を別途確認する。

## P2.26　原本と実行時の処理

[成人原本](../master/Adults.blend)の MuscleM/F に SlideRaise・SlideStride・SlideReverse・SlideReach・SlideCarry の5つのシェイプキーを収録した。肩の挙上、腕の前振りと後振り、到達と運搬で別の重みを使う。肩の起始側は端の輪をまとめて動かし、筋の末端の三角形が折れる問題は中央と向きを保ちながら閉じる面を楕円に整えて修正した。腕と支持層の内面に近い筋束に補正をかける。内部モデルはLで選択した時に更新し、実行版で数値最適化を繰り返さない。

- [形状の調整](fit.py)は前版の姿勢をもとに骨表面と皮下の内面を使って移動量を求めた後、上腕の付け根を補正。最初の適合では三角筋の端の自己交差が残り、端の16点に同じ変位を与えて修正。ガイドは[男性](guide/M.npz)・[女性](guide/F.npz)に保存。P2.25の原本から作り直す時だけ `blender --factory-startup -b -Y 前版/Adults.blend --python-exit-code 1 --python game/p2/src/shoulder_master.py -- game/p2/shoulder/guide 新規/Adults.blend` を実行。現行原本はそのまま編集・変換できる。
- [皮膚の変換](../src/shoulder.py)は[基準姿勢の行列](../src/shoulder.json)から肩周辺の骨変形を計算し、過度に伸縮した辺のずれを隣の頂点へ分配して骨変形前の座標へ戻す。[補正前後の辺長比](strain.csv)はP2.25とP2.26の実行用モデル。歩行時の前振り・後振りは専用の補正を追加。標準とX、近遠で各メッシュ上の変形量を別々に計算した。成長比較モデルには適用しない。
- [皮膚だけを調整した段階](skin-only.csv)で男性挙上時の筋と支持の交差が392対から424対に増えた。[筋の補正後](motion.csv)は72条件で検査対象の交差0。[静止208件](report.csv)も交差0。[体節と接地・把持の588姿勢](travel.csv)では外皮同士、小物内部の交差0。前版の[肘486件](../joint/after.csv)は表のハッシュが一致。
- [中間姿勢の初回検査](sweep-before.csv)で未使用の複合値を加えると、男性の上腕三頭筋と支持層に4件の交差が見つかった。該当する角度の変位を1 mm未満調整し、[再測定](sweep26.csv)で432条件の交差0。歩行と挙上は各11段階、接近21段階、運搬11段階。男女、近遠、基準と複合の8組。再調整後の複合値は独立した未見評価には使わない。5パーセンタイルの最小0.783、95パーセンタイルの最大1.471。一部の辺はこの範囲外。
- 動作での三角形検査は[腕の判定範囲](../arm/README.md)と同じ。上腕と前腕の新しい内部層が対象。体幹側の古い筋、組織の間に空いた隙間、腕と胴の接触圧、関節面の滑りは未判定。表示用の補正を生体の実測とは扱わない。

## P2.27　手を離した時の補正

[P2.26での失敗](trial26/README.md)。試験の間隔が粗く、接近時の肘がほぼ伸びたままの姿勢と、持ち上げた位置からの解放を拾えていなかった。入力と同じ刻みの[300フレームの比較](transition.csv)で同じ超過を再現。P2.27は[その版の成人原本](https://github.com/mereep11001zzz-sketch/livs/blob/1b8cf650d5907212d72f89ead44fe0b706b72822/game/p2/master/Adults.blend) とXの外皮に対し、変換時に Advance を生成。男性では腕の向きと肘の深い屈曲を、女性では上腕が回転しても肘はほぼ伸びている区間を使う。左右同時の挙上からは切り離す。最初に試した男性の作動範囲では解放中の95パーセンタイルが最大1.523倍。角度を調整し、男性・女性の4系列で最大1.451倍となった。

[姿勢抽出](transition.py)に使用した[行列](../src/transition.json)はP2.26の解放11番目と接近8番目から取得した。入力は `trace.gd`、書き出し後の再検査は[新旧比較処理](pair_trace.py)を使用。各姿勢に対する補正はBlenderで実行用モデルに含め、ゲーム中に各辺を反復計算して体表を作り直す処理はない。Sで表示した時だけ計測とグラフを更新する。

## P2.28　筋束の起始側と解放

[解放を追加した初回の測定](return-before.csv)。P2.27は書き出しとヘッドレス試験まで。先に検査した432条件に、固定小物へ手を伸ばす25段階と運んだ位置から手を離して戻す25段階を、男女・近遠・基準と複合で追加。832条件で骨と筋が重なったのは52件、支持層と筋は30件。主な対象はMの二頭筋とFの三頭筋。脇の伸縮だけを判定すると見落とす。

[補正コード](../src/retract.py)で左肩側の二頭筋長頭・短頭と三頭筋長頭を調整した。上腕骨側は筋の起始部をまとめて動かし、支持層側は外周だけ段階的に変える。変えるのは [Adults.blend](../master/Adults.blend) の SlideReach と SlideCarry。肘と手の付着点、安静時の外皮、体型入力は維持。ガイドからの作り直し時に限り、前項のP2.26の原本に `blender --factory-startup -b -Y 旧版/Adults.blend --python-exit-code 1 --python game/p2/src/retract.py -- 新規/Adults.blend` を1度適用。現行の原本には追加しない。

[P2.28の再検査](retract.csv)で832条件の対象交差は0。5パーセンタイルの最小0.783、95パーセンタイルの最大1.451。P2.28までの試作のうちWindows起動試験はP2.26で実施し、P2.27、P2.28はWin64書き出しとヘッドレス検査に留めた。

## P2.29　上腕の挙上角度

[挙上時の支点](elevation-before.csv)を確認すると、同じ鎖骨・上腕の回転量を設定してもMでは89.179度、Fでは87.432度に留まった。鎖骨を動かした時点の座標系に鉛直軸を移し、上腕ベクトルの鉛直成分がゼロとなる追加回転を個体ごとに求める。[再測定](elevation.csv)で左右・近遠・両成人の上腕の終端は90.000度。角度は鉛直下向きと肩から肘へのベクトルがなす角度。手首の高さや、肩甲骨の動き全体の評価は別。Sの画面で選択した左腕について角度を確認できる。

- 変更後に挙上を含む[72姿勢](motion.csv)と[挙上の途中88条件](raised.csv)を再検査。残り744条件はP2.28の挙上量0の記録。次の手順では832件すべてを一括で測定できる。動作と連続姿勢の検査で対象となるのは両腕の該当部位。格子にない補間値や全身の筋接触は未検証。
- [体型変更と手の操作](travel.csv)を含む588件では各体節の境界で外皮の自己交差と小物内部への貫通は0件。上腕を上げたまま前腕をひねる動作を含む。前版と同じ表になった。
- P2.26からの変更と失敗例を含めて保持した。前段の記録のうち内容が一致した表は1ファイルを共用。現行の書き出し元は[固定コミット](https://github.com/mereep11001zzz-sketch/livs/tree/15f7bf01b7c7769e9674c3200074c4ac8f4fd062/game/p2)。

### Windowsでの再検査

P2.26失敗時と同じ入力順、歩行位相と小物の進行量で再実行。グラフの判定は[実測ログ](../evidence/shoulder29/audit.log)に記載。M近景327辺、M軽量327辺、F近景751辺、F軽量750辺。各246フレーム。毎フレームの[局所座標の辺の両端](../evidence/shoulder29/edges.npz)と安静時の頂点から倍率を算出し、記録値と照合した。P2.26で目安を超えた12フレームを含め、P2.29で目安の外は0。984フレームで5パーセンタイル最小0.794、95パーセンタイル最大1.451。最大の単一の辺は1.907倍。皮下の膨らみや肩の輪郭はなお調整が必要。肩の拡大では計測ラベルが顔の一部に重なる場面がある。顔の確認はF6の専用画面で行う。

- グラフはフレーム間の辺の伸縮。内部の交差表は別にGodotから取り出した形状のサンプルで、Windows全984フレームの全三角形を検査した結果ではない。
- [試験前](../evidence/shoulder29/before.png)・[試験後](../evidence/shoulder29/after.png)の矢印とI字を白黒背景で確認。試験用ショートカット、プロセス実行先、ビルドIDとEXE・PCKを照合。4プロセスで自動操作し、Escで正常終了。本人による試遊は未検証。
- [P2.29の記録](../evidence/shoulder29/shoulder-run.jsonl)の角度は左の肩・肘のワールド座標から再計算した。左右については別に[最終骨行列](elevation.csv)で確認した。腕以外の姿勢、頭髪、専用体型の判定をこの試験で代替しない。

## 再現

[腕のREADME](../arm/README.md)の「同条件での再試験」で現行の原本から新規の `$stage` と `$root` を作る。新規の検査は次を追加する。前版の行列と辺長比を取り直す場合は、`$previousStage` にP2.25の固定ソースと変換データを用意。P2.26のビルドに旧版を要求する処理はない。

```powershell
$env:LIVS_ARM = (New-Item -ItemType Directory "$root/control").FullName
& $godot --headless --path $previousStage -s (Resolve-Path "$g/shoulder/frames.gd") --quit-after 50
python "$g/shoulder/extract.py" $previousStage "$root/control/transforms.jsonl" "$root/shoulder.json"
$env:LIVS_ARM = (New-Item -ItemType Directory "$root/sweep").FullName
foreach ($n in 'frames','sweep') {
    & $godot --headless --path $stage -s (Resolve-Path "$g/shoulder/$n.gd") --quit-after 60
}
python "$g/shoulder/compare.py" "$root/control/transforms.jsonl" "$root/sweep/transforms.jsonl" "$root/strain.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/shoulder/sweep.py" -- $stage "$root/sweep"
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/shoulder/hits.py" -- $stage "$root/samples" "$root/hits.csv"
```

`hits.py` は 9姿勢のファイルに使う。最初に `arm/motion.gd` で得た前版の座標に実行し、[before.csv](before.csv)に保存した。`fit.py` は筋を補正する前の試作データでガイドを決める際に使用した。既に補正した原本への二重適用は避け、再取り込みは保存した原本を使用する。

### 操作

Sで選択した成人の左肩に寄る。Mで左脇の辺を重ねる。青は安静時の長さの0.85倍未満、橙は1.15倍超、それ以外は緑。奥側の辺も含めた投影。グラフは直近144描画の5・95パーセンタイルを描き、0.5未満と1.65超をグラフの範囲外として端に表示する。表示の色分けと検査の目安は別。安静時に近い1.00倍を基準とし、辺はモデルの局所空間で測る。画面に出る対象は現在選択中の個体。Tabで交代し、Nで近遠、Rで腕上げ、Wで歩行、Lで層を替える。Gで手を伸ばした後にもSで肩を見られる。Hold後にKで運び、Gで手を離す。もう一度Sで解放時の肩を見られる。

[試験の安全手順](../REPRODUCE.md)と同様にDの試験専用フォルダーだけで実行。矢印とI字の実描画が不明または異常なら画面操作に進まない。補助ポインターを維持し、終了後も確認。P2.26のショートカットと旧版全5ファイルを照合し、P2.29のZIPを別の場所に展開して全ファイルを確認後に入れ替えた。常設版、常設リンク、本人のセーブは変更していない。専用リンク・専用EXE・未使用の保存先を `$link`、`$exe`、`$runs` とする。

```powershell
foreach ($s in 'bench','shoulder') {
    python "$g/play_win.py" $link $exe P2.29 "$runs/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
    python "$g/play_win.py" $link $exe P2.29 "$runs/$s" --suite $s
}
```

[集計処理](collect.py)は、新規の作業コピーで、証拠用の空フォルダーに開始・終了時のカーソル画像を置き、`python game/p2/shoulder/collect.py $runs ffmpeg $stage` で実行。公開用の別経路は使用していない。[検算処理](audit.py)は `python game/p2/shoulder/audit.py ffmpeg` で保存済みの資料を読み、実機を起動せずに確認できる。
