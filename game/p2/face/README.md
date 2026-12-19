# P2-03 / H07 表情の検査

この章は[P2.14の固定記録](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2)。P2.14の検査器は同じコミットの原本で実行する。現在の版は[体積・配分の試験](../volume/README.md)を参照。

再開時のレビュー先 codex/hl-00-review と作業ツリーは 8e0f52ddbb9cb1637ca6d040e161794dbb3e3377 で一致し、未コミット変更なし。P2.13の[閉眼](../evidence/groom13/blink.jpg)は眼球を縦方向に縮めて非表示にし、[開口](../evidence/groom13/jaw.jpg)は外付けの暗い楕円を拡大していた。瞬き量に応じて開口を弱める処理もあった。原本の上下まぶたの縁36点と口裂周辺28点の輪、眼窩内側279点と口腔側651点を確認。

## 先に定める条件

- M、Fの両目で、眼球の大きさを保ち、まぶたの表面で開閉を表す。両端を保ち中央の上下間隔を測る。閉眼時0.6 mm以内、半閉時は安静と閉眼の中間、安静復帰後の残りは0.1 mm以内。上まぶたの移動が下より大きい。眼球と外皮の交差は三角面でも検査する。
- 下顎の回転と移動で唇を開き、元の口腔面を見せる。上下唇の中央開口は安静1 mm以内、開口12 mm以上。瞬きだけで顎が閉じず、開口だけで目が閉じない。これらは目視可能な試験用の目標で、実在する人の寸法の母集団値ではない。
- 頭部形状・顔立ちの入力を姿勢や表情で上書きしない。安静・途中・終点・復帰と同時入力を、近景・軽量の両方で比較する。正面と斜め・横を撮り、形状差分、骨支点、眼球の位置と両目の状態をログで突き合わせる。特定の入力で通っても全体型の保証にはしない。

## 参照台帳

