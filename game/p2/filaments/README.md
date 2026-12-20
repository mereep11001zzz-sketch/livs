# P2.43 毛流れと透過の検証

起点はレビュー枝の `9400f96976425509c07c47d796f7eceaed6e0129`。P2.42 の成人頭部、表情、身体、照明を維持。短髪・長髪・カールの成人男女別ガイドを Blender 4.4.0 で作り直し、ゲーム用には各17点と遠景用の根を出力する。顔・頭頂の二人表示では長髪が隣の輪郭と混ざるため、方位ごとの余白を増やした。髪型、性別、LOD では画角を変えない。

## 先に固定する検査

- FL-1。顔 F6 または頭頂 O で 8 を押すと、鏡面反射だけを切替。設定保存からは除外。通常・軽量の各髪型で同じカメラ、光、形状を照合し、両頭の暖色域で明度変化を見る。つやの自然さは画像で別判定。
- FL-2。通常720本、軽量416本。短・長・巻の順に通常16・24・36区間、軽量12・16・28区間。軽量化で各髪型の帯の三角形を半分以下にし、正面と毛先を比較する。背景・肌を除く暖色マスクの一致度は輪郭差の手掛かり。眉や影を含むので生え際の合格には使わない。
- FL-3。P2.31 と同じ4方式、各16フレーム、描画順反転も比較。6条件平均で Fringe の逆順明度差12超が2%以下、欠落5%以下、明度二階差が Cutout 未満を候補条件とする。動作の72フレームは最終頭部姿勢を記録し、同一入力の再構成で根の距離1 mm以下、固定区間以外の交差と裏地の交差0を確認する。固定区間の交差数は別記。
- FL-4。従来の1152×648、18条件、各140標本。中央値16.67 ms、p95 25 ms、最大50 ms、RAM 1536 MiB、GPU 1024 MiBを上限とし、変更フレームも別記する。

## 失敗と変更

長髪の胸前で小頭条件の試作 c は4例、カールの耳まわりで試作 d は基本・胸変更各24例に交差。頭皮から耳の外へ抜ける曲線と、胸前・首の後ろへ降りる軌跡を修正した。光沢方向の試作では縦に垂らした束の縦成分が画面でほぼ消えたため、帯の前後点差から得た方向を RGB float の CUSTOM0 に格納しビュー空間へ変換。頭部回転には追従するが、垂れた先の揺れによる接線の変形までは再計算していない。暖色の強い光沢を抑え、束の外周・根の暗さと細線を角度や画面微分で調整した。方向は編集原本から作ったガイドによる近似。

## 参照台帳

