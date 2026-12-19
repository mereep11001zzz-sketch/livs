# P2-05・06　頭髪の毛流れと反射

開始時はレビュー枝と作業ツリーが [4168e24](https://github.com/mereep11001zzz-sketch/livs/tree/4168e24c96fc1afe3e84ff3bd3d374a31720fb54/game/p2) で一致し作業差分なし。前版の[短髪](../evidence/shoulder29/hair-1.jpg)・[長髪](../evidence/shoulder29/hair-2.jpg)・[カール](../evidence/shoulder29/hair-3.jpg)には、額に並ぶ硬い先端、頭頂の放射状の交差、カールの先が孤立する問題が残る。肩の拡大では上腕の角度が顔と重なった。

## 先に決めた比較

- 編集用の曲線とゲーム用の帯を分け、成人の外皮や骨・顔は変えず、3髪型を同じ頭部に着脱する。正面・斜め・横・後ろ・頭頂と首振り。毛流れを変える前後で構図と光を合わせる。頭頂の分け方と毛先の輪郭、反射の位置、耳の周りを観察。頭部を覆う下地と毛の帯を別々に測る。
- [従来の検査条件](../groom/README.md)を継続。近遠と3透過方式の比較では被覆の欠け、近接角度の連続3枚の輝度の二階差分、描画順の反転前後の差を比較。毛根中心と皮膚の距離1 mm以内を目標にし、根元の固定区間と毛幹の交差を別記。頭蓋・耳・胸郭の変更、瞬きと顎の運動、停止後の揺れも確認。視覚上の自然さ、測定値、実機予算を別々に扱う。
- Sの角度表示を右の操作欄に移し、顔領域に表示されないことを実画面で確認。

## 追加資料

2026-12-20 JST、real-time hair rendering shifted highlights、clump curl guide curves で検索。[Scheuermann、SIGGRAPH 2004、Practical Real-Time Hair Rendering and Shading](https://history.siggraph.org/wp-content/uploads/2022/12/2004-Talks-Scheuermann_Practical-Real-Time-Hair-Rendering-and-Shading.pdf) 1ページの Specular lighting 節で、毛の接線と光源から位置と色の異なる二つの反射を考える方法を確認。[Godot 4.5 spatial shader](https://docs.godotengine.org/en/4.5/tutorials/shaders/shader_reference/spatial_shader.html) の light と接線・法線の仕様を参照。旧版の[原著と権利の記録](../groom/README.md)を併用。記述の参照のみ。図・動画・論文の実装を同梱しない。Blender 4.5のClumpとCurlのノード文書は今回の直接取得では開けず、確認済みに含めない。

## 形状を先に検査

- 1髪型につき112本の下地用ガイド、72本の生え際、67束×8本の毛流れ。短髪は横へ、長髪とカールは左右へ流す。近景720本、軽量314本。肩へ垂れる区間を含むカールには曲線の中間点を追加し、帯の区間数は近24、遠12。他は近16、遠8。色・長さ・反射位置の揺らぎを別々に与える。分け目はガイドの生え始めの位置で調整する。
- 案Aの[後ろ姿](split.jpg)では中央が割れた。根元を分散し、後頭部の中央にも毛が下りるようにした案Bは[基準](b-0.csv)と[胸郭拡大](b-1.csv)で男性の背とカールが交差。背側の余裕を増やした後、前の束を体に近づけた案Dでは[基準](d-0.csv)と[胸郭拡大](d-1.csv)で長髪が交差。最終候補Eは鎖骨から下の位置を髪型別に決め、体型による前方移動の始点を上げた。[基準](e-0.csv)・[胸郭拡大](e-1.csv)で各432条件、毛幹と下地の対外皮交差0。根元中心から皮膚まで最大0.00014 mm。直接結ぶ最初の区間は接触を含み別集計。毛同士の交差はこの試験の対象外。次は実行形式の動画とその動作を使った再計算。
- 成人原本を読み、空き作業先で `blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python src/groom.py -- OUT/Hair.blend`。編集用曲線を変更したら、改めて `python build.py --godot GODOT_CONSOLE --out EXPORT` で5原本から変換する。P2.29の成人・前腕・成長・口腔はそのまま。検査時は[計測コード](../groom/instrument.py)を作業用複製だけに適用し、[採取](../groom/capture.gd)と[三角面の交差判定](../groom/intersect.py)を使う。


## 実行ビルドの結果

Windowsの自動操作で、Dドライブの専用ショートカットを維持してP2.29から5ファイルを置き換えた。実行先は `D:\LIVS-P2-bb2e74f\trial\Playtest\LIVS.exe`。[旧版](../evidence/shoulder29/shoulder-result.json)と[新版](../evidence/locks30/groom-result.json)でリンクとEXEは同一、PCKと画面のIDが変わる。試験中は専用プロファイルを使い、[カーソルの事前描画](../evidence/locks30/before.png)と[事後描画](../evidence/locks30/after.png)を照合。本人の試遊は未検証。

[実機動画のログ](../evidence/locks30/groom-run.jsonl)のうち、首振り・瞬き・開閉口は3髪型×近遠×頭部3条件で各72フレーム。撮影中の角度、表情量、毛先の遅れの一致を調べ、各フレームで男女の最終姿勢に外皮・毛束・下地を再構成した。[再計算2,592件](../evidence/locks30/replay.csv)でも毛根中心の距離は最大0.00014 mm、固定区間を除く毛幹と下地の対外皮交差は0。最初の区間は三角面の接触・交差が456〜1,080組。根元の端や見た目の浮きは別途確認が必要。表の frame は各 swing-髪型-LOD-頭部値 の先頭を0とした番号。頭部の幅と前後径、耳は同時に変える。胸部拡大の検査は別の12時点で、動画の全時点を検証していない。

### 透過と負荷

| 方式 | 輝度の二階差分 | 毛色領域の和集合に対する不足率 | 三角面の逆順で輝度差12超 | 長髪1人 p95 |
|---|---:|---:|---:|---:|
| Cutout | 6.434 | 3.924% | 1.012% | 2.28 ms |
| Dither | 5.798 | 4.673% | 0.777% | 2.37 ms |
| Blend | 1.913 | 3.610% | 30.639% | 2.54 ms |

[3髪型×近遠×3方式](../evidence/locks30/optics.csv)の各16枚、0.003 rad刻み。各方式で6条件の単純平均。色で抽出した領域には肌や眉も入り、移動による変化も含む。逆順との比較は正面の同じ角度で行った。[中央と逆順のPNG](../evidence/locks30/frames)と[抽出に使った画像のハッシュ](../evidence/locks30/png.sha256)を保存。初期値のBlendは毛先の段差を弱める一方、描画順で色が変わる。UでDitherやCutoutを比較できる。現状はつむじ、こめかみの生え際、首と長髪の間隔、カールの先端が硬い。遠景では特にカールの角と隙間が目立つ。写実感の判定と軽量版の見た目は未達。

[実測値](../evidence/locks30/audit.log)は従来と同じ機材・予算。各140区間、画像保存を止めて計測。複数体は長髪のCutout。最大値は一人の体節再設定で33.59 ms。RAMと専用GPUメモリは条件ごとの標本で、瞬間ピークを保証しない。カールの専用負荷やBlendの多人数は未測定。

## 再検査の手順

以下のコマンドは game/p2 から。GODOT は Godot 4.5.1 stable 公式コンソール版、FFMPEG は実行ファイルのパス。Blender 4.4.0 を PATH に置く。Python の検査には Pillow、光学集計には NumPy も使用。証拠は上書きせず、新規作業先を使う。

```powershell
python locks/audit.py FFMPEG
New-Item -ItemType Directory BAKE
foreach ($m in 'Adults','Forearm','Growth') {
  blender --factory-startup -b -Y "master/$m.blend" --python-exit-code 1 --python src/bake.py -- BAKE
}
blender --factory-startup -b -Y --python-exit-code 1 --python src/correct.py -- BAKE
blender --factory-startup -b -Y master/Hair.blend --python-exit-code 1 --python src/hair_bake.py -- BAKE
blender --factory-startup -b -Y master/Oral.blend --python-exit-code 1 --python src/oral_bake.py -- BAKE
python locks/replay.py GODOT BAKE CHECK
```

[再取得ログ](../evidence/locks30/retrieval.log)。audit.py は試遊版ZIP内の全5ファイル、原本、旧版との変換差分、起動ログとリンク、試験保存、接触、透過比較と動画を照合する。replay.py は12個の変換ファイルを照合して、作業コピーで基準・胸郭拡大・動画の姿勢を再計算する。

実機での再収録は専用の使い捨て配置と試験用リンクだけを使う。Windowsの画面操作前に [P0のカーソル検査](../../p0/tests/cursors.py) を空の確認先から実行し、矢印とI字の白黒背景での描画を確認。異常・未確認なら停止し、補助ポインターを維持する。P2.29の各ファイルとリンクを照合後、P2.30を別の場所に展開し全ハッシュを確認。旧フォルダーを退避して同じ試験パスへ新フォルダーを移す。画面操作後にも同じ確認を行う。下記の LINK と EXE は専用リンクとその対象の絶対パス。RUN は新しいDドライブの試験記録先。full と restore は同じ親ディレクトリで保存を共有する。

```powershell
python play_win.py LINK EXE P2.30 RUN/body/bench --suite bench
python play_win.py LINK EXE P2.30 RUN/body/groom --suite groom
python play_win.py LINK EXE P2.30 RUN/full --suite full
python play_win.py LINK EXE P2.30 RUN/restore --suite restore
python locks/replay.py GODOT BAKE CHECK2 --record RUN/body/groom/run.jsonl
```

証拠を再構成する場合は空の evidence/locks30 を持つ別作業コピーで、事前と事後の画像を before.png、after.png、CHECK2 の replay.csv を同名で配置。`python groom/optics.py RUN/body/groom evidence/locks30`、`python locks/collect.py RUN FFMPEG` の順に実行する。audit.py の旧版照合は今回の試験パスとリンクに対応する。別のリンクでの再試験では、その旧版の実行記録も別途保存する。
