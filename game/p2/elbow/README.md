# 肘の曲げ補正と把持時の指

開始時は codex/hl-00-review のリモート、作業先とも [297375d](https://github.com/mereep11001zzz-sketch/livs/tree/297375db7ea5446da0776b923f9588f046f991f9/game/p2) で一致。未コミットの変更なし。P2-03、H02、H08と軽量版のP2-06を検査する。

## 対照と出典

2026-12-20 JST。調査語は skinning elbow example-based deformation、grasp finger postural synergies。資料は参照のみ。外部の図、形状、数値データ、コードは同梱していない。

- [Mohr & Gleicher, Building Efficient, Accurate Character Skins from Examples, 2003](https://research.cs.wisc.edu/graphics/Gallery/SkinFromExamples/skin-from-examples.pdf) の図2・5、4.1節。曲げによる体積の減少と内側の食い込みを分けて見る。補助関節を増やす案も検討し、既存の支点を使い、角度の異なる二姿勢を基準に局所の頂点差分を作る方法を試した。
- [Santello・Flanders・Soechting, Postural Hand Synergies for Tool Use, 1998](https://doi.org/10.1523/JNEUROSCI.18-23-10105.1998) の抄録をEurope PMCで確認。指の運動の連動と道具による調整を分ける。右手の静的な模倣姿勢の研究から左手の把持力を算出しない。親指と人差し指の向き、圧縮と摩擦は[P2.22の判定](../wrist/README.md)を維持し、中指・薬指・小指を段階的に曲げる。関節角度と補正係数はこのゲームの試作用。
- [P2.22の運搬時の絵](../evidence/wrist22/M0-arm.jpg)で肘の外側に尖りがある。近景Mのステップ74では頂点4280と4352を結ぶ辺が安静時の約1.85倍まで伸びた。まず[旧版](previous.csv)、[長さと平滑化を優先した試作](collapse.csv)、[曲げた状態の厚みも補正した案](sections.csv)を同じ条件で比較した。

## 何を測ったか

[手の経路](../wrist/probe.gd)の男女各9設定と近景・軽量の各75時点で[角度・関節長・隙間・皮膚の辺長比](after.csv)を確認。そのうち各26時点で[外皮同士の交差](after-skin.csv)と[肘断面](sections.py)を測った。肩から肘と肘から手首の単位方向の和に垂直な面を肘支点に通し、最も近い連続した閉じた輪郭で面積を計算。broken は交線の接続数が2でない箇所。fold は支点から85 mm内にある隣接三角形の法線間の角度。middle、ring、little は各末節が主に動かす頂点から小物までの最小距離で単位はmm。面同士の最短距離ではない。面の貫通は別の試験で判定する。
