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

## P2.03

小物中心 (0.255,1.070,0.355) m、寸法32×36×85 mmを先に固定。腕2節の到達と実指の三角面を検査。src/hand_samples.gd を一時プロジェクトに置き lab.tscn のスクリプト参照をそのコピーへ替えてヘッドレスで実行し、LIVS_P2_CAPTURE へ候補姿勢を出力。そこで python fit.py（NumPy、SciPy 1.18.1）で近遠共通の手首姿勢を探索。src/clip_test.gd も同じ手順で101時点を検算した。

[初稿](evidence/03-before.log)は女性の到達距離不足と男性指の進入あり。小物を固定したまま両体の立ち位置をZ +0.08 mに置き、手の向きと接近経路を補正。[再検査](evidence/03-after.log)と[描画時の保持](evidence/03-hold.log)で基準形状の近遠を対照。実指の三角面を小物のYZ範囲で切り、X方向の対向する間隔を記録。親指と他指の接点は小物の縁に偏る。[初期の見切れ](evidence/03-occlusion.jpg)のためカメラを変更。指の腹、他の体型での接触は未達。次はWin64で観察・保存・負荷を再試験。

## P2.04

1837a0b で python game/p2/build.py --godot $godot --out ../export04 を実行。Dの専用リンクで full、restore、bench の3プロセスを起動し、いずれもEscで正常終了。[実機の旧記録](evidence/04/)にマニフェストと計測値を残し、旧ZIPは登録しない。再起動の視点不一致を避けるため F5 で保存した。髪が頭と一体で振れる、近景の生え際に不自然な束がある、胸郭・筋量の操作が内部表示と十分に連動しない。次はこれらの修正、専用形状と再取り込み、全条件の再計測を行う。

## P2.05 制作

Adults.blend のコピーから src/variant.py と src/growth.py を別々に実行。専用の前腕では右手末端の面を除き、境界から3周の面を新設。右手と指の骨を除いた。[閉境界検査](evidence/05-variant.log)で非多様体辺0。成長比較用では10個の高さ基準と頭蓋・顎・四肢の別曲線を使用。[専用データの初回失敗](evidence/05-growth-first.log)は存在しない層の読み込みで発生し、表層だけを読む分岐へ直して[再描画](evidence/05-growth-retry.jpg)した。Aは計測用、個体保存の対象外。Xは右前腕の専用切替。Pは人体と毛束の簡略化対照で保存の対象外。顔・髪と個体設定は保存対象。次は4つの編集ファイルから再ビルドしてWin64の全条件を実施する。

## P2.06 制作

78f26a3 の[実機検算](evidence/05/audit.log)で、男性の腕上げ時の脇の辺長比p95が2.457。動画と静止画の再検査ではWindows上で EAR と Ear、Jaw と jaw の画像名が衝突した。静止画の接頭辞を分けて再抽出し、全87枚を再照合した。ZIPは最終候補のみ登録する。

src/correct.py で骨の回転を織り込んだ近傍辺の緩和と逆スキニングを行い、挙上時の補正をゲーム用データに焼いた。実装は周辺への変形分散で、筋腱の物理的再現は未達。[旧版](evidence/05-groom.log)で長髪ガイドの肩への貫通を認め、通過経路を変更。途中で[最大5.22 mmの根元ずれ](evidence/06-root-before.log)を検出した。補正は根より先だけに行い、[再検査](evidence/06-groom.log)した。符号は最近接面の法線による近似。動画での干渉・束の幅とは区別する。次は固定ソースの実機再試験。

## P2.07 制作

d7777d1 の初回のベンチマークはCIM起動の待ち時間によりメモリを1条件しか取得できなかった。[未完の測定](evidence/06-bench-incomplete.jsonl)は不採用。PIDを確認してEscで終了した。計測側をPDH常駐クエリに替え、同じ配布物を再実行。11条件を取得した。[検算](evidence/06/audit06.log)に残るしゃがみ時の男性の膝の辺長比p05は0.506。補正を膝と股関節にも拡張し、[同じ横向き](evidence/06/0699.jpg)で再検査する。頭蓋、前腕、下腿、脊柱と筋経路の代理形状を追加し、斜めの層比較を追加した。バージョンごとのZIPは履歴へ重複格納しない。

## P2.08 制作

8bf3713 の[実機検算](evidence/07-audit.log)で膝は改善したが、同じ配布用の各データをBlenderで開いて共有頂点のない三角面間の交差を調べたところ、安静時の足先・口周辺・脇としゃがみの大腿に[交差候補](evidence/07-crossings.log)を検出した。女性の近景ではしゃがみによって対側の脚をまたぐ候補が24組。局所の隣接頂点を反復緩和し、影響する範囲だけを実行用の表面としゃがみ補正に反映した。これは編集ケージを直接変えない出力時の処理。再ビルド時に毎回適用する。次は実機の4姿勢と近遠を同じ方法で検査し、未検証範囲を残す。

## P2.08 検算

1622a4a から4原本を再変換し、実機の初回・復元・負荷を各プロセスで実施。証拠保存点 3873a412c6ba80b9c97343e3e8825be92f670620 をGitHubから別の作業先へ取り直し、ZIP、動画1,233フレーム、照合用の静止画102枚を含む媒体146点と全実行データ11件の再変換を照合した。試験の合否と残る形状・接触・頭髪の課題は README.md に記録。P2未完、正式採用・P3は保留。
