# 左手で物を運ぶときの手首と肘

レビュー用ブランチ codex/hl-00-review は開始時にリモートとローカルが [4f9217d](https://github.com/mereep11001zzz-sketch/livs/tree/4f9217db0036791c05661dbbf0329e62b60611ee/game/p2) で一致し作業ツリーはクリーン。P2.21で[運搬時の手首](../evidence/measure21/seg-pass-1-1-carry.jpg)が強く折れたように見える。P2-03・H02・H08で、近景と軽量の外皮、指の腹、両支点、運搬姿勢を同じ経路で再検証する。

## 参照と測定方法

2026-12-20 JST。検索した項目は wrist functional range of motion daily activities、ISB third metacarpal wrist coordinate system。下記の資料は参照のみ。図、本文、人体計測データの転載・同梱なし。

- [Wu ほか、ISB関節座標系の提言 Part II、2005年](https://media.isbweb.org/images/documents/standards/isb_jcs_part_ii.pdf#page=9)の手関節の節、第三中手骨と橈骨の長軸。実装では肘から手首、手首から中指の付け根への2本のベクトルのなす角を bend とした。各骨の代理支点を使うため安静時もゼロにならない。医学的な屈伸角や橈屈・尺屈と等価ではない。
- [Ryu ほか、1991年、機能動作時の手関節可動域](https://pubmed.ncbi.nlm.nih.gov/1861019/)と[PMID 34049729、日常動作の手首の連動](https://pubmed.ncbi.nlm.nih.gov/34049729/)の抄録。動作ごとの違いと方向別の運動を踏まえ、最大角を一つ決めて全動作を合格とする方法は見送る。接近、掴んだ瞬間、運搬中を区別し、前腕の遠位補助骨と手の相対回転 residual、手の回転のステップ間差 speed、前腕遠位の同じ差 swivel も測る。すべて度単位で、時間当たりの角速度ではない。
- [既存の接触条件](../grip/README.md)の小物と[体節・長さの条件](../measure/README.md)を維持。接触のほか、試験上の摩擦容量が0.3924 Nを下回ると失敗。手首と肘の近傍で皮膚の辺長を同じ個体の安静時で割る。長さ1 mm未満を除外し、w05・w95は手首の5・95パーセンタイル、eは肘。骨が短くなる方法や小物を手に合わせる方法は使わない。

## P2.21の測定

[probe.gd](probe.gd)の9条件は基準、手幅、指長、両者複合、短腕・長腕、2つの複合、到達不足。M・F、近景・軽量で各75時点。[角度・接触の2,700件](before.csv)と[各26時点の外皮936件](before-skin.csv)を記録した。step 0〜49で接近、50で保持、51〜74で目標を移動。最後の到達不足にも試験スクリプトから目標位置を直接与えるので、後半に届く位置に変わることがある。実機で K による運搬を拒否したときの挙動とは区別する。

基準Mの接近中の最大角55.42°、Fは65.39°。追加した姿勢で外皮の交差を12件検出。P2.21の588姿勢と入力の組合せ、時点が異なる。接触と姿勢の改善案を同じ条件で試し、交差を残した条件は区別する。再現は P2.21 の[変換手順](../measure/README.md#再現)でステージを作成し、空の記録用フォルダーを LIVS_WRIST に、LIVS_WRIST_QUICK を0に指定する。

```powershell
& $godot --headless --path $stage -s "$g/wrist/probe.gd" --quit-after 100
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/wrist/skin.py" -- $stage $env:LIVS_WRIST "$env:LIVS_WRIST/skin.csv"
```

## P2.22の変更と結果

[実装](../app/actor.gd)では、肩と手首の距離と上腕・前腕の長さで肘の動ける円を求める。接近時は体側の後ろへ肘を引き、手を下ろす間に中指の付け根の方向を使って肘の位置を選ぶ。小物の上方72 mm、前方55 mmに手首目標を一度ずらしてから両指を閉じる。小物の位置、寸法、接触判定を変更していない。

[候補の比較](grid.csv)は手の向きの変更量と、親指・人差し指の2関節で戻す割合を変えたもの。手の向きだけを0.24 rad変える試作は最小接触面積が約6.4 mm²で、摩擦容量が不足した。手の向きに合わせて両指の関節で半分ずつ向きを補正し、手の寸法に合わせて閉じ幅を再調整した。[経路変更前の案](early-skin.csv)では男性の脇の交差が増えた。最終案は手の向きをMで0.24、Fで0.28 rad変えた。Mに0.28を適用すると最短の腕でも静的な長さは目標まで0.36 mm余り、1 mmの安全幅だけで拒否していた。現在の姿勢では腕の長さそのものが足りない。

| 基準体・近遠の大きい値 | P2.21 | P2.22 |
|---|---:|---:|
| M 接近から運搬の最大角 | 55.42° | 32.33° |
| M 保持 → 運搬終端 | 41.12° → 28.86° | 23.34° → 5.00° |
| F 接近から運搬の最大角 | 65.39° | 32.51° |
| F 保持 → 運搬終端 | 44.99° → 31.04° | 24.64° → 5.39° |

[2,700時点の改修後](after.csv)と[外皮の再検査](after-skin.csv)。同じ936件の非隣接三角形の交差は12件から0件。共有頂点のある面と時点間の変形は対象外。[従来の動作588姿勢](travel.csv)、[体節680件](segments.csv)、[手と前腕専用形状64条件](hand.log)も再試験した。

残る問題もある。到達可能な8設定では、手首付近の辺の縮みは軽減したが、男性の肘の辺長比の95パーセンタイルの最大は1.546から1.599へ増加。Fの手の1ステップ最大角度変化は10.76°から12.81°へ増加した。角度の小ささだけで自然な動作とは判定していない。特に肘頭側の突出と皮膚の伸び、伸ばしたままの中指以降の連動が残る。

## Win64の手順と照合

- [ビルド元](https://github.com/mereep11001zzz-sketch/livs/tree/3f2e205d64f8e826cc48c61cb41d45f8ba925d5e/game/p2)で [P2.21の原本変換手順](../measure/README.md#再現)を適用。原本5点と再変換した12データは前版と一致。P2.22で変更した部分はGodotの計算、表示と試験。旧版を更新する際は、Dの専用試験先にある既存5ファイルとショートカットを照合し、隣で検証した全5ファイルをフォルダーごと差し替えた。常設版・本人のセーブを使用していない。
- [起動前](../evidence/wrist22/before.png)・[終了後](../evidence/wrist22/after.png)には別の作業フォルダーで [cursors.py](../../p0/tests/cursors.py) を実行して標準の矢印・I字の描画を読み取り、目視とハッシュで確認した。異常・未確認時は試験を開始しない。補助ポインターは変更しない。
- E は把持動作中に腕全体と指の寄りを切り替える。M は支点の表示で、前腕と手首から中指の付け根へ向かう線がつくる3D角度を表示。画像上で測ると投影の影響を受ける。[操作記録](../evidence/wrist22/wrist-run.jsonl)には全フレームの世界座標と表示位置、[画像番号](../evidence/wrist22/wrist-stills.json)は0始まり。入力は起動と終了をWindows側、テスト内のキー操作をGodotのイベントで実行した。本人の試遊は未確認。
- 指腹の接触は全フレームで計測。各段階の最終フレームは [CPUで再構成した外皮の頂点列](../evidence/wrist22/world.npz)も保存し、[独立した検査](real.csv)で全身の三角形を固定小物の各面から0.05 mm内側で切って内部に残る面を調べた。GPUのラスタライズ結果を直接読み出した頂点列ではない。

### 再現

以下はリポジトリ直下から。$g は game/p2 の絶対パス、$stage は変換後のプロジェクト、$godot はGodot 4.5.1 stableのコンソール版、$ff はFFmpeg。先の形状検査は上の手順で実施。角度の候補を検査する場合は別の空作業先で次を実行する。

```powershell
python "$g/wrist/variant.py" $stage "$work/grid"
$env:LIVS_WRIST = (New-Item -ItemType Directory "$work/options").FullName
& $godot --headless --path "$work/grid" -s "$g/wrist/grid.gd" --quit-after 100
& $godot --headless --path $stage -s "$g/grip/scan.gd" --quit-after 120
```

$run は試験用の空フォルダー。許可済みの試験専用リンクとEXEを $link、$exe とし、上の安全確認後に試験を開始。証拠の再作成は別の作業コピーで行い、既存の動画は上書きしない。

```powershell
foreach ($s in 'bench','wrist') {
  python "$g/play_win.py" $link $exe P2.22 "$run/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python "$g/play_win.py" $link $exe P2.22 "$run/$s" --suite $s
}
python "$g/wrist/collect.py" $run $ff $stage
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/wrist/runtime.py" -- "$g/wrist/real.csv"
python "$g/wrist/audit.py" $ff
```

保存済みの証拠だけを照合する場合は最終行で実行可能。未達は、肘の変形、指を畳む自然さと解放後の運動、左右両手や別寸法の小物での適用範囲。
