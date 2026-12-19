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
