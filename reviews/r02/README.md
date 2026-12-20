# LIVS M01・F01 / R02

技術基準は codex/hl-00-review の 7a850a9b1fee0096448b1951897d172e3786623c。照合したリモート先端と一致。OneDrive 側の旧コピー 7aeee26 は変更せず、D:/LIVS-R02/code の同じ保存点から始まる専用枝 codex/r02-body-wardrobe を使用した。開始時の差分なし。既存の展開済み R02 全15ファイルを ZIP とバイト照合。R01、P2.58 の試作、P2.57b の外形は使っていない。

資料は LIVS-3D制作資料一式-R02.zip （SHA-256 e258611622f3db7b0d986342df9a1f6a01e167918136372f182b3c47ac056394）。男性・女性の PDF 2〜5頁、各 fig、指定原本の B の輪郭と A の髪。男女の独立した面構成の出発点は Blender Studio Human Base Meshes v1.3.0 の Dan Ulrich 作 Body Male / Female - Realistic（各コレクションの CC0 表示を確認）。素材ファイルの SHA-256 は d1049baddcb24d01d6ba60a21f0ee7bffc39a982b6fcf3241c7f21e83598489f。人体の寸法・輪郭・顔と表面表現を変更。技術基準のキャラクターは同バンドル中の別のケージを使用している。

## 保存点 1

D:/LIVS-R02/studio/fit6.py を Blender 4.4.0 でバックグラウンド実行。F01の腰への腕の影響を頂点の連結で修正。しゃがみで生じた内腿の布の重なりと短い裾を修正。試行結果は studio/fit2.txt、fit3.txt、fit5.txt、fit6.txt に分けた。4姿勢の仕上げ面で交差候補0。次は顔と静止時の髪を合わせる。原本と無衣装資料はローカルのレビュー用保存先に限定する。
