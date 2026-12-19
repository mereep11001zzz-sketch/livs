# P2.09 接触試験の事前定義

2026-12-20 JST。レビュー先と手元の先端 2bfa794b1ebac6d42182f61634489e0a8cf8cf39、後続なし、作業ツリー変更なし。P2.08の実機ログではMの親指側が上端、他指側が下端の接触。Fは奥行きの縁。単なる隙間や指名だけでは把持成功としない。

[原著の図1・2と解析](https://pmc.ncbi.nlm.nih.gov/articles/PMC3177614/)では、指腹と平面の接触領域と滑りを観察している。面積と接触の維持を別々に測る。[Westling・Johansson 1984 抄録](https://pubmed.ncbi.nlm.nih.gov/6705863/)を参考に、小物の質量と摩擦余裕を独立の対照にする。ともに文献参照のみ。映像、組織・生体データ、コードは転載しない。

- 物体は既存の32 × 36 × 85 mm。中心 (0.255, 1.070, 0.355) m。両側の法線方向はワールドX。物体の中心・寸法を指位置から決定しない。
- 旧版の±2 mmは最大許容隙間。今試験では側面の各辺から3 mm以上内側に限定し、親指と人差し指の腹が向かい合い、圧縮後に面を形成することを別途要求。数値誤差の許容0.05 mm。両面それぞれ有効な投影面積6 mm²以上。パッドを追加しない。接触前の指腹を小物側へ引き伸ばさない。
- 質量40 g、重力9.81 m/s²、静止摩擦係数0.45の仮想テスト。摩擦が十分な場合と不足する場合を同じ姿勢で対照にする。数値はゲーム内検査のための仮定で、医学的な基準や材質の実測ではない。
- 接近・圧縮・保持・運搬・解放で、見える手の三角面と小物の貫通を検査する。近遠、手幅、指長、複合・体型変更を分ける。基準体だけで通った結果を他条件へ一般化しない。

## P2.10での修正とP2.11の実測

事前定義は b68c477。P2-03・H08の左手で使う。P2.09の実機ソース 89e845a に対し、[フレーム0038](../evidence/grip09/webbing.jpg)の男性母指球に尖り、画面右下に重なりが出た。手の付け根の一部が親指と一緒に移動し、4905と4904をつなぐ辺が約4.8倍まで伸びた。該当する皮膚を指の領域から除き、足の行を分離。a9823de で修正し、P2.11でも[同じ視点とフレーム](../evidence/grip11/0038.jpg)を再確認した。旧版の最小隙間だけではこの変形を検出できない。

- Blender 4.4.0で変換。Godotの座標で手首から見た親指・人差し指の支点と末端の骨を男女ごとに設定。頂点の連結領域と手首からの位置で重みを決め、付け根を平滑化。軽量化で左手から肘までの密度を優先した。P2.11では[右手の重みと骨盤中央も調整](../motion/README.md)。編集ケージの頂点番号を使うため、トポロジー変更時には再指定が必要。
- [Godot 4.5 MeshInstance3D](https://docs.godotengine.org/en/4.5/classes/class_meshinstance3d.html#class-meshinstance3d-method-bake-mesh-from-current-skeleton-pose) の骨姿勢の焼き込みはブレンド形状を無視する。原典の仕様を参照し、描画用の圧縮差分と骨の最終姿勢からCPUで頂点を再計算。GPU出力の頂点を直接採取した値ではない。資料のコードやデータは同梱していない。
- 形態変更時に指の対向角を二分探索し、押し込む前の左右の最小幅を27 mmへ近づける。対象物は32 mmのまま。両側で内側に入る末端の頂点だけを、骨変形を逆算して外向きに戻す形状を作る。閉じながらこの形状を適用する。変形途中の圧力や接触力を実測したものではない。
- 判定は手の実メッシュを小物の高さと奥行きで切り、法線X成分が対向側に0.8を超える末端の面を抽出。3 mm内側、厚さ±0.05 mmの範囲でYZ投影面積を積算。両面の小さい側に仮の圧力0.020 N/mm²をかけ、両側の摩擦上限を合算して0.3924 Nと比較する。回転モーメント、滑り速度、動的な荷重は含まない。保持後は手首の変位に追従し解放で切り離す。Slipは保持拒否を示す。
- 当初の運搬終点では肘に自己交差が発生。物体を身体に引き込む動きを減らし、終点を (0.193, 1.165, 0.397) m に変更した。旧経路の成功は主張しない。基準体M/Fの近遠について接近51点と運搬30点の列から1点おきに41姿勢を全身で検査。[164姿勢の結果](../evidence/grip11/self.txt)は共有頂点を持たない三角面同士の自己交差0。解放・他の体型と全フレームはこの自己交差検査の対象外。
- [ヘッドレス試験](../evidence/grip11/scan.txt)はM/Fと右前腕差分MX/FX、近遠、8設定で計64条件。各81姿勢。bad は手と小物の貫通または保持到達時の接触・摩擦不成立。全行空。身長±1、手幅または指長+1、両方±1、手幅+.75と指長−.75、基準。
- [Windows実行](../evidence/grip11/pinch-run.jsonl)は同一の小物で動画の冒頭954フレーム。男女の基準近遠と近景の手幅+1、指長+1、手幅+.75と指長−.75の計10例を運搬・解放。各例の運搬時最小値は[検算記録](../evidence/grip11/audit.log)に掲載。全例を通した最小は親指60.19、人差し指94.61 mm²。手の選択領域で許容幅を超える貫通検出0フレーム。男女の近景で摩擦係数だけを0.015に下げると接触面は残り、Kで物体が動かなかった。動画とフレーム番号は0始まり。Mは0〜476、Fは477〜953。Mの38とFの515が同じ視点。
- [全体試験](../evidence/grip11/full-result.json)・[別プロセス](../evidence/grip11/restore-result.json)・[負荷](../evidence/grip11/bench-result.json)・[把持](../evidence/grip11/pinch-result.json)はすべて P2.10 と同じ専用リンクから起動。PCK、画面IDが更新され、実行パス・EXEとリンクのハッシュは同じ。Escで正常終了。カーソル実描画は[開始前](../evidence/grip11/before.png)と[終了後](../evidence/grip11/after.png)で同一。P0・P1の常設先を使用していない。
- Core i9-10850K、RTX 2070 SUPER、1152×648、VSyncオフ。[事前予算](../PROTOCOL.md)と同じ11条件、各140区間。最大の中央値10.84 ms、最大のp95 11.33 ms、1人変更時最大28.21 ms、変更処理単体22.00 ms。終了時サンプルの最大はRAM 326.90 MiB、専用VRAM 154.83 MiB。全条件の[フレーム時間](../evidence/grip11/bench-run.jsonl)と[OS測定](../evidence/grip11/os.json)。外観や毛先のちらつきは未判定。

## 再現

以下の旧版の再現は [P2.11の固定点](https://github.com/mereep11001zzz-sketch/livs/tree/cb63dfd2c9bd604e730d9ebbc25f39178c640e7d/game/p2) で実施する。現行版は[P2.13の再現手順](../groom/REPRODUCE.md)を使用する。

[固定点](../README.md)をチェックアウトしたリポジトリ直下から実行する。前提は[制作ツールと試験環境](../REPRODUCE.md)と同じ。Godot 4.5.1 stableと同版Win64テンプレートを使用。原本と変換データのハッシュは[マニフェスト](../dist/LIVS-P2.10-Win64.json)。再出力のPCKのバイト一致は仮定しない。

```powershell
python game/p2/grip/audit.py $ffmpeg
python game/p2/build.py --godot $godot --out ../export11b
$g = (Resolve-Path game/p2).Path
$scratch = (New-Item -ItemType Directory ../mesh10).FullName
Copy-Item "$g/app/*" $scratch -Exclude *.bin,*.uid,*.import,.godot
foreach ($master in 'Adults','Forearm') {
  blender --factory-startup -b -Y "$g/master/$master.blend" --python-exit-code 1 --python "$g/src/bake.py" -- $scratch
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- $scratch
$env:LIVS_MESH_OUT=$scratch
& $godot --headless --path $scratch -s "$g/grip/mesh.gd"
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/grip/check.py" -- $scratch
& $godot --headless --path $scratch -s "$g/grip/scan.gd"
```

Dの使い捨て検証先に5ファイルを一式で置き、[既存手順](../REPRODUCE.md)で実行前後に矢印とI字の実描画を確認。異常・未確認なら操作しない。試験用リンクとその開く実行ファイルの絶対パスを指定する。下記の収録後の整理は証拠作成用の作業コピーでのみ実施する。

```powershell
foreach ($s in 'full','restore','pinch','bench') {
  python game/p2/play_win.py $link $exe P2.11 "../runs11/$s" --suite $s
}
python game/p2/grip/collect.py ../runs11 $ffmpeg
```

次は手首と肘の関節角、皮膚の伸縮、個体差と複合動作での自己交差を調べる。今の面積は特定の小物と左手に限定される。


### 再取得時の修正

ae5136f を別の作業コピーで開くと scan.txt と self.txt でGitの自動改行変換により検算に失敗した。66b26a1 で記録時のバイト列をそのまま格納した。同じ実測とメディアを使用し、ハッシュの期待値は変えていない。再取得後の[全54項目・全フレームと原本11ファイルの再変換照合](../evidence/grip11/retrieval.log)を参照。
