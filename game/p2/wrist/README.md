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