- [1980年の瞬きの高速度撮影研究、PMID 7369314](https://europepmc.org/article/MED/7369314) の抄録。自然な瞬きと強制的な閉眼を区別し、上まぶたの下降と下まぶたの鼻側への小さい動き、眼球を回転で隠さないことをH07の設計と検査に適用。
- [2005年の顎運動の研究、PMID 15777532](https://europepmc.org/article/MED/15777532) の抄録、目的と方法。下顎の回転と滑走を区別する。顎関節側を支点とする開口、下唇・顎先の追従を検査する。
- [安静時の前歯の露出に関する2004年の研究、PMID 14973560](https://europepmc.org/article/MED/14973560) の抄録、測定方法。安静時の唇と切縁の相対位置を観察し、開口で外から見える部分と口腔面の交差を区別する。H07、P2-03に適用。
- 3論文の抄録はEurope PMC APIから取得した。図や本文、被験者の数値を使っていない。いずれも参照のみ。編集元のライセンスとクレジットは[台帳](../PROTOCOL.md)と[CREDITS](../CREDITS.txt)を参照。


## P2.14 の検査結果

| 安静 | 閉じ始め | 閉眼 | 戻り途中 |
|---|---|---|---|
| ![安静](../evidence/face14/f0005.jpg) | ![閉じ始め](../evidence/face14/f0007.jpg) | ![閉眼](../evidence/face14/f0012.jpg) | ![戻り](../evidence/face14/f0016.jpg) |
| 開口 | 開口と閉眼 | 斜め | 横 |
| ![開口](../evidence/face14/f0037.jpg) | ![両方](../evidence/face14/f0044.jpg) | ![斜め](../evidence/face14/f0062.jpg) | ![横](../evidence/face14/f0070.jpg) |

[Win64録画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/87c6c9de201078462ac671dc60331b37d6d17f5b/game/p2/evidence/face14/face.mp4)と[入力・骨・縁の座標](../evidence/face14/face-run.jsonl)は0始まりの866枚。両成人を同画面で操作した。Bで瞬き、Jで開閉口。閉眼時の左右の中央の隙間は最大0.47472 mm、開口時の中央間隔は20.790〜22.878 mm。開口中の瞬きで開口幅を維持。両まぶたの縁と唇は安静に戻った。眼球を縮めず、両端と中央の変化は[画像](../evidence/face14/face-stills.json)と数値の両方で判断する。両端の固定精度は未定量。

[測定表](surface.csv)はM、F、専用前腕MX、FXの4体 × 近遠 × 顔4条件 × 瞬き・開口・頭部回旋を加えた同時操作 × 11段階。基準、9項目すべて−1と＋1、Brow・Nose・Lip・Cheekを＋0.75かつ他5項目を−0.5とした組合せを検査した。後者は修正に使ったので未知例に数えない。[検査器](verify.py)でWin64の姿勢と対応させ、開口の中央間隔は出力精度内で一致した。

[Godotの最終骨変換と形状差分](sweep.gd)で復元した外皮のうち、原位置で目の高さから175 mm下より上の頂点だけで構成される面を頭部座標で検査。[Blenderの面交差ログ](bvh.log)では頂点を共有しない顔面同士、前歯上下・舌・外皮の各組で交差0。球面からの最小余裕0.22599 mm。頭部比率の拡縮を戻した値で、GPU描画後の実寸、口腔内の完全な上下噛み合わせ、全入力の組合せを保証しない。成長計測モデルはこの検査に含めない。

| 境界での画面の接近 | 上限で同時操作 | 混合条件 | 専用前腕 |
|---|---|---|---|
| ![両者の耳が接近](../evidence/face14/f0397.jpg) | ![上限](../evidence/face14/f0436.jpg) | ![混合](../evidence/face14/f0632.jpg) | ![専用](../evidence/face14/f0785.jpg) |

全項目上限の拡大比較では隣の耳との余白が不足する。横顔の口元、顎下、まぶたの厚み、目の配置の独立性と表情の自然さは引き続き検討する。前歯上下各6本と簡略な舌のみ。臼歯・発話・咀嚼の試験なし。H07全体は未達。

## 制作時に直した箇所

- まぶたを直線補間すると途中で眼球に約4.4 mm入った。眼球に沿う中間形状を追加。顔立ちの差分が眼窩を引く箇所も約2.1 mmの干渉があり、適用領域を狭めた。上限の耳変形で軽量Fに生じた自己交差2組は横方向の変形順を保つよう修正した。
- 下の犬歯がFの下限形状で口腔面に達したので高さを調整した。最終版は全1,056条件で再検査。上記の初期値は作業中の観測で、最終ログには含めていない。
- [成人](../master/Adults.blend)と[専用前腕](../master/Forearm.blend)にまぶたの形状キー Blink と HalfBlink、顎骨 Mandible、Pigment を保存。Open は編集時の開口見本なので、顎骨との二重適用を避ける。実行時は眼球上で虹彩を描き、顎をMは0.158 rad、Fは0.170 rad回して下に1.6 mm、前に3 mm移動する。[口腔原本](../master/Oral.blend)は自作で上側を頭、下側を顎、舌を顎の動きの65%に追従させる。寸法は造形上の選択。
- [歩行・四肢](motion.log)244姿勢と[把持](grip.log)164姿勢を更新した外皮で再検査。[握りによる下腿の変位](drift.log)0、[指の条件](scan.log)64件で検出違反0。[眉](brow-fixed.log)216条件を通過。[毛束の静止検査](after.csv)432条件と[運動検査](replay.csv)2,592時点では最初の接続区間を除く毛束・下地と体表の交差0。P2.13の入力列から再構成し、P2.14実行ログで各区間の回転、遅れ、瞬き、顎、髪と体型を再照合した。透明度の濃度見本は同じシェーダーのP2.13、ゲーム画面の比較は[P2.14の18条件](../evidence/face14/optics.csv)。

## 再現

Windows、Godot 4.5.1.stable.official.f62fdbde1と同版のreleaseテンプレート、Blender 4.4、Python 3.12、NumPy、Pillow、FFmpeg 7.1を使用。PowerShellで取得したリポジトリ直下から実行。$godot と $ffmpeg は各実行ファイルの絶対パス。既存原本からの通常の書き出しには次だけを使う。

```powershell
$g=(Resolve-Path game/p2).Path
python "$g/build.py" --godot $godot --out ../export14
python "$g/grip/audit.py" $ffmpeg
```

audit はリポジトリにある固定版を検算する。手元で再出力した版については新しいマニフェストの baked と原本を照合し、別途操作する。PCKやZIPの再生成でのバイト一致は前提にしない。

測定用の作業コピーは次のように作る。

```powershell
$scratch=(New-Item -ItemType Directory ../face14-stage).FullName
Copy-Item "$g/app/*" $scratch -Exclude *.bin,*.uid,*.import,.godot
foreach ($m in 'Adults','Forearm','Growth') {
  blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/bake.py" -- $scratch
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- $scratch
foreach ($m in 'Hair','Oral') {
  $script=$m.ToLower()+'_bake.py'
  blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/$script" -- $scratch
}
$env:LIVS_FACE_OUT=(New-Item -ItemType Directory ../surface14).FullName
& $godot --headless --path $scratch -s "$g/face/sweep.gd" --quit-after 30
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/face/intersect.py" -- $env:LIVS_FACE_OUT $scratch
& $godot --headless --path $scratch -s "$g/groom/brows.gd"
```

[歩行](../motion/README.md)と[把持](../grip/README.md)の測定にはこのコピーを使用。[毛束](../groom/REPRODUCE.md)の計測用変更は別コピーで行い、LIVS_REPLAY を [P2.14の入力列](../evidence/face14/groom-run.jsonl)に設定する。

[Windows隔離手順](../REPRODUCE.md)でDの使い捨て領域に全5ファイルを一括配置する。専用リンクを $link、専用実行先を $exe とする。毎回画面操作に入る前と終了後に空の作業ディレクトリから game/p0/tests/cursors.py を実行し、白黒背景の矢印とI字両方を実描画で確認。未確認・異常なら画面操作せず、補助ポインターを維持する。[開始前](../evidence/face14/before.png)と[終了後](../evidence/face14/after.png)は同一。[実行結果](../evidence/face14/audit.log)はWindows自動操作で、本人の試遊は未実施。

```powershell
foreach ($s in 'bench','face','groom','full','restore','pinch') {
  python "$g/play_win.py" $link $exe P2.14 "../runs14/$s" --suite $s
}
```

再収録は別の作業コピーの空の evidence/face14 に before.png と after.png を置き、`python game/p2/grip/collect.py ../runs14 $ffmpeg` でまとめる。30 fps・無音。既存動画を上書きしない。計測は収録を止めた bench で行う。

形状キー作成そのものをやり直す場合のみ、$prev に [P2.13](https://github.com/mereep11001zzz-sketch/livs/tree/8e0f52ddbb9cb1637ca6d040e161794dbb3e3377/game/p2)の game/p2 の絶対パスを指定し、別ファイルへ出力する。P2.14の原本には重ねて適用しない。

```powershell
$out=(New-Item -ItemType Directory ../expression-study).FullName
foreach ($m in 'Adults','Forearm') {
  blender --factory-startup -b -Y "$prev/master/$m.blend" --python-exit-code 1 --python "$g/src/expressions.py" -- "$out/$m.blend"
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/oral.py" -- "$out/Oral.blend"
```
