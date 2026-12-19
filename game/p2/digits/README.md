# P2-01・02・03・06、H08　指の節と曲げ方

起点 [26d07ec](https://github.com/mereep11001zzz-sketch/livs/tree/26d07ecdfbf6685ce4e9bc091c39523ace9e7b39/game/p2) とリモートのレビュー枝は一致。未コミットなし。対象は編集原本 Adults と Forearm。成長比較用モデルは別。通常の手、右手のない形状に残る左手を検査する。

## 変更前の観察

[P2.34の開く](../evidence/frame34/edit-lod0-open.jpg)と[閉じる](../evidence/frame34/edit-lod0-close.jpg)、[把持](../evidence/frame34/edit-FX0-carry.jpg)。指先の屈曲が足りず、曲げても掌から離れる。男女とも手指は1本あたり2本の駆動骨。中・薬・小指の近位指節間関節（PIP）の高さが同じで、Fの小指の支点から最下端まで鉛直で約8 mmしかない。示指から小指の遠位指節間関節（DIP）がなく、親指の中手指節関節（MCP）も独立しない。

## 資料と先に決めた試験

- [Mentzelほか、2011年6月、43巻147–154、PubMed英語抄録](https://pubmed.ncbi.nlm.nih.gov/21452110/)の動きの順序と角度の結果を参照。10人のグローブ測定。PIPの後をDIPが追い、親指はMCPの後をIPが追う。曲げ終わりで指先側が先に止まること、小指と他の3指の連動を分けることを検査する。最大握り角の達成と単なる開閉を分けて報告する。数値は人体全体の規格にしない。本文と図は未取得。
- [Chooほか、2012年8月、71巻148–153](https://pubmed.ncbi.nlm.nih.gov/22936549/)と[2003年のX線による骨長比の検査](https://pubmed.ncbi.nlm.nih.gov/12563655/)はPubMedの検索用抄録の範囲。直開きは認証画面で本文未確認。皺と関節中心、骨長と指腹までの長さを混同しない。特に前者は男性のみ。比率をFに転用せず、M・F各自の外皮の断面、付け根と末端に合わせて各支点を指定する。いずれも記述の参照のみ、原文・図・外部コード・測定データの同梱なし。
- 片手当たり親指2本・他の指各3本の指節骨。手の開閉では安静→途中→閉→安静を採取し、左右の骨長、ぎこちない角度変化、他指への交差、骨の露出を検査。指先側の曲げを追加しても[H08の接触基準](../extremities/README.md)を維持する。接触時は空握りの角度を強制しない。手足の単独・複合・近遠と専用形状で指の到達、対向する両面の隙間±2 mm・各6 mm²以上、0.05 mm超の小物への侵入、運搬、解放、保存の回帰を調べる。
- [StatPearls、Hand Carpal Bones、2026年版掲載の左手前面図と解説](https://www.ncbi.nlm.nih.gov/books/NBK535382/figure/article-18977.image.f1/?report=objectonly)と[元のX線図](https://commons.wikimedia.org/wiki/File:Xray_hand_with_color.jpg)。NCBIの画像直リンクはHTMLが戻ったため、Commonsにある2013年12月10日版の画像そのものを確認。原写真 Jochen Lengerke、着色 Was a bee、Commonsでパブリックドメイン表記。StatPearlsの書籍はCC BY-NC-ND 4.0。A〜Dの近位列とE〜Hの遠位列、豆状骨の掌側への配置、母指側から小指側への並びを設計に使用。1枚から奥行きや男女の寸法を推定しない。参照のみで図・文章とも同梱なし。

## P2.35 の原本と操作

[前版の成人と専用前腕](https://github.com/mereep11001zzz-sketch/livs/tree/26d07ecdfbf6685ce4e9bc091c39523ace9e7b39/game/p2/master)から[編集処理](../src/digits.py)で [Adults.blend](../master/Adults.blend) と [Forearm.blend](../master/Forearm.blend) を更新。[手根骨8点](../src/carpus.py)と中手骨5本、指節骨14本を片手ごとに作成。手根骨は並びを検査する簡略形状で手首と一緒に動き、各骨の滑走は未実装。専用前腕には従来通り検査用の内部層がなく、残った手の駆動と外皮を更新した。

- Blenderの Drive.M / Drive.F で編集。左右は末尾L / R。親指の Digit0 → Mcp0 → Tip0 が中手骨・基節骨・末節骨。他の4指は Digit1〜4 → Tip1〜4 → Dip1〜4 が基節骨・中節骨・末節骨。Tipの名前は既存の保存・計測との互換用で、親指以外はPIPを指す。親指の水かき側の皮膚には Web 補助骨を追加し、関節を曲げる平面の変化と皮膚のねじれを分離した。左右の指先にそれぞれ別の頂点重みを保存して書き出す。
- 実行時は前腕の補助骨を含む通常54骨、専用前腕36骨。腕と手首の従来支点、安静時の成人と専用前腕の外皮の頂点・三角面を[前版と照合](compare.log)。親指と示指の接触用の初期位置は維持し、中・薬・小指の支点を合わせ直した。連動入力は手幅、掌厚、指長、指腹、親指基部。掌幅は親指のアーチにも影響する。
- [駆動](../app/actor.gd)では親指の2体節の長さとIP位置を維持し、親指基部の周りでMCPの位置を解く。手を開閉する H は約0.5秒。4 で左手の[検査表示](../app/digit_panel.gd)、ピリオドで10％進めコンマで10％戻す。骨格は通常形状で L。Tab で角度の対象を変更。N で軽量版。検査用の寄りは同じスキンの手・前腕の面だけを描画する。手の見やすさと全身での干渉を別々に検査するため。手の層切替と10％刻みの操作は一時状態。
- 角度は親に対する局所回転の大きさ。特に親指は複数軸の合成で、屈曲だけを測った文献値とは直接比較できない。示指の中間はMでMCP 23.4°、PIP 40.6°、DIP 22.8°。閉じ終わりは51.4°、65.3°、50.3°。PIPに続いてDIPが曲がり、最後にMCPが止まる。小指のDIPとPIPの比は0.57、示指は0.77。握り切った拳には達していない。小物をつまむときは示指のDIPが伸びたままで、親指MCPの合成回転がFで約100°に達する。親指の姿勢、個々の指の自然さ、関節面と腱・靭帯の追従は未達。

## 失敗例と再試験

[検査結果の推移と最初の失敗行](failures.csv)。試作bでは4設定の432件中36件で手の面が交差。c2で皮膚の曲げ幅を広げ、dで中指の付け根を調整して表面の交差は0件になったが、352件中304件で骨と外皮または骨同士が交差した。eでは親指の2体節を解いた後、皮膚が一緒にねじれて40件で面の交差が再発。fで Web を分離し、gとhで親指の曲がる方向を手幅・掌厚と進入角に合わせ、骨幹の反りを調整した。hは小さい試験では交差0でも、範囲を広げると45件の内部交差があり、組合せを増やすとFの示指の内側が潰れた。iで示指の変形域を広げて手根骨を追加。親指基部を細くすると大菱形骨と第1中手骨が当たったため、jでF側の大菱形骨を再配置した。

| Godotヘッドレス | 手足の外皮・接触を採取した延べ体数 | 外皮の交差 | 対象指骨と外皮・骨同士の交差 |
|---|---:|---:|---:|
| [成人45条件](all-samples.csv) | 3,980 | [0](all-intersections.csv) | [0 / 3,080](all-enclosure.csv) |
| [専用前腕45条件](var-samples.csv) | 3,980 | [0](var-intersections.csv) | 内部層なし |
| [修正に使った追加例](held-out.json)と中立 | 972 | [0](blind-intersections.csv) | [0 / 792](blind-enclosure.csv) |
| [ソース固定後の新しい8組](post-source.json)と中立 | 972 | [0](next-intersections.csv) | [0 / 792](next-enclosure.csv) |
| 同じ新規例の[専用前腕](nextX-samples.csv) | 972 | [0](nextX-intersections.csv) | 内部層なし |

[検算](audit.py)では単独、複合、中間、上下限を含む開閉、歩行・しゃがみの対照と、手の設定を変えた到達・保持・運搬を検査。内部層は歩行・しゃがみを除く。後半2行の設定は検証ソースのSHAと連番から決めた。既存試作で修正に使った設定と区別した。標本数は延べ数で、全て異なる人物ではない。

## Windowsの記録

[実行ログ](../evidence/digits35/digits-run.jsonl)、[画面番号](../evidence/digits35/digits-stills.json)、[関節と表面の検算](../evidence/digits35/live.csv)、[記録データ](../evidence/digits35/hands.npz)。指の動画は0始まり。0〜119は手動の刻み入力と層切替、120〜154は H、155〜260は掌の5項目を合わせた近景と軽量版、261〜346はF、347〜432はMの小物操作。433〜447は握る途中の保存とその直後、448〜488は[次のプロセス](../evidence/digits35/reload-run.jsonl)。動画は30 fps固定刻みで画像保存を有効にしたもの。性能は別プロセスで計測。

- 50％と100％では骨格・外皮の画面でカメラ、入力、最終頂点列と変換行列のハッシュが一致。実機448枚の延べ724体について、各関節の変換を再計算し、左右の手の関節間距離の誤差は最大0.00019 mm、左手の回転量の差は最大0.0685°。小物は初期位置から所定位置へ運び、解放後に底が床まで下がった。保持中の両側の絶対隙間はFで最大0.00015 mm、Mで最大0.00018 mm。
- [専用前腕](../evidence/digits35/extremities-run.jsonl)の[延べ1,283体](../evidence/digits35/surfaces.csv)でも手足の対象面で交差0。専用前腕の動画は初期設定41枚と本試験816枚、再起動後41枚。本試験の番号に41を足す。構図の検査は別の [limb.csv](../evidence/digits35/limb.csv) を使用する。集計中、同名のファイルに構図の記録を書いたため、元の試験座標から表面の表を surfaces.csv として作り直した。両表の検算と再取得を実施。
- [実機の検算](../evidence/digits35/audit.log)。骨は手根・中手・指節の形状を同一フレームの行列で変換し、手の表面との三角面交差と骨同士の非隣接面の交差を検査した。手足の外皮は[H08の対象領域](../extremities/live.py)。小物は0.05 mm内側でクリップした。交差数で完全な内包、関節の隙間、回転軸の解剖学的な妥当性、掌の圧力分布は証明できない。前腕の骨と手根の境界や筋腱の完全な検証は今後の対象。

## 再現手順

game/p2 を基準にする。Blender 4.4.0、Godot 4.5.1 stableのコンソール版と同版テンプレート、Python 3.12、NumPy、Pillow、FFmpegを使用。最初のループは旧原本から手の編集を再現する場合のみ。OUTは空の作業先、OLDはP2.34のmasterのコピー。通常のビルドは同梱の5原本を使う。

```powershell
foreach ($n in 'Adults','Forearm') {
  blender --factory-startup -b -Y "OLD/$n.blend" --python-exit-code 1 --python src/digits.py -- "OUT/$n.blend"
}
python build.py --godot $godot --out EXPORT
```

[変換手順](../locks/README.md)で現行の app を新しい STAGE にコピーし原本を変換。旧版は旧コミットの別作業先で同様に変換し BEFORE に残す。各manifestを照合する。追加例の試験では LIVS_DISTAL_HOLDOUT を [修正前の例](held-out.json)か[新規例](post-source.json)の seed にして、出力先を別にする。通常は下記。QUICK、FAST_CHECK、LIVS_FAST は開発用の短縮実行で、全件の検査時は未設定にする。

```powershell
python digits/compare.py BEFORE STAGE
foreach ($alt in '0','1') {
  $env:LIVS_VARIANT=$alt
  $env:LIVS_DISTAL=(New-Item -ItemType Directory "cases-$alt").FullName
  & $godot --headless --path STAGE -s (Resolve-Path digits/fold.gd) --quit-after 40
  blender --factory-startup -b -Y --python-exit-code 1 --python extremities/inspect_mesh.py -- $env:LIVS_DISTAL
  if ($alt -eq '0') {
    blender --factory-startup -b -Y --python-exit-code 1 --python digits/enclosure.py -- STAGE $env:LIVS_DISTAL
  }
}
```

[Windowsの安全確認と専用試験先の手順](../locks/README.md)を適用。標準矢印・I字の実描画を操作前後に読み取り専用で確認。LINK と EXE は専用ショートカットと試験用実行ファイル。RUN はDの未使用の試験先。body、limb、RUN 直下の3つの試験設定を分離する。

```powershell
foreach ($s in 'bench','digits','restore') {
  python play_win.py LINK EXE P2.35 "RUN/body/$s" --suite $s
}
python play_win.py LINK EXE P2.35 RUN/limb/initial --suite restore --forearm-pair
foreach ($s in 'extremities','restore') {
  python play_win.py LINK EXE P2.35 "RUN/limb/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python play_win.py LINK EXE P2.35 "RUN/$s" --suite $s
}
```

試験記録を作り直す場合、別作業コピーの空の evidence/digits35 に before.png と after.png を置き、最初の3行を使用する。固定版の再検算では最後の3行を使用。再生成した2表のSHA-256を[再取得ログ](../evidence/digits35/retrieval.log)と比較する。

```powershell
blender --factory-startup -b -Y --python-exit-code 1 --python digits/replay.py -- --pack STAGE RUN/body/digits evidence/digits35/live.csv
blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- --forearm --pack STAGE RUN/limb/extremities evidence/digits35/surfaces.csv
python digits/collect.py RUN FFMPEG
python digits/audit.py FFMPEG
blender --factory-startup -b -Y --python-exit-code 1 --python digits/replay.py -- STAGE evidence/digits35/hands.npz CHECK.csv
blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- --forearm STAGE evidence/digits35/poses.npz LIMB.csv
```
