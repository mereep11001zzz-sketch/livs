# P2 検証経過

## P2.01

起点と使用条件は [PROTOCOL.md](PROTOCOL.md) に記録した。Windows、Blender 4.4、Godot 4.5.1。リポジトリ直下から実行し、bundle はJulien Kasparの男女2点を含む1.3.0の展開済みblendの絶対パスとする。

```powershell
blender --factory-startup -b -Y --python-exit-code 1 --python game/p2/src/author.py -- $bundle
blender --factory-startup -b -Y game/p2/master/Adults.blend --python-exit-code 1 --python game/p2/src/bake.py -- "$pwd/game/p2/app"
$env:LIVS_P2_CAPTURE=(New-Item -ItemType Directory ../pilot).FullName
& $godot --path game/p2/app --quit-after 70
```

編集原本はBlenderの骨と独立した3層の代理形状、連続外皮と23キーを含む。最初の変換で女性の一部頂点が4影響に切り詰めると合計0.99未満になり停止。上位4つを正規化して再検査し、[変換](evidence/01-bake.log)と[実描画](evidence/01-godot.log)を実施。男女各25000三角形、遠景11750。内部は形状の概略で、完全な骨・筋腱・支持層や相互作用は未達。

髪なしの[正面](evidence/01-0.jpg)、横、背面、斜めと寄りを実描画。[虹彩が白目の中に埋まる](evidence/01-4.jpg)、[足先の見切れ](evidence/01-6.jpg)、寄りで人物間の重なりを確認。次は親の縮尺を補正して構図を広げる。現時点の操作パネルには未接続の操作を含み、提出判定には使わない。

## P2.02

再変換後に Blender で Adults.blend を開き src/groom.py を実行し、生成された master/Hair.blend に src/hair_bake.py -- <app絶対パス> を実行。Godot --path game/p2/app --fixed-fps 50 --quit-after 450 で再描画。髪なしの目の子ノードの縮尺と[足の寄り](evidence/02-feet.jpg)を修正。後続の試験は各回未使用の出力先を指定。

- [分け目の露出](evidence/02-before-1.jpg) → [根元方向の連続化](evidence/02-after-1.jpg)。毛先と耳の干渉は残る。
- [表情で全身の陰影が変化](evidence/02-before-8.jpg) → [法線つき絶対形状](evidence/02-after-8.jpg)。口の開きは補助口腔形状。解剖学的な顎の動きは未達。
- [腕の重なりと脇の引きつれ](evidence/02-before-11.jpg) → [上腕重みと表示幅の修正](evidence/02-after-11.jpg)。前腕の輪郭は要改善。
- 次は固定寸法への到達、実指の測定、プロファイル、髪と負荷のWin64対照。