|試験|出典と箇所|判断と利用区分|
|---|---|---|
|FL-1|Godot 4.5 [Mesh・ARRAY_CUSTOM_RGB_FLOAT](https://docs.godotengine.org/en/4.5/classes/class_mesh.html), [ArrayMesh・add_surface_from_arrays](https://docs.godotengine.org/en/4.5/classes/class_arraymesh.html), [空間シェーダー・Vertex built-ins](https://docs.godotengine.org/en/4.5/tutorials/shaders/shader_reference/spatial_shader.html)|自作ガイド方向を CUSTOM0.xyz で読む。公式文書 CC BY 3.0、参照のみ。|
|FL-1〜3|Epic [Photorealistic Character 4.27](https://dev.epicgames.com/documentation/en-us/unreal-engine/photorealistic-character?application_version=4.27) の Hair Shader、Edge Masking、Root / Depth / ID|視線に対する帯の向き、根・深さ・束別の変化を独自計算。Epic 著作物、閲覧参照のみ。サンプル・画像・コードの同梱なし。|
|FL-2〜4|[既存の髪の台帳](../locks/README.md) と [透過の比較](../locks/coverage.md)|頭皮固定、原本分離、比較条件を継承。ガイドとテクスチャは本プロジェクト内で生成。|

## Windows での結果

実行版は Godot 4.5.1、Compatibility、RTX 2070 SUPER、ドライバー621.47。P2.42から試験用の一式を入れ替え、同じショートカットから4回起動。パス、プロセスID、EXE、PCK、終了を [ログ](../evidence/fibers43/audit.log) と各 result.json で照合した。常設先・本人のセーブは使用していない。本人の操作感は未検証。

|項目|短髪|長髪|カール|
|---|---:|---:|---:|
|通常の帯の三角形|23,040|34,560|51,840|
|軽量の帯の三角形|9,984|13,312|23,296|
|通常の折れ角 p95（度、42 → 43）|19.52 → 15.89|25.40 → 15.64|46.31 → 25.96|
|軽量の折れ角 p95（度、42 → 43）|31.90 → 21.02|42.41 → 21.96|67.38 → 32.91|
|軽量の最大折れ角（度、42 → 43）|50.18 → 36.81|53.49 → 56.43|113.84 → 61.10|
|艶を入れたときの平均明度増、男女と近遠の範囲|14.57〜15.19|11.35〜13.47|8.72〜9.89|

[折れ角](angles.csv) は静止状態の帯の左右の中点を結んだ線の隣接区間の方向差。両版にある外側の束番号だけを集計した。男女計で通常1,072本、軽量356本。分割数と形状を両方変えた比較で、曲率の実測ではない。長髪の最大角は通常も36.43°から51.52°に悪化した。[最大角の位置](locate.csv)は通常がFのガイド448の第15点（前後0.558、0.385 mm）、軽量がMの326の第10点（45.54、93.61 mm）。点とガイドの番号は0始まり。軽量の長い区間を優先して見直す。[明度と近遠の比較](../evidence/fibers43/paired.csv) の明度は8ビットの重み付きRGB。暖色マスクは旧検査と同じ。毛先を含む構図で近遠のマスクの共通部分を和集合で割った値は92.22〜93.47%。外形の近さに加え、生え際の角や毛先の隙間を画像で確認する。

|長髪の方向診断・通常の接線入力|同じメッシュ・ガイド方向の独自属性|
|---|---|
|![接線](../evidence/fibers43/diagnostic/basis-2.png)|![ガイド](../evidence/fibers43/diagnostic/strand-2.png)|

診断画像はエクスポートしたゲームと別に、同じデータを使ったGodotの検査用描画。青は画面の縦方向の成分の絶対値、緑は束の層。赤10未満かつ緑240超で青の中央値は短髪0→138、長髪4→231、カール1→206。出力RGBの値で、角度ではない。この環境と形状での挙動のみ。原因をエンジン全体に一般化しない。

|[透過試験](../evidence/fibers43/optics.csv)の平均|明度二階差|欠落率|逆順で差12超|
|---|---:|---:|---:|
|Cutout|8.567|2.035%|0.863%|
|Dither|8.399|4.290%|0.781%|
|Blend|3.447|3.251%|39.609%|
|Fringe|5.789|0.601%|0.802%|

Fringeを候補として継続。逆順は三角形の順番を反転。各16フレームのうち中心画像と逆順の最終画像を無損失で保存し、全時間列は動画と原画像のハッシュ、集計結果を残した。二階差を全数再計算する場合は再実行が必要。カメラの微動に対する指標であり、別の照明や距離でのちらつきは未検証。

[通常](base.csv)・[胸変更](chest.csv) 各432件と [実機ログの姿勢を再現した2,592件](../evidence/fibers43/replay.csv)で、根元中心の最大離隔は0.00014 mm。第一帯の固定区間では1件あたり581〜1,184組の三角形が皮膚に交差。以降の毛幹と裏地では0組。CPU上の変形後の三角形を検査し、同じ首振り・表情・遅れをログと照合した。全体型での衝突保証やGPUからの直接読み出しではない。

## 再現

PowerShellで game/p2 から。Blender 4.4.0、Godot 4.5.1 stableと同版のWindowsテンプレート、Python、NumPy、Pillow、FFmpeg を使用。出力先は毎回空き名を指定。原本の再作成は別ファイル。配布時は保存済み原本を使う。

```powershell
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python src/groom.py -- "$scratch/Hair.blend"
python build.py --godot $godot --out "$scratch/export"
python -B locks/audit.py $ff --fibers
```

ゲーム用の12ファイルを手元に残す場合は次の手順。照合用の旧版はP2.42の固定点を別の場所に取得し、同じ手順で用意する。

```powershell
$bake = "$scratch/baked"
Copy-Item app $bake -Recurse
foreach ($s in 'Adults','Forearm','Growth') {
    blender --factory-startup -b -Y "master/$s.blend" --python-exit-code 1 --python src/bake.py -- $bake
}
blender --factory-startup -b -Y --python-exit-code 1 --python src/correct.py -- $bake
foreach ($s in 'Hair','Oral') {
    $script = $s.ToLowerInvariant() + '_bake.py'
    blender --factory-startup -b -Y "master/$s.blend" --python-exit-code 1 --python "src/$script" -- $bake
}
python -B locks/replay.py $godot $bake "$scratch/check" --fibers
python filaments/bend.py "$oldCheck/base" "$scratch/check/base" --locate
python filaments/probe.py $bake "$scratch/probe"
```

画面操作は専用試験先のみ。前後に [標準カーソル確認](../../p0/tests/cursors.py) を作業用の別フォルダーで実行し、矢印とI字を目視。開始時に未確認・異常なら画面操作を行わない。補助ポインターは維持。下記の link と exe は同一の使い捨て試験先を指し、実行一式のハッシュ照合を済ませてから使う。診断プロジェクトの環境変数は別シェルで設定する。

```powershell
foreach ($case in 'body/bench','body/groom','full','restore') {
    python play_win.py $link $exe P2.43 "$runs/$case" --suite ($case.Split('/')[-1])
}
New-Item -ItemType Directory "$scratch/optical"
python groom/optics.py "$runs/body/groom" "$scratch/optical"
python filaments/compare.py "$scratch/optical" --collect "$runs/body/groom"
python -B locks/replay.py $godot $bake "$scratch/live" --record "$runs/body/groom/run.jsonl" --fibers

foreach ($v in 'basis','strand') {
    $env:LIVS_P2_CAPTURE = "$scratch/probe/$v-frames"
    & $godot --path "$scratch/probe/$v" --fixed-fps 30 --quit-after 100 -s (Resolve-Path filaments/flow.gd)
}
```

初回保存には空の証拠フォルダーで `python -B locks/collect.py $runs $ff --fibers` を使用。取得済み動画を上書きしない。照合には [静止画番号](../evidence/fibers43/groom-stills.json) と [再取得ログ](../evidence/fibers43/retrieval.log) を使う。
