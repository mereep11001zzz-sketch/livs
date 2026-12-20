# P2.53h　左上腕筋の肘側

開始は `33aca22f19bf86c92f662b09165cb817a98cd2a2`。BF5の対照はP2.53d。左上腕筋の末尾2列を尺骨側に沿わせた。変更前の原本に [insertion.py](../src/insertion.py) を1回適用する。[図と権利の台帳](#資料台帳)と末尾のLeonelloほかの報告を参照。尺骨の表面から1 mm未満に保つことと、上腕骨・尺骨・橈骨・隣接する二頭筋との交差0を試作目標に設定。生体の統計や2頭分の形状ではない。

- 原本は左上腕筋の最終2列を全キーごとに移動。骨の支点や重みは維持。最初は移動した筋端が皮膚への補間の分母にも影響し、[古いプレビューとの差](trials/e.log)を検出。Skin、Supportを再計算した。
- 尺骨に近づけるだけの[f](trials/arm-f.csv)は橈骨にM 1,362件、F 304件の交差。[g](trials/arm-g.csv)は骨の交差を解消するが[100姿勢の10件](trials/g-control.csv)で短頭と交差。最終の[h](trials/arm-h.csv)は男女別に手前の経路も修正した。[前版](trials/arm-d.csv)と同じ2,948姿勢で、上腕筋と3骨・二頭筋、上腕筋の自己交差は0。11条件で接近41、運搬16、解放51、30 fps相当の解放26標本ずつ。安静時を含み、重複する姿勢がある。最終列の16点から尺骨への最短距離はM 0.239〜0.538 mm、F 0.306〜0.452 mm。面間の最短距離や生理的接触とは区別する。
- 上腕筋の二頭の分離、尺骨への連続した付着面、肘側の伸びは未達。標準と軽量で内部メッシュを共有する。[Win64の736件](../evidence/insertion53/geometry.csv)も同じ3骨との交差0。

## P2.53hの再現

[ビルド入力](https://github.com/mereep11001zzz-sketch/livs/tree/95d65baaae5ad2b2068ff41055422fb88575e92b/game/p2)と同一の骨・皮膚を使用する。前回の原本は [P2.53d](https://github.com/mereep11001zzz-sketch/livs/tree/9d249d70602d31416743160e0f713ab705d87d26/game/p2/master)。再生成は前回の原本から一度だけ行う。通常のビルドでは更新後の編集原本を直接ベイクする。旧版の試験先から新しい5ファイルに交換した。Dの専用ショートカット、既存の常設版、本人のセーブは維持。旧版のファイルとリンク、新ZIPの全ファイルとハッシュを確認して退避と差し替えを実施した。Windowsの開始・終了時に標準矢印とI字を読み取り専用で検査。手動試遊は未検証。

```powershell
blender --factory-startup -b -Y previous/Adults.blend --python-exit-code 1 --python "$p/src/insertion.py" -- out/Adults.blend
python "$p/build.py" --godot $godot --out export53h
python "$p/contraction/isolate_end.py" stage53dproof stage53hproof
$env:LIVS_ENDS=(New-Item -ItemType Directory end53hx).FullName
& $godot --headless --path stage53h -s (Resolve-Path "$p/contraction/paths.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/extended.py" -- end53hx
# 常設先と別の専用試験環境。カーソルの実描画が異常・未確認なら開始しない
foreach ($s in 'bench','full','restore','flexor') {
    $dest = if ($s -in 'full','restore') {"runs53h/$s"} else {"runs53h/body/$s"}
    python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.53h $dest --suite $s
}
$ev="$p/evidence/insertion53"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion runs53h/body/flexor "$ev/geometry.csv"
python "$p/contraction/collect.py" runs53h $ff --insertion
# 固定した版を開き直して監査する場合はこの行のみ
python -B "$p/contraction/audit.py" $ff --insertion
```

[前後比較](paired.py)では2,740フレームの入力、姿勢、設定、手首、小物位置、接触値を照合した。通常の肌と支持層の補正とは別に、上腕筋の末尾16点と尺骨の距離を[同じフレームで測定](../evidence/insertion53/audit.log)。旧版の中央と遠位の長さを測るときに三角形の列挙順が混ざっていたため、今回の検算は点番号順に復元。旧版も[再計算](../evidence/insertion53/prior-ordered.csv)した。最大差は0.00038 mm、交差組数と体積には差がない。

[断面図](../evidence/insertion53/section.png)は [section.py](section.py) で描画する。旧版と新版の669の実行時採取データは [旧](../evidence/insertion53/belly53.flex) と [新](../evidence/insertion53/insertion53.flex) に保存し、三角形に対応するバッファのハッシュを照合した。骨のうち旧試験で採取していない前腕2骨は、同じ姿勢の新版を両側に使用。旧版の数値と手順は以下に保存する。

# P2.53d　左上腕の筋腹と外皮

開始時の codex/hl-00-review は GitHub と手元とも `f89f1a64db67dce0c23f90c525ffb5f2d32cc977`。作業前の差分なし。P2-01、02、03、04、06 のうち成人 M/F の左腕を対象とする。P2.52d の把持経路と同じ寸法・位置の小物を使う。専用前腕と成長モデルには適用しない。

## 資料台帳

| 出典・版と箇所 | 今回の実装と試験 | 利用条件 |
|---|---|---|
| [Pappasほか、J Appl Physiol 92 (2002), 2381–2389](https://nmbl.stanford.edu/publications/pdf/Pappas2002.pdf)、図1、4、5B、6およびpp.2385–2386の結果、doi 10.1152/japplphysiol.00843.2001 | BF1。上腕二頭筋の中央と遠位で短縮を分ける。長頭・短頭それぞれで断面中心4〜8と9〜11の距離を比較。MRIの領域とゲーム用の断面番号は同一でない | 原著の公開PDFを参照。図・画像・数値列やソフトは同梱しない。男性10名・女性2名の測定を男女別の標準寸法には使わない |
| [上腕の原本資料と付着の台帳](../arm/README.md)、BCcampus Unit 15 図14〜15と表5〜6、[肘の原本資料](../joint/README.md) | BF2・3。個別に作成済みの筋と付着を維持。骨、隣り合う筋、支持層、外皮の交差を分けて観測 | 既存のLIVS原本を編集。外部資料は参照のみ |
| P2.52d の Adults.blend、SHA-256 B13B3BBEA5CE2B3A73043688F8F788CCC49AB02AF1CBE21FAC351748725280BA | BF4。把持、運搬、解放を再生し、同一姿勢で補正のみを無効化して比較。既存の寸法入力、接地、反対側、他個体、セーブを独立に確認 | 編集データはBlenderで保持。ゲームにはベイクした形状差分を同梱。外皮の由来は[既存台帳](../PROTOCOL.md) |

## 原本と試験

- BF1　[contraction.py](../src/contraction.py) は長頭・短頭・上腕筋の閉じた15断面に中央で強い短縮を与え、前方への厚みと左右の分離を調整する。体積は基準形状の編集時に限り二分法で維持。動作時の体積は別に検査する。角度や利得は試作値。筋力・力学シミュレーションの値ではない。
- BF2　編集は [Adults.blend](../master/Adults.blend) の MuscleM と MuscleF の BellyGrip。先頭2列、末尾3列、他の組織の基準位置を固定。Skin と Support の同名キーはプレビュー用。ベイク時に筋側の差分から皮膚と支持への移動を再計算し、皮膚は各解像度で骨の重みを参照する。[検算](verify.py)はドライバーをメモリ上だけで基準に戻し、外皮と支持の差分消失を確認する。[原本結果](verify.log)では二頭筋中央は初期長の約92%。遠位は100〜101%。上腕筋の9〜11は119%近くなり要修正。強い収縮を与えた見た目と付着の自然さは未達。
- BF3　[計測](measure.py) は変形後のワールド座標で検査。参照形状は同じ姿勢から当該補正の寄与だけを戻す。交差数は三角形の組数。肩・前腕を含む全筋と全骨の網羅検査にはならない。
- BF4　把持時に **4** で上腕を表示、**L** で層、**M** で補正の有無、**N** で標準・軽量、**K** で運搬、**G** で解放。上腕の肩から53%の面で皮膚、筋、支持、骨を切断して表示。通常画面の4は既存の機能。補正は測定画面を閉じても通常の把持で働く。比較切り替えは保存しない。

## 経過

最初の試作は胸郭に主な重みがある頂点までM 19点・F 2点動いた。専用前腕を欠いた[部分ベイクの失敗](trials/partial-bake.log)もあり、後続は全原本で作り直した。[b](trials/b.csv) は上腕の重みで外皮を限定したが、100件中60件で筋の交差、24件で支持層との交差。[c](trials/c.csv) は断面の拡大方向を前方へ限定したが肘側に交差が残った。[d](trials/d.csv) は遠位を早めに固定し支持層へ伝える量を変更。c・d は幾何の30件ずつの予備計測。[全原本ベイク後の100件](trials/final.csv)で同じ条件を再検査し、検査領域内で交差0件。旧CSVの体積は面の向きによる負の符号付き。最終版は絶対値で表示。

Win64の試験先で入力と保存、交差と性能を検査。予算は[前回](../PROTOCOL.md)と同じ中央値16.67 ms、p95 25 ms、最大50 ms、RAM 1536 MiB・GPU 1024 MiB。

## Win64と実行手順

- 編集入力は `634772b6ac89dde6a6bd6b617b6b675b8541962f`。P2.52dの試験先を同一リンクで更新。前後で標準矢印とI字の実描画を検査し、専用D試験先の旧5ファイルを照合、空のNext53に新版を展開して全件を検査。PriorTo53に旧版を退避し、試験先だけを交換。本人のセーブは使用しない。F12とEscは対象プロセスへの操作、その他はゲーム内の入力経路による自動試験。
- [28系列、2,740フレーム](../evidence/belly53/flexor-run.jsonl)は成人2人、近遠、基準・二頭筋−1・+0.5・+1・脂肪配分・複合・体節長を含む別の組合せ。移動と支持組織は実行フレームに対して計算。736件は基準の動作途中全フレーム、組合せの途中の抜き取り、各表示の最終フレーム。デバッグ用の断面は上腕だけを描き、筋や骨を省略した画面から接触を推定しない。
- [計測表](../evidence/belly53/geometry.csv)は列の順にフレーム、場面、採取バッファのSHA-256、駆動率、肘角度rad、各層の最大変位と前側変化mm、同姿勢から補正を引いた参照と実行結果。交差列は順に筋対全皮膚、筋対上腕骨、筋対支持、筋対残りの上腕筋群、皮膚対上腕支持、3筋の相互と自己、補正がかかった皮膚の自己交差。体積はmL、中部と遠位の断面中心間はmm。標準と軽量で同じ内部を使い、外皮の低解像度転写は別に評価。巨大な頂点列は再実行で生成し、履歴にはフレームハッシュと測定表を保存した。
- [入力と運搬](../evidence/belly53/audit.log)の同じ位置の比較では手首と小物、両面の隙間、骨支点は不変。他個体の安静形状のハッシュを各LODで維持。補正の有無で筋端の衝突数は変わらないが、Mの体節長を含む組合せの解放中、669と1354フレームで6組ずつ交差。上腕骨と上腕筋の13〜14列で補正値は0。これを解消する必要がある。初回の短い動画は579枚しかなかったので、選択した元画像を順に供給して再出力。580枚のデコードと静止画44枚の照合を確認。
- 上腕筋の付着を追加検査した。[Leonelloほか、2007年、抄録Results](https://pubmed.ncbi.nlm.nih.gov/17545433/)は尺骨の粗面と鉤状突起への異なる付着を報告。BF5では上腕骨、尺骨、橈骨を別々に調べる。参照のみ、文章・標本・画像の同梱なし。LIVS側は上腕筋をまだ1束で表す。11条件×2人×134標本の[再構成](path-before.csv)はMの3条件で上腕骨との交差が69件。[尺骨から浮く端](endpoints.log)も未達。
- [原本と動作を含む再取得](../evidence/belly53/retrieval.log)。検算で未達を検出している。本人の試遊なし。

```powershell
# 原本の再作成は P2.52d の Adults.blend に1回。現行原本は作成済み
blender --factory-startup -b -Y prior/Adults.blend --python-exit-code 1 --python "$p/src/contraction.py" -- out/Adults.blend
blender --factory-startup -b -Y "$p/master/Adults.blend" --python-exit-code 1 --python "$p/contraction/verify.py"
python "$p/build.py" --godot $godot --out export53d
python "$p/contraction/isolate.py" stage52dproof stage53dproof
# 専用の検証先と空の試験セーブ。標準カーソルを確認できない場合は画面操作しない
foreach ($s in 'bench','full','restore','flexor') {
    $dest = if ($s -in 'full','restore') {"runs53/$s"} else {"runs53/body/$s"}
    python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.53d $dest --suite $s
}
# stage は build.py と同じ順でベイクしたファイルを置いた app のコピー。成果の再作成は空の出力先で行う
$env:LIVS_ENDS=(New-Item -ItemType Directory end53d).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/path.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/path.py" -- end53d
$ev="$p/evidence/belly53"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- runs53/body/flexor "$ev/geometry.csv"
python "$p/contraction/collect.py" runs53 $ff
# 固定版を再検算する場合はこの行のみ
python -B "$p/contraction/audit.py" $ff
```
