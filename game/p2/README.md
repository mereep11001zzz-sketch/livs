# LIVS P2.57b ｜ ヒトリヴの全身・個体差・リグ

![成人男女の皮膚つき全身。正面、髪なし](evidence/allocation57/FRONT.jpg)

| 横 | 背面 | 斜め |
|---|---|---|
| ![側面](evidence/allocation57/PROFILE.jpg) | ![背面](evidence/allocation57/BACK.jpg) | ![斜め](evidence/allocation57/3-4.jpg) |

| 同じ成人の骨格 | 筋腱を表示 | 脂肪・支持の代理形状 | 皮膚 |
|---|---|---|---|
| ![骨](evidence/allocation57/Bone.jpg) | ![筋](evidence/allocation57/Muscle.jpg) | ![支持](evidence/allocation57/Support.jpg) | ![表面](evidence/allocation57/Surface.jpg) |

| 顔 | 耳 | 手 | 足 |
|---|---|---|---|
| ![顔](evidence/allocation57/FACE.jpg) | ![耳](evidence/allocation57/EAR.jpg) | ![手](evidence/allocation57/HAND.jpg) | ![足](evidence/allocation57/FEET.jpg) |

| 同一個体・髪なし | 短髪 | 長髪 | カール |
|---|---|---|---|
| ![素顔](evidence/allocation57/bare.jpg) | ![短髪](evidence/allocation57/hair-1.jpg) | ![長髪](evidence/allocation57/hair-2.jpg) | ![カール](evidence/allocation57/hair-3.jpg) |

**中間試遊版。P2未完了。** 画像はエディターを介さずWindowsで起動した版の描画。成人MとFは互いの変形で作っていない。Blender Studioの別々のCC0外皮ケージを使用し、支点・形態・内部の代理形状を個別に構築した。人体・顔はスタイライズド、髪のみ写実寄りを目指す。頭髪の表現と人体の自然さは要修正。正式採用とP3は保留。

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ea069e8e35641674b10cce12811c84f061730d64/game/p2/dist/LIVS-P2.57b-Win64.zip)　[操作動画 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ea069e8e35641674b10cce12811c84f061730d64/game/p2/evidence/allocation57/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Adults.blend)　[資料と再現手順](contraction/allocation.md)

## P2.57b　左上腕の断面と外形

**G → 4** で左上腕を拡大。右側は肩から肘へ68%の断面。**M** で収縮補正、**L** で表示層、**3** で上腕骨側と尺骨側を切り替える。**K** で運搬し、**G** で離す。

| 二頭筋と上腕筋 | 脂肪・支持層 | 軽量版で運搬 |
|---|---|---|
| ![Mの筋](evidence/allocation57/M0-0-muscle.jpg) | ![Mの支持](evidence/allocation57/M0-0-support.jpg) | ![Mの運搬](evidence/allocation57/M1-0-carry.jpg) |
| ![Fの筋](evidence/allocation57/F0-0-muscle.jpg) | ![Fの支持](evidence/allocation57/F0-0-support.jpg) | ![Fの運搬](evidence/allocation57/F1-0-carry.jpg) |

左上腕筋と二頭筋の[体積比](evidence/allocation57/balance.csv)は中立体型のMで7.0%から16.3%、Fで7.4%から22.2%に変わった。筋の境界と皮膚までの厚みを同時に調整。[試作aの交差4件](contraction/trials/allocation-a.csv)が[再試験](evidence/allocation57/probe.csv)で解消した。実機の[736姿勢と補正なしの対照](evidence/allocation57/envelope.csv)で検査した筋・支持層・皮膚の意図しない交差は0。[脂肪の配分計算による反対側の変化](contraction/allocation.md)も記録。**上腕筋の体積不足、左右の整合、支持層の局所的な拡大は未達。**

[ビルド入力](https://github.com/mereep11001zzz-sketch/livs/tree/5bbeb55219598df434a037271502bc5457807b73/game/p2)から[12点を再生成](evidence/allocation57/rebuild.log)。[ファイル一覧](dist/LIVS-P2.57b-Win64.json)・[実機5回と動画の検算](evidence/allocation57/audit.log)・[男女の未圧縮頂点から再計算](evidence/allocation57/replay.log)・[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/ea069e8e35641674b10cce12811c84f061730d64/game/p2)の[再取得](evidence/allocation57/retrieval.log)。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ea069e8e35641674b10cce12811c84f061730d64/game/p2/dist/LIVS-P2.57b-Win64.zip) | 48,321,819 | `c49e948f697d5e7f19166018591792b522f0d205f2248bc0a05bf560b2094ee2` |
| [上腕の操作 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ea069e8e35641674b10cce12811c84f061730d64/game/p2/evidence/allocation57/short.mp4) | 2,713,391 | `7d34fa417277e5f57346bf1051518f4f8824dca5fbe0846836df867013783573` |
| [全身と保存復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ea069e8e35641674b10cce12811c84f061730d64/game/p2/evidence/allocation57/P2.57b.mp4) | 4,717,881 | `61f3cda266564360c5f38e3e2412b5b2b8a3548da31cfd5fcf58513576ea4fad` |
| [7条件の把持と層比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ea069e8e35641674b10cce12811c84f061730d64/game/p2/evidence/allocation57/flexor.mp4) | 13,645,234 | `9dc48bcff5b960bfe22bfbc271be2e5a20fdac4adcaa32ff4a44a9eb7da13f89` |

### 以下はP2.56cの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/8e0867af9f3e1e23a5edd73b83668696e5b67d67/game/p2/dist/LIVS-P2.56c-Win64.zip)　[操作動画 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/8e0867af9f3e1e23a5edd73b83668696e5b67d67/game/p2/evidence/humerus56/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Adults.blend)　[資料と再現手順](contraction/humerus.md)

## P2.56c　左上腕筋の両端を比較

**G → 4** で上腕の比較を開き、**3** で上腕骨側と尺骨側を切り替える。青が深頭、橙が浅頭、黄色が骨に合わせた面。**M** で収縮補正、**L** で内部層を切り替える。**K** で運び、**G** で離す。

| 上腕骨側の起始 | 尺骨側の停止 | 軽量版での運搬 |
|---|---|---|
| ![M起始](evidence/humerus56/M0-0-muscle.jpg) | ![M停止](evidence/humerus56/M0-0-carry.jpg) | ![M軽量](evidence/humerus56/M1-0-carry.jpg) |
| ![F起始](evidence/humerus56/F0-0-muscle.jpg) | ![F停止](evidence/humerus56/F0-0-carry.jpg) | ![F軽量](evidence/humerus56/F1-0-carry.jpg) |

[上腕骨側の起始](contraction/humerus.md)を肩から約54%と60%へ移した。[2,948標本](evidence/humerus56/grid.csv)で最も遠い付着頂点から上腕骨表面までの距離は6.42 mmから0.00028 mmに縮まった。数値はモデル上の固定精度を表す。

**筋量は未達。** 起始の移動で[安静時の上腕筋の体積](evidence/humerus56/balance.csv)は前版の約半分になった。中立体型では二頭筋の約7%しかない。[二頭筋との境界を動かす試算](evidence/humerus56/share.csv)は未実装。右上腕筋も旧形状のまま。

[ビルド入力](https://github.com/mereep11001zzz-sketch/livs/tree/da61f639a2e911a8326c8745ead43fee853ff5e8/game/p2)をGodot 4.5.1 stableで書き出し、[12点の再生成](evidence/humerus56/rebuild.log)と[Win64の全ファイル](dist/LIVS-P2.56c-Win64.json)を照合。[実機検算](evidence/humerus56/audit.log)、[両端の計測](evidence/humerus56/patch.csv)、[男女各1フレームの頂点からの再計算](evidence/humerus56/replay.log)、[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/8e0867af9f3e1e23a5edd73b83668696e5b67d67/game/p2)の[再取得結果](evidence/humerus56/retrieval.log)を保存。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/8e0867af9f3e1e23a5edd73b83668696e5b67d67/game/p2/dist/LIVS-P2.56c-Win64.zip) | 48,262,277 | `115cf9c15728caf3768b899a667536d0f84e8a3656614ebfa3eeaeb405209feb` |
| [上腕の操作 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/8e0867af9f3e1e23a5edd73b83668696e5b67d67/game/p2/evidence/humerus56/short.mp4) | 2,647,345 | `970709c646c0d1a3db8209307b41aacdc1840c6af05a74b5b8a2618a2c4a87a9` |
| [全身と保存復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/8e0867af9f3e1e23a5edd73b83668696e5b67d67/game/p2/evidence/humerus56/P2.56c.mp4) | 4,706,547 | `1b7bb751c441a13e604be36643a5961c733e05b9fe08b92b947f85be6fea3c30` |
| [7条件の把持と層比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/8e0867af9f3e1e23a5edd73b83668696e5b67d67/game/p2/evidence/humerus56/flexor.mp4) | 13,235,297 | `db8534064652229d714acf53dde31b12b397c4aed7c4d1ca6d77ac5669de6477` |

### 以下はP2.55dの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/a1865b4f7c51b92193544875a134133aadf622b4/game/p2/dist/LIVS-P2.55d-Win64.zip)　[操作動画 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/a1865b4f7c51b92193544875a134133aadf622b4/game/p2/evidence/heads55/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Adults.blend)　[資料と再現手順](contraction/heads.md)

## P2.55d　左上腕筋を二つに分けて尺骨へ固定

**G → 4** で左肘を拡大する。左上の青は深頭、橙は浅頭。黄色は尺骨に固定した面で、右の断面図の下には浅頭の伸び縮みを表示する。**M** で収縮補正の有無、**L** で内部層を比較。**K** で運び、**G** で解放する。

| 収縮補正なし | 筋層と付着面 | 軽量版で運搬 |
|---|---|---|
| ![M対照](evidence/heads55/M0-0-control.jpg) | ![M筋層](evidence/heads55/M0-0-muscle.jpg) | ![M軽量版](evidence/heads55/M1-0-carry.jpg) |
| ![F対照](evidence/heads55/F0-0-control.jpg) | ![F筋層](evidence/heads55/F0-0-muscle.jpg) | ![F軽量版](evidence/heads55/F1-0-carry.jpg) |

[浅頭・深頭の判定と失敗例](contraction/heads.md)を記録した。前版の単一の端面を二つの閉じた形状に作り直した。[2,948標本](evidence/heads55/grid.csv)で、停止面の頂点が尺骨の指定位置からずれた量は最大0.00048 mm。肘側は簡略化した尺骨への固定で、鉤状突起・尺骨粗面を彫り分けていない。反対の[上腕骨側](evidence/heads55/origins.csv)には最大6.42 mmの隙間がある。右上腕筋は従来のまま。

[ビルド入力](https://github.com/mereep11001zzz-sketch/livs/tree/2ae129d319a9a031c06a1bba7ccfee0e8288f59d/game/p2)をGodot 4.5.1 stableで書き出し、[12点の再生成](evidence/heads55/rebuild.log)と[Win64の全ファイル](dist/LIVS-P2.55d-Win64.json)を照合。[実機の記録](evidence/heads55/audit.log)、[停止面の計測](evidence/heads55/patch.csv)、[実頂点からの再計算](evidence/heads55/replay.log)と[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/a1865b4f7c51b92193544875a134133aadf622b4/game/p2)の[再取得結果](evidence/heads55/retrieval.log)を保存した。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/a1865b4f7c51b92193544875a134133aadf622b4/game/p2/dist/LIVS-P2.55d-Win64.zip) | 48,255,966 | `c006116b28fe5b1b120637ce5b801e9170f91fc5f009e28683c6b4f42905ab2b` |
| [上腕の操作 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/a1865b4f7c51b92193544875a134133aadf622b4/game/p2/evidence/heads55/short.mp4) | 2,674,822 | `652fe4141ef50db61e7fea1378bb75c8c4c95354935a5fa97bdaea8b166681e6` |
| [全身と保存復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/a1865b4f7c51b92193544875a134133aadf622b4/game/p2/evidence/heads55/P2.55d.mp4) | 4,706,316 | `fc4364107b4ef1bbd5ceec33d0c3d2a8ee46394fa658f4c00cf9e43695ae87cc` |
| [7条件の把持と層比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/a1865b4f7c51b92193544875a134133aadf622b4/game/p2/evidence/heads55/flexor.mp4) | 13,343,935 | `39794081c61c5bd80640b9224cae4d8c297c32c37311ec2eb6f5bc0c9260d83e` |

### 以下はP2.54bの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/bd66bf077bc867b9db8e9dfa45b8f24b2de40236/game/p2/dist/LIVS-P2.54b-Win64.zip)　[操作動画 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/bd66bf077bc867b9db8e9dfa45b8f24b2de40236/game/p2/evidence/load54/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Adults.blend)　[資料と再現手順](contraction/loadpath.md)

## P2.54b　上腕筋の伸び縮み

**G** で手を伸ばし、**4** で左上腕の比較を開く。**M** で収縮補正を切り替え、**L** で骨・筋・支持・皮膚を確認する。**K** で運び、**G** で離す。右側の断面図の下に上腕筋の14区間を追加した。左から肩側、右端が尺骨側。安静時より短い区間を緑、長い区間を橙で示す。

| 同じ姿勢で補正なし | 骨と筋の位置 | 運搬中の皮膚と断面 |
|---|---|---|
| ![M対照](evidence/load54/M0-0-control.jpg) | ![M筋層](evidence/load54/M0-0-muscle.jpg) | ![M運搬](evidence/load54/M0-0-carry.jpg) |
| ![F対照](evidence/load54/F0-0-control.jpg) | ![F筋層](evidence/load54/F0-0-muscle.jpg) | ![F運搬](evidence/load54/F0-0-carry.jpg) |

**Windowsの同じ入力で比較。** [旧版](evidence/load54/old.csv)と[新版](evidence/load54/new.csv)の収縮補正が有効な標本で、区間の最大伸長が23.12%から2.81%、最大短縮が40.42%から19.87%になった。2,740フレームで姿勢と把持を照合し、[736件の頂点計測](evidence/load54/geometry.csv)と画面用の10,304個の長さを突き合わせた。誤差は最大0.000331 mm。生体の筋線維長とは区別する。

[11条件の経路試験](contraction/loadpath.md)では交差の再発はなかった。最終姿勢の体積差は最大2.74%残る。末端の一部は[尺骨から3 mm以上離れる](evidence/load54/cap.csv)。浅頭・深頭の付着面は未達。断面用の拡大表示では指先が画面端に出るため、把持の確認には手元の視点を使う。

[原本とビルド入力](https://github.com/mereep11001zzz-sketch/livs/tree/491b5341d6c9fe03c833623c53ccd43d0bf1eed5/game/p2)をGodot 4.5.1 stableで書き出し、[12点の再生成](evidence/load54/rebuild.log)、[D側の更新・4プロセスの実機試験](evidence/load54/audit.log)、[固定した成果物](https://github.com/mereep11001zzz-sketch/livs/tree/bd66bf077bc867b9db8e9dfa45b8f24b2de40236/game/p2)の[再取得](evidence/load54/retrieval.log)を記録。[全5ファイルの照合表](dist/LIVS-P2.54b-Win64.json)。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/bd66bf077bc867b9db8e9dfa45b8f24b2de40236/game/p2/dist/LIVS-P2.54b-Win64.zip) | 48,218,464 | `08874dd773edbf73942d82fc03cf20692268ba4119c8518e858a1ccaa792de15` |
| [上腕の操作 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/bd66bf077bc867b9db8e9dfa45b8f24b2de40236/game/p2/evidence/load54/short.mp4) | 2,590,167 | `d5a26a6ac80377906884ad0fbfa6a3201532c795cf54c7a6d0341eebfd2b3498` |
| [全身と保存復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/bd66bf077bc867b9db8e9dfa45b8f24b2de40236/game/p2/evidence/load54/P2.54b.mp4) | 4,705,336 | `f131ef0006a2294be21341621037dd31fb1410e4a77673fe90fe69c92529904a` |
| [7条件の把持と層比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/bd66bf077bc867b9db8e9dfa45b8f24b2de40236/game/p2/evidence/load54/flexor.mp4) | 12,936,973 | `17e568e163a0bb286f799202f1deb7e9f7aa0b8df61d2a124e58951f651f3b09` |

### 以下はP2.53hの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/583fdeb0f6a3372f9e59aff3bcd7847de5d01250/game/p2/dist/LIVS-P2.53h-Win64.zip)　[操作動画 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/583fdeb0f6a3372f9e59aff3bcd7847de5d01250/game/p2/evidence/insertion53/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Adults.blend)　[資料と再現手順](contraction/README.md)

## P2.53h　肘を曲げたときの上腕筋と尺骨

**G** で固定小物へ手を伸ばし、**4** で左上腕を拡大。**M** で補正なしと比較し、**L** で骨・筋・支持・皮膚を切り替える。**K** で運搬し、**G** で解放する。右の断面は肩から肘へ53%の位置。青は補正なし、緑は現在の外皮。

| 左上腕の比較 | 筋腹と骨 | 運搬中の外皮 |
|---|---|---|
| ![男性の補正なし](evidence/insertion53/M0-0-control.jpg) | ![男性の筋](evidence/insertion53/M0-0-muscle.jpg) | ![男性の皮膚](evidence/insertion53/M0-0-carry.jpg) |
| ![女性の補正なし](evidence/insertion53/F0-0-control.jpg) | ![女性の筋](evidence/insertion53/F0-0-muscle.jpg) | ![女性の皮膚](evidence/insertion53/F0-0-carry.jpg) |

**前版で骨を横切った解放時の筋端を修正。** [実機の同一入力2,740枚](evidence/insertion53/paired.log)で、手首、接触、小物、支点を維持した。解放時の標準669と軽量1354の各フレームで上腕骨との交差は6組から0組へ。下は669の実頂点で旧交差点と両版の筋端中心を通る同じ平面を切った図。筋端は赤、上腕骨は黄、尺骨は青。白点は末端の中心。面外の部分は表示されない。両側に同じ新版の骨を表示し、旧版と共通の上腕骨は頂点の一致を確認した。

![解放時の左肘の断面。左がP2.53d、右がP2.53h](evidence/insertion53/section.png)

[実行中の736件](evidence/insertion53/geometry.csv)で上腕筋と上腕骨・尺骨・橈骨の交差は0。筋端の16点から尺骨までの最短距離は男性0.370〜0.408 mm、女性0.370〜0.389 mm。上腕筋の二つの頭と付着面を作り分けておらず、遠位の伸びが最大約19%残る。P2は未達。

[編集・ビルド入力](https://github.com/mereep11001zzz-sketch/livs/tree/95d65baaae5ad2b2068ff41055422fb88575e92b/game/p2)からGodot 4.5.1 stableで書き出し。[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/583fdeb0f6a3372f9e59aff3bcd7847de5d01250/game/p2)の[全ファイルのハッシュ](dist/LIVS-P2.53h-Win64.json)、[Windowsでの4回の起動・更新・保存復元](evidence/insertion53/audit.log)、[再取得](evidence/insertion53/retrieval.log)を記録。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/583fdeb0f6a3372f9e59aff3bcd7847de5d01250/game/p2/dist/LIVS-P2.53h-Win64.zip) | 48,213,314 | `a83c61eb545c4dfe0e08874514315b4956f6c7c59815e7008e6959dcd17af22f` |
| [上腕の操作 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/583fdeb0f6a3372f9e59aff3bcd7847de5d01250/game/p2/evidence/insertion53/short.mp4) | 2,539,028 | `642cb011f394de1e1cbd078b2f619f44b9c451a518898804bcceba650159fc17` |
| [全身と保存復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/583fdeb0f6a3372f9e59aff3bcd7847de5d01250/game/p2/evidence/insertion53/P2.53h.mp4) | 4,705,308 | `23adbfb96fe13117daca295ed389ee609b8b62daf857d81ac6312e046215138a` |
| [7条件の把持と層比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/583fdeb0f6a3372f9e59aff3bcd7847de5d01250/game/p2/evidence/insertion53/flexor.mp4) | 12,647,576 | `da76967e9bab26d13859db8ff6499d18eb2247fd1b3266f7334f296f03207351` |

### 以下はP2.53dの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9d249d70602d31416743160e0f713ab705d87d26/game/p2/dist/LIVS-P2.53d-Win64.zip)　[操作動画 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9d249d70602d31416743160e0f713ab705d87d26/game/p2/evidence/belly53/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Adults.blend)　[資料と再現手順](contraction/README.md)

## P2.53d　把持中の上腕と断面

**G** で固定小物へ手を伸ばし、**4** で左上腕を拡大する。**M** で同じ骨姿勢のまま補正を比較、**L** で層を切り替え、**N** で標準と軽量を比較。**K** で運搬、**G** で解放。断面は肩から肘の53%の位置。上が前方。青が補正なしの皮膚、緑が表示中の皮膚。

| 補正なし | 筋肉と骨 | 補正あり |
|---|---|---|
| ![Mの補正なし](evidence/belly53/M0-0-control.jpg) | ![Mの筋](evidence/belly53/M0-0-muscle.jpg) | ![Mの皮膚](evidence/belly53/M0-0-skin.jpg) |
| ![Fの補正なし](evidence/belly53/F0-0-control.jpg) | ![Fの筋](evidence/belly53/F0-0-muscle.jpg) | ![Fの皮膚](evidence/belly53/F0-0-skin.jpg) |

[実装](https://github.com/mereep11001zzz-sketch/livs/tree/634772b6ac89dde6a6bd6b617b6b675b8541962f/game/p2)から[Win64版と証拠](https://github.com/mereep11001zzz-sketch/livs/tree/9d249d70602d31416743160e0f713ab705d87d26/game/p2)を固定。[実機の28系列](evidence/belly53/audit.log)で運搬時に上腕前側が標準M 3.69 mm、F 1.91 mm移動した。変更した筋群と全皮膚、支持層との交差は測定736件で0。**上腕筋と上腕骨に2件の交差が残る**。上腕筋の付着と肘側の伸びも未達。[再取得](evidence/belly53/retrieval.log)と[同梱ファイルのハッシュ](dist/LIVS-P2.53d-Win64.json)。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9d249d70602d31416743160e0f713ab705d87d26/game/p2/dist/LIVS-P2.53d-Win64.zip) | 48,211,677 | `5493e76f47f25b4fff121b381d9547d86159ccc45035c0a12c6deab9ced3f92c` |
| [上腕の操作 19.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9d249d70602d31416743160e0f713ab705d87d26/game/p2/evidence/belly53/short.mp4) | 2,538,373 | `a4f910b8bc64ecdb923beb156638590ee26ac1af5d809ea2bb499e55f9e8ef5c` |
| [全身と保存復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9d249d70602d31416743160e0f713ab705d87d26/game/p2/evidence/belly53/P2.53d.mp4) | 4,707,263 | `f49d82005287eddb91ea2e6e452cb3fa2869455df090e078fefe77e37a2dfb96` |
| [7条件の把持と層比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9d249d70602d31416743160e0f713ab705d87d26/game/p2/evidence/belly53/flexor.mp4) | 12,654,474 | `c552576c1a41a07abe2625dfb7a904bdb25e31f3fb60ff03f60773d431e5a5b1` |

### 以下はP2.52dの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/cdc07c47692104d563afdde760db720397235d51/game/p2/dist/LIVS-P2.52d-Win64.zip)　[操作動画 9.6秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/cdc07c47692104d563afdde760db720397235d51/game/p2/evidence/lower52/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Hair.blend)　[資料と再現手順](lower/README.md)

## P2.52d　長髪と肩の間隔

| 前回 P2.51d | P2.52d 標準 | P2.52d 軽量 |
|---|---|---|
| ![旧版の耳下](evidence/temple51/shape-2-0-1.56.jpg) | ![新版の耳下](evidence/lower52/shape-2-0-1.56.jpg) | ![軽量版の耳下](evidence/lower52/shape-2-1-1.56.jpg) |
| ![旧版の肩挙上](evidence/temple51/drape-0-1-19.jpg) | ![短い首と肩挙上](evidence/lower52/drape-0-1-19.jpg) | ![軽量時の短い首と肩挙上](evidence/lower52/drape-1-1-19.jpg) |

**耳下で長髪の束の間隔が縮小。** 対象は男女各104本の後半8点。頭部形状とカール・短髪・人体のデータは維持。[横顔の同じ範囲](evidence/lower52/side.csv)で前後の束の間隔は標準M 142→118 px、F 89→72 px、軽量M 140→89 px、F 87→62 px。肌の影を含みうる画素指標のため、[毛先から変形後の皮膚までの距離](evidence/lower52/tips.csv)も計測した。最も開いた行は標準M 156 px、F 106 pxで変わらず、[正面の毛先を含む近遠の一致度](evidence/lower52/paired.csv)もM 89.92→89.70%、F 89.71→89.35%と低下した。肩から浮く束、髪の写実感と軽量時の輪郭は未達。

[原本と実装](https://github.com/mereep11001zzz-sketch/livs/tree/b6af17c0bf451006ce5495de572753f5ba545408/game/p2)を Godot 4.5.1 で書き出し、[試験版と証拠](https://github.com/mereep11001zzz-sketch/livs/tree/cdc07c47692104d563afdde760db720397235d51/game/p2)を固定。P2.51dから専用D試験先を5ファイル一式で交換。[同じリンクからの自動試遊](evidence/lower52/audit.log)と[別の作業場所からの再取得](evidence/lower52/retrieval.log)を記録。本人の試遊は未検証。[同梱各ファイルと原本のSHA-256](dist/LIVS-P2.52d-Win64.json)も参照。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/cdc07c47692104d563afdde760db720397235d51/game/p2/dist/LIVS-P2.52d-Win64.zip) | 48,159,231 | `c2afb7575e7c161544d975c3b0c3b45577f67b3316099e6b53bb42ac6bc7d2b1` |
| [長髪とカール 9.6秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/cdc07c47692104d563afdde760db720397235d51/game/p2/evidence/lower52/short.mp4) | 4,494,906 | `54dff5bf8ab5242e9b570e48d888485c3a3355090e6722a3f528f70e31ab7344` |
| [全身と保存・復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/cdc07c47692104d563afdde760db720397235d51/game/p2/evidence/lower52/P2.52d.mp4) | 4,701,981 | `c379f696133f13f3324b20ec655ef6262defc725ef3bbb27359a05d97cc2ba3e` |
| [髪の比較と動作](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/cdc07c47692104d563afdde760db720397235d51/game/p2/evidence/lower52/groom.mp4) | 22,605,969 | `6388ef50b4a4172eac03768bd347b3bb6c7f405e01a2f733098f8cc89734159c` |
| [長髪と肩の動作](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/cdc07c47692104d563afdde760db720397235d51/game/p2/evidence/lower52/drape.mp4) | 8,876,583 | `30816092cdc54af5205240c4e261c48124d39ce7b9a94fe8740aa82bc17fb6c4` |

### 以下はP2.51dの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2/dist/LIVS-P2.51d-Win64.zip)　[操作動画 9.6秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2/evidence/temple51/short.mp4)　[試遊とキー](#試遊)　[判定](#判定)　[編集原本](master/Hair.blend)　[資料と再現手順](temple/README.md)

## P2.51d　耳から肩にかかる髪

| P2.50f | P2.51d 標準 | P2.51d 軽量 |
|---|---|---|
| ![以前の長髪](evidence/cranial50/shape-2-0-1.56.jpg) | ![現在の長髪](evidence/temple51/shape-2-0-1.56.jpg) | ![軽量の長髪](evidence/temple51/shape-2-1-1.56.jpg) |
| ![以前のカール](evidence/cranial50/shape-3-0-1.56.jpg) | ![現在のカール](evidence/temple51/shape-3-0-1.56.jpg) | ![軽量のカール](evidence/temple51/shape-3-1-1.56.jpg) |
| ![以前の頭頂](evidence/cranial50/crown-2-0.jpg) | ![頭頂](evidence/temple51/crown-2-0.jpg) | ![軽量の頭頂](evidence/temple51/crown-2-1.jpg) |

**耳の高さで束がつながった。長髪の下側には隙間が残る。** [固定範囲の暗い暖色の割合](evidence/temple51/mask.csv)は耳の高さで両髪型・男女・近遠とも97%以上。耳より下では[前後の束の間隔](evidence/temple51/side.csv)が長髪の標準でM 138→142 px、F 83→89 pxと悪化。カールはM 224→172 px、F 172→129 px。影を含む画面上の指標。生え際・つむじ・毛先の密度と自然さも未達。

[原本と実装](https://github.com/mereep11001zzz-sketch/livs/tree/fdc22826a3e32940af42871a61f3c67a0cc2c24c/game/p2)からGodot 4.5.1で書き出し、[試験版と証拠](https://github.com/mereep11001zzz-sketch/livs/tree/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2)を固定。P2.50fから専用D試験先を全件交換し、同じショートカットで[5回の自動試遊](evidence/temple51/audit.log)。本人の試遊は未検証。[再取得結果](evidence/temple51/retrieval.log)と[全5ファイルのハッシュ](dist/LIVS-P2.51d-Win64.json)。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2/dist/LIVS-P2.51d-Win64.zip) | 48,158,833 | `ea26e9f2e76a3abe302991250692684ca132253de409096734285b46574acd43` |
| [側頭部の操作 9.6秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2/evidence/temple51/short.mp4) | 4,394,245 | `a19eda42c317a97d031cd73af0a71a0ecaeda735c8273a41e8702f1828c1d766` |
| [全身と保存・復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2/evidence/temple51/P2.51d.mp4) | 4,596,291 | `597ceda1b06ef05690836a9f7f3cb7cdcb4ac9ab2096b2539d1296b2a66e309a` |
| [髪の比較と動作](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2/evidence/temple51/groom.mp4) | 22,239,782 | `5b073f5eeb90debcc093558df541c7989c6a934bf46195aa5925e8dd0d8813a2` |
| [長髪と肩の動作](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/933cc708bafa0b14e6ae66d8afb7be35e68b9ac3/game/p2/evidence/temple51/drape.mp4) | 8,342,276 | `1ebb203c6bafba9879f1ef9866c68f56126d5c5b01a686c2cf70825859730257` |

### 以下はP2.50fの記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/dist/LIVS-P2.50f-Win64.zip)　[頭頸部の操作 12.8秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/skull.mp4)　[全身と保存復元](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/P2.50f.mp4)　[キー一覧](#試遊)　[判定](#判定)　[編集原本](master/Adults.blend)　[資料と再現手順](cranial/README.md)

## P2.50f　頭蓋と首のつながり

**Home** で頭頸部を開き、**M** で後頭顆と環椎を拡大。**T** または右ドラッグで視点を変え、**Q** で首振り、**J** で開口、**B** で瞬き。**L** で骨と皮膚、**N** で標準と軽量を切り替える。もう一度 **Home** で通常画面に戻る。

| 旧版の側面 | 新版の側面 | 後頭部と環椎 |
|---|---|---|
| ![旧版の首の隙間](axial/profile.jpg) | ![新版の頭蓋と首](evidence/cranial50/skull-side.jpg) | ![左右の接合面](evidence/cranial50/skull-atlas.jpg) |
| 通常 | 瞬き | 閉眼と開口 |
| ![安静](evidence/cranial50/face-face-0-0-rest.jpg) | ![閉眼](evidence/cranial50/face-face-0-0-blink.jpg) | ![複合表情](evidence/cranial50/face-face-0-0-both.jpg) |

P2.49bの環椎から頭蓋までの空白はM 58.79 mm、F 69.81 mm。今回は後頭顆と環椎の左右に向かい合う面を作り、[Win64の386件](evidence/cranial50/contact.csv)で両側の間隔を約0.85 mmに保った。目標は試作の接合を検査するための値。旧版と新版で測定対象の面が異なる。胸郭・頸椎・頭蓋などの骨と皮膚の交差は[同じ310件](evidence/cranial50/axial.csv)で0。[口腔・眼球の1,056条件](cranial/oral.csv)に続き、[実機の866コマ](evidence/cranial50/face.log)で瞬き、開口、複合、復帰を確認した。歯槽や関節の厚み、顔の自然さは引き続き未達。

### 髪の残る問題

| 長髪の頭頂 | 首振り中の横顔 | カールの頭頂 |
|---|---|---|
| ![長髪の分かれ目](evidence/cranial50/crown-2-0.jpg) | ![長髪の開き](evidence/cranial50/drape-0-0-19.jpg) | ![カールの左右の開き](evidence/cranial50/crown-3-0.jpg) |
| 長髪・標準 | 長髪・軽量 | 軽量の側面 |
| ![標準](evidence/cranial50/fall-2-0.jpg) | ![軽量](evidence/cranial50/fall-2-1.jpg) | ![軽量側面](evidence/cranial50/shape-2-1-1.56.jpg) |

根元を簡略化後の頭皮にも固定し直した。[長髪の2,304件](evidence/cranial50/drape.csv)で固定区間以外の毛幹と下地の皮膚交差は0。ただし前後の束が大きく分かれ、肩へ自然につながらない。[側面の測定](evidence/cranial50/side.csv)と[近遠の暖色領域](evidence/cranial50/paired.csv)を次回の対照にする。見た目・軽量化は未達。

### 取得と照合

[今回の開始点](https://github.com/mereep11001zzz-sketch/livs/tree/0617db2339ec51fcacba25e422d2af6f413976e7/game/p2) → [舌の交差が残った初回](https://github.com/mereep11001zzz-sketch/livs/tree/f6235106ef1443cba9f410bb6ac5cb0929677f92/game/p2) → [検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/c24c0e5eaf5622064be1fcf436f1397b0107ee79/game/p2) `c24c0e5eaf5622064be1fcf436f1397b0107ee79` → [試遊版と実機証拠](https://github.com/mereep11001zzz-sketch/livs/tree/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2) `82e8abb16f2dfe9cef7cd4f73ac1b7de12150638`。[ファイル表](dist/LIVS-P2.50f-Win64.json)・[再生成](evidence/cranial50/rebuild.log)・[監査](evidence/cranial50/audit.log)・[再取得](evidence/cranial50/retrieval.log)・[資料台帳](PROTOCOL.md)。動画は試験入力を使ったWindows実描画。本人の試遊は未検証。

| 固定版 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/dist/LIVS-P2.50f-Win64.zip) | 48,162,344 | `18bde1b65725211ec90de50e58495e1dcb9cb3a14f51539863e5c1eace47d198` |
| [頭頸部 12.8秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/skull.mp4) | 1,148,931 | `e475eea01a54f07f5eb9817c3529d34ede1db157adc8f38b6b757d3c7a2d6d15` |
| [全身・保存復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/P2.50f.mp4) | 4,699,093 | `0687d77abeb11f09d0c7f37a3aef85ef0dbf015f3fc999e96c7ca56ba3f8035a` |
| [まぶたと口 28.9秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/face.mp4) | 2,336,675 | `13aa6f88ab2f123a758d04c7ec383b6d5109fae8f66cf6fb81e8b01c5d5692ff` |
| [股関節 40.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/thigh.mp4) | 4,168,701 | `3bfb84af3890be460a6b3182cc8ae67430d26a926e11b83d01dd1ae47fca9e89` |
| [長髪と複合動作 38.4秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/drape.mp4) | 7,700,939 | `e4880db3302cf93a89f139e3faaa8244eaab3bda6b8e9781c1e8f9c1ada78eea` |
| [髪型・透過・追従 68.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/82e8abb16f2dfe9cef7cd4f73ac1b7de12150638/game/p2/evidence/cranial50/groom.mp4) | 23,782,217 | `d275f879c2d3f7b9d4394a4134367537c0ed469b226a16b2dc612c8948f0093d` |

### 旧版の記録

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/00c7abe4cc4d88bf5f7734ef80ecbc24ff2bbd78/game/p2/dist/LIVS-P2.48a-Win64.zip)　[股関節の屈曲と歩行 40.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/00c7abe4cc4d88bf5f7734ef80ecbc24ff2bbd78/game/p2/evidence/hip48a/thigh.mp4)　[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/00c7abe4cc4d88bf5f7734ef80ecbc24ff2bbd78/game/p2/evidence/hip48a/P2.48a.mp4)　[キー一覧](#試遊)　[資料台帳](PROTOCOL.md)　[実機試験](hip/README.md)　[再取得](evidence/hip48a/retrieval.log)

## P2.49b　修正前の原本候補

[編集できる骨格2体](axial/Axial.blend)と[同じカメラでの比較・再現手順](axial/README.md)。Godotのソース実行で脊柱・胸郭・肩甲骨と外皮が交差した条件は[212件から0件](axial/audit.log)。一方、[頭蓋と首の空白](axial/profile.jpg)と頭側の交差が残る。P2.50fで頭頸部ごと更新した。

## P2.48a　しゃがんだときの皮膚

通常画面で **9 → L** を押すと、同じ姿勢で股関節の表面を見比べられる。**C** を押したまま **M** で着色と素の表面を切り替える。**N** は標準と軽量、**T** は視点。橙色は面積が小さくなった三角形、青緑は広がった三角形。面積は各面の安静時を100%としている。

| 皮膚 | 面積比 |
|---|---|
| ![標準の皮膚](evidence/hip48a/skin-full-plain.jpg) | ![標準の面積](evidence/hip48a/skin-full-fold.jpg) |
| ![軽量の皮膚](evidence/hip48a/skin-low-plain.jpg) | ![軽量の面積](evidence/hip48a/skin-low-fold.jpg) |

前版の軽量Fで最も潰れた面は安静時の5.83%だった。[屈曲の補正](src/hip_form.py)を作り直し、同じ動作での最小値は67.08%になった。[画面の432件](evidence/hip48a/surface.csv)を頂点から再計算した。[骨盤と皮膚](evidence/hip48a/pelvic.csv)の交差は1,174件で0。**未達**は[体型の境界で残る折れ](hip/controls-patch.csv)と[頭・首・胸郭・脊柱の骨と皮膚の交差](evidence/hip48a/axial.csv)。後者は310件すべてで発生した。

[今回の開始点](https://github.com/mereep11001zzz-sketch/livs/tree/59e908284692cbcb8f65ed6ba15d2cad11b1bae9/game/p2) → [初回の予算超過](hip/initial/run.jsonl) → [改訂ソース](https://github.com/mereep11001zzz-sketch/livs/tree/c1f566ea2a3c91008a3705f46938c7c6eebfed37/game/p2) `c1f566ea2a3c91008a3705f46938c7c6eebfed37` → [実機証拠](https://github.com/mereep11001zzz-sketch/livs/tree/00c7abe4cc4d88bf5f7734ef80ecbc24ff2bbd78/game/p2) `00c7abe4cc4d88bf5f7734ef80ecbc24ff2bbd78`。[編集原本](master/Adults.blend)・[ファイル表](dist/LIVS-P2.48a-Win64.json)・[12点の再生成](evidence/hip48a/rebuild.log)・[実機監査](evidence/hip48a/audit.log)。再生動画は試験用入力によるWindowsの実描画。本人の試遊は未検証。

| 取得物 | バイト | SHA-256 |
|---|---:|---|
| Win64 ZIP | 48,037,817 | `dc64f86b69b2a32081ef1e633f33471f21e47d9370ec18098039c078dae7d3b3` |
| thigh.mp4 | 4,111,696 | `c8d22875350fc7e6eed7be9e00a8a5618da98860ae8f2eea0519091c1deeac88` |
| P2.48a.mp4 | 4,697,558 | `0e388d0663559f01c163e32a93f82e036236e97687e78c2e66efee6c6ad4df27` |

### 前版 P2.47

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/6c385178d5ddd0cfa6d50f6ec749203e40fe7dcc/game/p2/dist/LIVS-P2.47-Win64.zip)　[股関節・大腿と歩行 29.6秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/6c385178d5ddd0cfa6d50f6ec749203e40fe7dcc/game/p2/evidence/pelvis47/thigh.mp4)　[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/6c385178d5ddd0cfa6d50f6ec749203e40fe7dcc/game/p2/evidence/pelvis47/P2.47.mp4)　[キー一覧](#試遊)　[資料台帳](PROTOCOL.md)　[骨盤の測定](pelvis/README.md)　[再取得](evidence/pelvis47/retrieval.log)

## P2.47　骨盤から大腿へのつながり

通常画面で **9** を押すと、同じ姿勢の男女で大腿直筋と内転筋群の付着端を追える。**T** で方向、**8** で左右を切り替える。**C** でしゃがみ、**W** で歩行、**9** で全身に戻る。**6** では大腿の断面と面積を比べられる。

| 正面 | 内側から見た付着端 |
|---|---|
| ![骨盤と左大腿](evidence/pelvis47/hip-front.jpg) | ![内側から見た左大腿](evidence/pelvis47/hip-medial.jpg) |
| 左の屈曲 | 右の屈曲 |
| ![左股関節を曲げた状態](evidence/pelvis47/move-hip-bend.jpg) | ![右股関節を曲げた状態](evidence/pelvis47/hip-right.jpg) |
| 大腿中央の断面 | 骨盤の幅・奥行き・大腿長を変更 |
| ![左大腿の中央](evidence/pelvis47/full-base.jpg) | ![異なる骨格での付着](evidence/pelvis47/hip-edited.jpg) |

前版で骨盤が皮膚と交差したため、左右の腸骨翼と恥骨・坐骨側を組み直した。大腿の5断面を0.5度刻みで測り、筋に当たらない方向は14,400本中694本から0本になった。[Windowsの742件](evidence/pelvis47/pelvic.csv)で測定対象の骨盤と皮膚の交差は0件。骨盤面と付着端の距離は最大0.12009 mm。

**未達**　[軽量版のしゃがみ](evidence/pelvis47/flex-573.jpg)で、Fの股関節前面の三角形が安静時の5.83%まで潰れた。[該当頂点](evidence/pelvis47/witness.log)と[全フレームの対象区間](evidence/pelvis47/folds.csv)を保存。起始・停止の個別化、全身の組織構造、髪の軽量時の密度、本人試遊も残る。

### P2.47の取得と再現

起点 `bb2e74f66a2e0e174a323995937794d650efd16d`、[直前の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/aa5ecf33f797ba2e7f3fd76833bce969936f6c38/game/p2)、[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/0d98d2ac509d989e99dc054daabbb9eef752ebcd/game/p2) `0d98d2ac509d989e99dc054daabbb9eef752ebcd`、[試遊版と証拠](https://github.com/mereep11001zzz-sketch/livs/tree/6c385178d5ddd0cfa6d50f6ec749203e40fe7dcc/game/p2) `6c385178d5ddd0cfa6d50f6ec749203e40fe7dcc`。[原本](master/Adults.blend)・[手順](pelvis/README.md)・[同梱5点と原本のハッシュ](dist/LIVS-P2.47-Win64.json)・[12点の再生成](evidence/pelvis47/rebuild.log)・[実機の監査](evidence/pelvis47/audit.log)。Dの専用試験先に全5点を差し替え、前版と同じ試験リンクを使用。

| ファイル | bytes | SHA-256 |
|---|---:|---|
| Win64 ZIP | 47,677,806 | `587379469c93f4505893ecb7f4f6ade9009b72a981ec8a519074b999e29128e9` |
| 股関節・大腿と歩行 | 2,157,352 | `5498403a886de8de4c8b1fe986fe72dddd5b6a4da9c106bcdddcdf44a33d1dee` |
| 全身・保存・復元 | 4,695,197 | `19bfeb895cc6449d6e14b0f4122b12452109c69042c8e7c4861b3e2f6d234093` |

### 旧版 P2.46

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/c8f130488d1403bea674ebf3062cd29889790135/game/p2/dist/LIVS-P2.46-Win64.zip)　[大腿の断面と歩行 22.6秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/c8f130488d1403bea674ebf3062cd29889790135/game/p2/evidence/thigh46/thigh.mp4)　[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/c8f130488d1403bea674ebf3062cd29889790135/game/p2/evidence/thigh46/P2.46.mp4)　[キー一覧](#試遊)　[資料台帳](PROTOCOL.md)　[断面の検査](thigh/README.md)　[固定版の再取得](evidence/thigh46/retrieval.log)

## P2.46　大腿の断面を比べる

通常画面で **6** を押すと、股関節から膝までの中間で両者を切った断面が開く。**＋** で選択中の四頭筋を増やし、**Tab** で対象を変更する。**← →** で断面の位置、**8** で左右、**N** で標準と軽量を切り替える。もう一度 **6** を押すと全身に戻る。

| 基準 | Mの四頭筋だけ増量 |
|---|---|
| ![左大腿の中央](evidence/thigh46/full-base.jpg) | ![Mのみ変更、Fは同じ](evidence/thigh46/full-only-M.jpg) |
| 脂肪を追加 | 同じ全体量から腹へ配分 |
| ![脂肪量](evidence/thigh46/full-fat.jpg) | ![配分変更](evidence/thigh46/full-transfer.jpg) |

大腿直筋と中間・外側・内側広筋を分け、両端を閉じた支持層を追加。近遠とも選択していない個体と脚の範囲外に四頭筋単独による皮膚の変位はなかった。[断面積720件の検算](evidence/thigh46/areas.csv)で最大差0.000048 cm²。[実行中512件](evidence/thigh46/live.csv)で対象の交差は0件。筋のない方向は左右合計でMが720本中52本、Fが54本に増えた。筋区画間の隙間と股関節側の付着が残る。髪の近遠の差はP2.45の未達を引き継いだ。

### 固定版と再現

起点 `bb2e74f66a2e0e174a323995937794d650efd16d`、[直前の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/d324a24ce2417d4f2e897afeb8752f6f362d1207/game/p2)、[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/52e34c9031b0fbc9cf3b27d6daa1016564692ab2/game/p2) `52e34c9031b0fbc9cf3b27d6daa1016564692ab2`、[証拠と配布物](https://github.com/mereep11001zzz-sketch/livs/tree/c8f130488d1403bea674ebf3062cd29889790135/game/p2) `c8f130488d1403bea674ebf3062cd29889790135`。[編集原本](master/Adults.blend)と[生成・検証手順](thigh/README.md)を参照。Win64の[同梱5点と原本のハッシュ](dist/LIVS-P2.46-Win64.json)、[再生成した12点](evidence/thigh46/rebuild.log)、[Windows自動操作](evidence/thigh46/audit.log)を保存。試験用の同じリンクからP2.45を差し替えてP2.46を起動し、PCの常設先は維持。本人の試遊は未検証。

| 内容 | bytes | SHA-256 |
|---|---:|---|
| Win64 ZIP |47,655,458|`79ee1722c4748b334a122402e802db15192b394443421ffcb391e0a0471006ae`|
| 大腿の断面と歩行 |1,653,927|`b7a933837467b6083cc2ba1cc317502069bdabd2ad3427bc80508ff5eb46838f`|
| 全身・保存・復元 |4,693,255|`7a6edd2fd5681f2cfb852f19e4a2b1b578d7876be9608b85c777bd09056a2854`|

### 旧版 P2.45

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/dist/LIVS-P2.45-Win64.zip)　[長髪と腕上げ 38.4秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/evidence/drape45/drape.mp4)　[3髪型と表情 68秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/evidence/drape45/groom.mp4)　[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/evidence/drape45/P2.45.mp4)　[キー一覧](#試遊)　[資料台帳](PROTOCOL.md)　[長髪の測定と手順](drape/README.md)　[再取得](evidence/drape45/retrieval.log)

## P2.45　長髪と肩の間隔

**F6** で顔を表示し、**Y** で長髪を選ぶ。右ドラッグで横を向き、ホイールで肩と毛先まで引く。**Q** で首振り、**R** で腕上げ、**N** で軽量表示。**8** は顔と頭頂の表示中に艶を切り替える。

|P2.44 横から見た長髪|P2.45 同じ姿勢・同じ光|P2.45 軽量|
|---|---|---|
|![旧の側面](evidence/strip44/tips-2-0-1.56.jpg)|![新版の側面](evidence/drape45/tips-2-0-1.56.jpg)|![新版の軽量側面](evidence/drape45/tips-2-1-1.56.jpg)|

通常版で、頭部支点から150 mm下の前側の束と皮膚の距離の中央値は、Mが87.8 mmから22.4 mm、Fが98.5 mmから33.9 mmに縮まった。[8体型の動作](drape/README.md)を男女・近遠で72フレームずつ測定した。固定区間外の交差は0件。頭を振ると束が前後に分かれ、横に隙間が見える。長髪の毛先を含む正面の暖色領域の近遠の一致度はM 88.9%、F 88.3%に低下。垂れ方と密度は未達。

|安静|首振りと腕上げ|通常の毛先|軽量の毛先|
|---|---|---|---|
|![安静](evidence/drape45/drape-0-0-0.jpg)|![振り向き](evidence/drape45/drape-0-6-28.jpg)|![先端](evidence/drape45/fall-2-0.jpg)|![軽量の先端](evidence/drape45/fall-2-1.jpg)|

### P2.44 の試遊一式

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9df0a747e4ecb6567ac7c16308b2ce87361d3df7/game/p2/dist/LIVS-P2.44-Win64.zip)　[髪と表情 68.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9df0a747e4ecb6567ac7c16308b2ce87361d3df7/game/p2/evidence/strip44/groom.mp4)　[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9df0a747e4ecb6567ac7c16308b2ce87361d3df7/game/p2/evidence/strip44/P2.44.mp4)　[キー一覧](#試遊)　[資料台帳](PROTOCOL.md)　[髪の検証と手順](strips/README.md)　[再取得](evidence/strip44/retrieval.log)

## P2.44　髪を動かしたときの折れ返り（P2.44の記録）

**Y** で髪型、**Tab** で個体を選ぶ。**F6** は顔、**O** は頭頂、**8** は髪の艶。**Q** で頭を振り、もう一度押して毛先が止まるまで見る。**N** で軽量表示、**U** で透過方式を切り替える。

|P2.43 カールの毛先|P2.44 同じ頭部・画角・照明|P2.44 軽量|
|---|---|---|
|![旧](evidence/fibers43/fall-3-0.jpg)|![通常](evidence/strip44/fall-3-0.jpg)|![軽量](evidence/strip44/fall-3-1.jpg)|

[隣り合う面の向き](strips/README.md)を調べ、静止時に90°を超えた箇所が合計844から0になった。近遠の毛先を含む画像の暖色領域は、Fのカールで一致度が92.38%から90.50%に低下した。生え際や耳との位置関係、側面で肩から離れる長髪、遠景の密度を引き続き確認する。

### P2.43 の試遊一式

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5/game/p2/dist/LIVS-P2.43-Win64.zip)　[髪と表情 68.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5/game/p2/evidence/fibers43/groom.mp4)　[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5/game/p2/evidence/fibers43/P2.43.mp4)　[キー一覧](#試遊)　[資料台帳](PROTOCOL.md)　[試験と失敗例](filaments/README.md)　[再取得](evidence/fibers43/retrieval.log)

## P2.43　髪の艶、輪郭、毛先を比べる（P2.43の記録）

**F6** で顔、**O** で頭頂。**Y** で選択した人の髪を替え、**8** で同じ髪の鏡面反射を切り替える。**N** は軽量表示、**Q** は首振り。正面で毛先が見切れたらホイールで引く。以下は同じカメラと照明で撮った実行版。動画の[フレーム番号](evidence/fibers43/groom-stills.json)は0始まり。

|髪型|艶あり|艶なし|通常の毛先|軽量の毛先|
|---|---|---|---|---|
|短髪|![luster 1-0](evidence/fibers43/luster-1-0.jpg)|![matte 1-0](evidence/fibers43/matte-1-0.jpg)|![fall 1-0](evidence/fibers43/fall-1-0.jpg)|![fall 1-1](evidence/fibers43/fall-1-1.jpg)|
|長髪|![luster 2-0](evidence/fibers43/luster-2-0.jpg)|![matte 2-0](evidence/fibers43/matte-2-0.jpg)|![fall 2-0](evidence/fibers43/fall-2-0.jpg)|![fall 2-1](evidence/fibers43/fall-2-1.jpg)|
|カール|![luster 3-0](evidence/fibers43/luster-3-0.jpg)|![matte 3-0](evidence/fibers43/matte-3-0.jpg)|![fall 3-0](evidence/fibers43/fall-3-0.jpg)|![fall 3-1](evidence/fibers43/fall-3-1.jpg)|

頭皮から外へ向かう束の流れを直し、艶の方向を各束の接線で指定した。[通常と軽量の角度](filaments/angles.csv)では、軽量カールの折れ角の95パーセンタイルが67.38°から32.91°に下がった。一方、軽量長髪の最大角は53.49°から56.43°に増えた。生え際のぎざつき、頭頂から見た束の広がり、体型ごとの毛先の密度が残る。髪の写実感は未達。

### P2.42 の試遊一式と専用試験

[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/dist/LIVS-P2.42-Win64.zip)　[親指・把持・運搬 21.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/evidence/axis42/digits.mp4)　[専用前腕 29.9秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/evidence/axis42/extremities.mp4)　[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/evidence/axis42/P2.42.mp4)　[資料台帳](PROTOCOL.md)　[原本・検査手順・失敗例](axis/README.md)　[再取得](evidence/axis42/retrieval.log)

## P2.42　手首と親指を同じ姿勢で比べる（P2.42の記録）

**G** でつまみ、**9** で把持を拡大。**T** で指の腹、側面、反対側を見る。**L** で皮膚と骨、**N** で近遠を切り替える。**K** で運び、**G** で離す。手元の数値は、手首と親指の長軸角度、親指の3関節それぞれの回転量、両側の隙間と接触面積。

| 複合体型 | 指腹 | 横から見た皮膚 | 同じ姿勢の骨 | 軽量版で運搬 |
|---|---|---|---|---|
| M | ![M 指腹](evidence/axis42/digits-M-pads.jpg) | ![M 横](evidence/axis42/digits-M-profile.jpg) | ![M 骨](evidence/axis42/digits-M-skeleton.jpg) | ![M 運搬](evidence/axis42/digits-M-transfer.jpg) |
| F | ![F 指腹](evidence/axis42/digits-F-pads.jpg) | ![F 横](evidence/axis42/digits-F-profile.jpg) | ![F 骨](evidence/axis42/digits-F-skeleton.jpg) | ![F 運搬](evidence/axis42/digits-F-transfer.jpg) |

[実機の保持姿勢](evidence/axis42/angles.csv)で、親指の中手指節関節（MCP）の合成回転をMは84.35度から69.10度、Fは99.43度から72.22度に抑えた。安静時の支点をBlender原本で調整し、既存の指腹の向きと把持判定を再検査した。手首の長軸角度はほぼ同じ。前腕が短く見えたため、通常の把持視点も変更した。

**手の自然さは未達。** Mでは保持時のMCPの軸まわりのねじれが1.72度増えた。物を持たずに手を閉じたときは両者とも親指の付け根の回転が増えている。[調整による差と残る課題](axis/README.md)を参照。

## P2.41　親指と小物の接触（P2.41の記録）

**4** で手を並べ、**H** で開閉。**ピリオド** と **コンマ** で10％ずつ調整し、**L** で骨と皮膚、**Tab** で計測対象、**N** で近遠を切り替える。**4** で戻り、**G** でつまみ、**K** で運び、**G** で離す。

| 開いた手 | 50％ | 100％ | 同じ姿勢の内部 |
|---|---|---|---|
| ![安静](evidence/thumb41/digits-open.jpg) | ![中間](evidence/thumb41/digits-skin-5.jpg) | ![閉じた手](evidence/thumb41/digits-skin-10.jpg) | ![骨](evidence/thumb41/digits-structure-10.jpg) |

| 複合体型 | つまむ | 運ぶ | 離す |
|---|---|---|---|
| F | ![F 到達](evidence/thumb41/digits-F-reach.jpg) | ![F 運搬](evidence/thumb41/digits-F-carry.jpg) | ![F 解放](evidence/thumb41/digits-F-drop.jpg) |
| M | ![M 到達](evidence/thumb41/digits-M-reach.jpg) | ![M 運搬](evidence/thumb41/digits-M-carry.jpg) | ![M 解放](evidence/thumb41/digits-M-drop.jpg) |

**Thumb bend** は親指の中手骨と基節の方向から測る。前版では一定だったこの角度が、開閉で12度変化し、つまむ直前から保持までに4度増える。[実機の延べ724体](evidence/thumb41/live.csv)で対象の骨と皮膚の交差は0。広く薄い掌の追加試験で生じていた[前版の21件](thumb/prior-enclosure.csv)も[同じ条件で0件](thumb/blind-enclosure.csv)になった。

**手の自然さは未達。** Fの保持時にMCPの合成回転は約99度。指の屈曲軸、手首の姿勢、腱としわ、拳の閉じ方には課題がある。実機は自動操作で、本人の試遊は未検証。

## P2.40　膝裏の折れと軽量版の拡大表示（P2.40の記録）

**7** で膝を拡大し、**8** で左右を切り替える。**W** で歩行、**6** で徐行・一時停止・再開。**C** でしゃがみと復帰。**T** で方向、**L** で皮膚・骨・伸展機構、**N** で近景と軽量版を切り替える。

| 同じ姿勢 | P2.39 | P2.40 |
|---|---|---|
| 左膝・近景　378画面 | ![修正前の深い屈曲](evidence/flex39/motion-378.jpg) | ![修正後の深い屈曲](evidence/crease40/motion-378.jpg) |
| 右膝・軽量版　511画面 | ![修正前の軽量版](evidence/flex39/motion-511.jpg) | ![修正後の軽量版](evidence/crease40/motion-511.jpg) |

[同じ623画面の計測](evidence/crease40/area.csv)で、隣接面の法線角が90度を超えた膝は延べ614件から0件に減った。男性の外皮の曲げ方を調整し、前版でこの折れがなかった女性の形状は維持した。拡大表示の端も動いている骨の方向に合わせた。[画像の検査と再現手順](flex/creases.md)を参照。

**手の動きには課題が残る。** [親指の計測](thumb/README.md)で、指腹が小物に接触しても親指の中手骨と基節のなす角度がほとんど変わらないことを確認した。P2.40では手の駆動は変更していない。

## P2.39　歩行中の膝裏と前面を同じ姿勢で比べる（P2.39の記録）

**7** で膝を拡大し、**8** で左右を切り替える。**W** で歩行、**6** で徐行・一時停止・再開。**C** でしゃがみと復帰、コンマとピリオドで10％ずつ曲げ伸ばしする。**T** で横・斜め・正面、**L** で皮膚・骨・伸展機構、**N** で近景・軽量版を切り替えられる。

| 歩行中の左膝 | 右膝 | しゃがみ | 同じ姿勢の腱と靱帯 |
|---|---|---|---|
| ![276画面](evidence/flex39/motion-276.jpg) | ![291画面](evidence/flex39/motion-291.jpg) | ![前後の面積](evidence/flex39/knee-deep-skin.jpg) | ![骨と腱](evidence/flex39/knee-deep-tendon.jpg) |

[前版から残っていた膝裏の縮み](knee/witness.csv)を、左右それぞれの最終角度から補正する。パネルの **Skin area** は同じ体型・解像度の安静時からの面積変化。前面を Front、後面を Back と表示する。男女の全身や他の層は上の画像で比較できる。

[実機の623画面、延べ2,492膝](evidence/flex39/strain.csv)で、辺長比の下位5％点は最低0.767。局所の最短は0.569倍、最長は1.462倍になった。今回の伸縮の目安を通過し、[骨・腱・靱帯と皮膚](evidence/flex39/live.csv)の交差も0。**男性の膝裏はまだ角張って見える。** 隣接する面の最大角度は174.9度から122.1度に改善。深い屈曲、個体差、自然さは継続して検査する。[前版との比較と再現方法](flex/README.md)・[面積と角度の記録](evidence/flex39/area.csv)。

## P2.38a　しゃがむときの膝と膝蓋骨（P2.38aの記録）

**7** で通常の成人M・Fの左膝を拡大。**C** でしゃがみと復帰、**コンマとピリオド** で10％ずつ動かす。**L** で皮膚・骨・伸展機構を同じ姿勢で切り替え、**T** で横・斜め・正面を比較できる。琥珀色が膝蓋骨。**W** で歩行、**6** で徐行・一時停止・再開。**N** で軽量版を比較し、**7** で戻る。

| しゃがみの皮膚 | 同じ姿勢の骨 | 腱・靱帯 | 斜め |
|---|---|---|---|
| ![屈曲時の外皮](evidence/knee38/knee-deep-skin.jpg) | ![膝蓋骨](evidence/knee38/knee-deep-bone.jpg) | ![伸展機構](evidence/knee38/knee-deep-tendon.jpg) | ![斜め](evidence/knee38/knee-oblique-tendon.jpg) |

[旧版](knee/before.csv)で歩行中に皮膚から出ていた膝蓋骨を、下腿から独立して駆動。しゃがみで膝が84.8度曲がると膝蓋骨は56.0度回る。旧版と同じ試験・体型変更・固定後12組の計2,640膝と、[Win64の623画面・延べ2,492膝](evidence/knee38/live.csv)を再計算し、対象の骨・腱・靱帯と外皮の交差は0。足指と足底も[3,344足](evidence/knee38/foot.csv)で再試験。

**歩行中の皮膚変形は未達。** [一度失敗したしゃがみ](knee/trial/0735.jpg)で膝周辺の辺長比の下位5％点を男性0.721から0.863に改善。歩行中は[276](evidence/knee38/motion-276.jpg)・[291](evidence/knee38/motion-291.jpg)・[292](evidence/knee38/motion-292.jpg)画面で同じ目安の0.75以下。該当する[延べ103辺](knee/witness.csv)は膝裏に集中。前側の伸びも残る。[全画面の辺長比](evidence/knee38/strain.csv)・[比較画像、判定範囲と再現方法](knee/README.md)。

## P2.37　足指の動きと蹴り出し（P2.37の記録）

**5** で男女の左足を拡大する。静止中に **← →** で全指または第1〜5趾を選び、**↑** で反らし、**↓** で曲げる。同じキーをもう一度押すと戻る。**W** で歩行し、**6** を押すたびに歩行の速度を通常、4分の1、一時停止の順に切り替える。**L** で層、**T** で視点、**N** で近景と軽量版を切り替える。右の MTP は選択した指の付け根の回転角。全指を選んだ場合は母趾を表示。

| 踵を上げて一時停止 | 同じ姿勢の骨 | 屈筋 | 支持層 |
|---|---|---|---|
| ![皮膚](evidence/toes37/foot-frozen-skin.jpg) | ![骨](evidence/toes37/foot-frozen-bone.jpg) | ![筋腱](evidence/toes37/foot-frozen-flexor.jpg) | ![支持](evidence/toes37/foot-frozen-pad.jpg) |

| 安静 | 足指を上げる | 指節を曲げる | 全身の歩行 |
|---|---|---|---|
| ![安静](evidence/toes37/foot-rest.jpg) | ![背屈](evidence/toes37/foot-lift.jpg) | ![曲げる](evidence/toes37/foot-curl.jpg) | ![全身](evidence/toes37/foot-profile.jpg) |

片足の14関節を動かし、指先と短い屈筋の移動を計測した。[実機の836画面、延べ3,344足](evidence/toes37/live.csv)で、検査した足と足首の内部・外皮の面の交差は0件。踵が上がっている間も前足が接地し、同じ頂点が床から2 mm以内にある間の水平ずれは開始点から最大1.33 mmだった。足指と支持層の動きは位置と角度に基づく。床反力、荷重に応じた連続的な組織変形、足首から膝までの筋腱は未達。[膝蓋骨の代理形状と外皮](evidence/toes37/knee.csv)は安静時にも交差が残る。

## P2.36　足の内側と足裏を見比べる（P2.36の記録）

**5** で通常の成人男女の左足を並べ、**T** で内側・足裏・斜め上を切り替える。**L** で皮膚から骨、短い屈筋、支持層へ進む。**Tab** で相手を選び、**[ ]** と **− ＋** で足幅・甲・指先・指腹・踵などを変える。**N** は外皮の近遠、**C** はしゃがみ、**W** は歩行・停止。右側に左足の踵と前足から床までの距離を表示。もう一度 **5** を押すと通常の操作へ戻る。

| 足裏の皮膚 | 骨 | 短い屈筋 | 支持層 |
|---|---|---|---|
| ![皮膚](evidence/foot36/foot-sole-skin.jpg) | ![足根7・中足5・指節14](evidence/foot36/foot-sole-bones.jpg) | ![短母趾屈筋と短趾屈筋の経路](evidence/foot36/foot-sole-flexors.jpg) | ![踵と前足5か所](evidence/foot36/foot-sole-pads.jpg) |

| 内側からの比較 | 踵・内外のアーチ・前足 | しゃがみ | 同じ姿勢の軽量版 |
|---|---|---|---|
| ![安静](evidence/foot36/foot-medial-skin.jpg) | ![内部](evidence/foot36/foot-medial-pads.jpg) | ![近景](evidence/foot36/foot-near-squat.jpg) | ![軽量](evidence/foot36/foot-far-squat.jpg) |

片足に26個の骨、5本の筋腱の経路、6か所の支持層を作成。[旧版](foot/before.csv)の左足では安静時に骨と皮膚が交差した。修正後は[Windowsの521画面・左右合計2,084足](evidence/foot36/live.csv)で、足の内部と外皮、足の内部と下腿骨、足の外皮の非隣接面の交差は0件。支持中の踵・前足と床の距離は最大1.50 mm。足内部は足首の回転にまとめて追従する。指ごとの屈曲、筋腱の滑走と荷重時の変形は未達。


## P2.35　手を開閉し、皮膚と骨の動きを比べる（P2.35の画像）

**4** で男女の左手を並べ、**H** で開閉する。**ピリオド** で10％ずつ曲げ、**コンマ** で10％ずつ開く。**L** で同じ姿勢のまま骨と皮膚を切り替え、**Tab** で角度を読む相手を選ぶ。**N** で軽量版。**4** でもとの操作へ戻る。

| 開く | 途中 | 曲げる |
|---|---|---|
| ![0％](evidence/digits35/digits-open.jpg) | ![50％](evidence/digits35/digits-skin-5.jpg) | ![100％](evidence/digits35/digits-skin-10.jpg) |

| 途中の骨 | 曲げたときの骨 | 左手で運ぶ |
|---|---|---|
| ![50％](evidence/digits35/digits-structure-5.jpg) | ![100％](evidence/digits35/digits-structure-10.jpg) | ![運搬](evidence/digits35/digits-F-carry.jpg) |

通常形状の片手に手根骨8点、中手骨5本、指節骨14本を配置。人差し指から小指まで指先側の関節を追加し、親指は付け根と次の関節に回転を分けた。[手指の原本・失敗例・検査](digits/README.md)を参照。実機の[延べ724体](evidence/digits35/live.csv)で対象の手の骨同士、骨と皮膚、手の皮膚同士の面の交差は0件。100％は試作の操作量を示す。握り切った拳、親指の自然な角度、手根骨の滑走と筋腱は未達。

## P2.34　小物を離して床まで追う（旧版の記録）

**G** で左手を伸ばし、Hold表示で **K** を押して運び、**G** で離す。手元の寄りから全身に戻り、小物が床に落ちるまでを見られる。腕や肘の拡大を選んだ場合はその視点を維持する。[実機の解放240枚と体格・髪型を変えた投影試験](framing/README.md)では、頭頂と足元の切れを解消した。通常の2体と **X** で切り替える専用前腕を近景・軽量で確認した。

| P2.33 解放後の頭頂の切れ | P2.34 同じ個体と姿勢 | P2.34 近景の男性 |
|---|---|---|
| ![旧版](evidence/limb33/extremities-FX1-release.jpg) | ![軽量版](evidence/frame34/edit-FX1-release.jpg) | ![通常版](evidence/frame34/M0-release.jpg) |

## P2.33　支持足と骨盤の動きを見る

**3** で歩行の計測を開き、**W** で歩き始める。もう一度押すと振り出した足を着き、後ろの足をそろえて止まる。**C** はしゃがみ、**F3** は横、**F5** は斜め、**F8** は足の寄り。選択中の人物の左右の後足・前足の高さ、骨盤の横移動、骨盤と胸郭の回旋を右に表示する。**− ＋** で WeightShift を変え、静止時の姿勢を比べる。**Tab** で相手を変え、**3** で計測を閉じる。

| 両脚支持 | 右脚支持 | 左脚支持 |
|---|---|---|
| ![20](evidence/gait33/both-profile-walk.jpg) | ![27](evidence/gait33/mid-R-profile-walk.jpg) | ![42](evidence/gait33/mid-L-profile-walk.jpg) |
| ![両脚](evidence/gait33/both-oblique-walk.jpg) | ![右脚](evidence/gait33/mid-R-oblique-walk.jpg) | ![左脚](evidence/gait33/mid-L-oblique-walk.jpg) |

| 近景の足 | 軽量版の足 | しゃがみ歩き |
|---|---|---|
| ![近](evidence/gait33/mid-R-mix0-walk.jpg) | ![軽量](evidence/gait33/mid-R-mix1-walk.jpg) | ![低い姿勢](evidence/gait33/mid-R-crouch-walk.jpg) |

[実機の座標](evidence/gait33/live.csv)で、支持開始からの足裏のずれは最大0.16 mm。10項目を変えた男性の近景で、床に近い頂点の連続2枚の移動は[旧版の推定148.42 mm](gait/previous.csv)から実測0.22 mmに減った。足の置き方、歩幅、速度も変更した。[比較条件と失敗例](gait/README.md)を参照。接地時の荷重、蹴り出しと腕の構えの自然さは未達。

## P2.33　右前腕の専用形状で左手を使う

**X** で選択中の人物の右前腕を切り替え、**G** で左手を小物へ伸ばす。保持後に **K** で運び、**G** で離す。[Windows実機の動画・29.7秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/eeb61ebde71bda3ccd026b6f451c78f9ad143057/game/p2/evidence/limb33/limb.mp4)は男女とも近景と軽量版で実行。[検査結果・初期入力の不一致と再試験](limb/README.md)。

| 専用前腕と異なる髪型 | Mの運搬 | Fの運搬 |
|---|---|---|
| ![右前腕](evidence/limb33/initial-reload.jpg) | ![近景](evidence/limb33/extremities-MX0-carry.jpg) | ![軽量](evidence/limb33/extremities-FX1-carry.jpg) |

## P2.32　手足の形を変えて、つかむ・歩く・しゃがむ（旧版の記録）

**1** で手、**2** で足の編集を開く。**[ ]** で項目を選び、**− ＋** で0.25ずつ調整する。**Tab** で編集相手、**N** で近景と軽量版を切り替える。**G** で固定小物へ近づき、Hold表示で **K** を押して運び、**G** で離す。**2** の右下には選択した人物の左足の後足・前足と床の距離を表示。

| 同じ人物・同じカメラ | −1 | 基準 | ＋1 |
|---|---|---|---|
| 指の長さ | ![短](evidence/distal32/edit-Digits-min.jpg) | ![基準](evidence/distal32/edit-Digits-base.jpg) | ![長](evidence/distal32/edit-Digits-max.jpg) |
| 親指の付け根 | ![小](evidence/distal32/edit-Thenar-min.jpg) | ![基準](evidence/distal32/edit-Thenar-base.jpg) | ![大](evidence/distal32/edit-Thenar-max.jpg) |
| かかとの張り | ![小](evidence/distal32/edit-Heel-min.jpg) | ![基準](evidence/distal32/edit-Heel-base.jpg) | ![大](evidence/distal32/edit-Heel-max.jpg) |

| 10項目を同時変更 | しゃがみ | 小物を運ぶ | 解放後 |
|---|---|---|---|
| 近景 | ![接地](evidence/distal32/edit-lod0-squat.jpg) | ![M運搬](evidence/distal32/edit-M0-carry.jpg) | ![解放](evidence/distal32/edit-M0-release.jpg) |
| 軽量 | ![接地](evidence/distal32/edit-lod1-squat.jpg) | ![F運搬](evidence/distal32/edit-F1-carry.jpg) | ![解放](evidence/distal32/edit-F1-release.jpg) |

[検査・修正と再現手順](extremities/README.md)。旧版の軽量男性で最大3.02 mm浮いた後足を修正し、静止としゃがみで左右の後足・前足の高さを最大1.50 mm以内に収めた。[歩行中の滑り](gait/README.md)は男性の近景で最大148.42 mm/フレームと推定され、歩行は未達。荷重は未検証。[実機の手足](evidence/distal32/live.csv)は動画に合わせて延べ1,267体を検査。手・足それぞれの非隣接面の交差、手と小物の0.05 mmより深い貫通は0件。指の関節と手首の自然さには課題がある。旧版の手幅・指長・足幅・足先の数値は、新しい独立項目に適用するため見た目が変わる。

## P2.31　髪型と髪の表現を比べる（旧版の記録）

**F6** で顔、**O** で頭頂。**Y** で選択中の人物に短髪、長髪、カールを順に装着する。**Tab** で相手に切り替え、**Q** で頭を振り、もう一度押して毛先の戻りを見る。**N** は軽量化、**U** は透過方式、**P** は表現の切替。毛先は、顔の寄りからホイールで引いた構図。

**今回の変更**　Fringeは毛束の中心を先に描き、縁だけを透過させる。三角面の順を逆にした時に輝度差12を超える画素は、毛色に近い領域でBlendの平均30.64%から1.01%に減った。視点移動での明るさの変化はBlendのほうが小さい。[4方式の比較と負荷](locks/coverage.md)を参照。下の2行では同じ人物と角度で前髪の流れを比較できる。

| カール | 通常順 | 逆順 |
|---|---|---|
| Blend | ![従来](evidence/coverage31/frames/1333.png) | ![従来逆順](evidence/coverage31/frames/1342.png) |
| Fringe | ![新版](evidence/coverage31/frames/1351.png) | ![新版逆順](evidence/coverage31/frames/1360.png) |

以下の頭頂と毛先は比較用に両方ともCutoutで描画した。

| 頭頂と後ろ姿 | 短髪 | 長髪 | カール |
|---|---|---|---|
| 分け目 | ![短髪](evidence/coverage31/crown-1-0.jpg) | ![長髪](evidence/coverage31/crown-2-0.jpg) | ![カール](evidence/coverage31/crown-3-0.jpg) |
| 毛先を含む背面 | ![短髪](evidence/coverage31/tips-1-0-3.14.jpg) | ![長髪](evidence/coverage31/tips-2-0-3.14.jpg) | ![カール](evidence/coverage31/tips-3-0-3.14.jpg) |
| 軽量版の背面 | ![短髪](evidence/coverage31/tips-1-1-3.14.jpg) | ![長髪](evidence/coverage31/tips-2-1-3.14.jpg) | ![カール](evidence/coverage31/tips-3-1-3.14.jpg) |

| 同じ人物の簡略表現 | 毛流れと反射を表示 | 肩の角度を右欄に移動 |
|---|---|---|
| ![簡略](evidence/coverage31/simplified.jpg) | ![毛流れ](evidence/coverage31/detailed.jpg) | ![肩](evidence/coverage31/shoulder-check.jpg) |

[編集曲線](master/Hair.blend)を束単位で作り、近景720本と遠景314本の帯に変換。カールの折れを減らすため、下に垂れる区間に中間点を入れた。後頭部の[割れ](locks/split.jpg)と、胸郭を広げて首を動かした時の貫通を修正。[頭髪の計測](locks/README.md)は外皮との交差と見た目を分けている。長髪が前へ離れること、短髪のこめかみの段差、カールの先端の硬さ、Blendの描画順依存は残る。

## P2.29　腕を水平まで上げ、肩と脇を調べる（旧版の記録）

**S** で左肩を拡大し、**R** で腕を上げる。**L** で骨・筋・支持・皮膚を切り替え、**M** で測定した辺を表示する。**Tab** で個体、**N** で解像度を切り替える。手を伸ばす時は **G** の後に **S** を押す。Hold 表示後に **K** で運び、**G** で解放する。

| 成人 | 安静 | 90度挙上 | 同じ姿勢の筋 | 小物を運ぶ |
|---|---|---|---|---|
| M | ![男性の肩](evidence/shoulder29/M0-rest.jpg) | ![男性挙上](evidence/shoulder29/M0-skin.jpg) | ![男性の筋](evidence/shoulder29/M0-muscle.jpg) | ![男性運搬](evidence/shoulder29/M0-carry.jpg) |
| F | ![女性の肩](evidence/shoulder29/F0-rest.jpg) | ![女性挙上](evidence/shoulder29/F0-skin.jpg) | ![女性の筋](evidence/shoulder29/F0-muscle.jpg) | ![女性運搬](evidence/shoulder29/F0-carry.jpg) |

[挙上角度](shoulder/elevation.csv)は肩から肘までの向きと鉛直下向きがなす角。男女で異なる安静角を考慮し、左右とも上限を90度に合わせた。脇の辺の長さは安静時を1とし、5〜95パーセンタイルを0.75〜1.50に収めることを試作の目安とした。[初回の12フレームの超過](shoulder/trial26/README.md)を修正し、同じ動作の[実機984フレーム](evidence/shoulder29/audit.log)では全件が目安内。最長の辺の比率は1.91で、肩の凹凸や皮膚の自然さに課題がある。角度表示が顔と重なったため、P2.30で右欄へ移した。

[歩行・挙上・接近・運搬・解放の832条件](shoulder/README.md)で調べた腕の内部層同士と外皮の交差は0。全身の内部構造、体型の境界値や全動作に対する判定は残る。以下の旧版の各章は、その時点の測定値・画像を残したもの。

## P2.25　物を運ぶときの肘（旧版の記録）

**G** で手を伸ばして **F** で左肘を拡大。淡黄は上腕骨、緑は尺骨、赤は橈骨。Hold 表示後に **K** で小物を運び、**L** で筋を重ねる。**F** で皮膚、**E** で指先に戻す。下の各行では小物と手を同じ位置に保ったまま、内部と外側を切り替えた。

| 成人 | 骨 | 筋と骨 | 皮膚 | 手の接触 |
|---|---|---|---|---|
| M | ![Mの骨](evidence/joint25/M0-carry.jpg) | ![Mの筋](evidence/joint25/M0-tendon.jpg) | ![Mの肘](evidence/joint25/M0-skin.jpg) | ![Mの接触](evidence/joint25/M0-grip.jpg) |
| F | ![Fの骨](evidence/joint25/F0-carry.jpg) | ![Fの筋](evidence/joint25/F0-tendon.jpg) | ![Fの肘](evidence/joint25/F0-skin.jpg) | ![Fの接触](evidence/joint25/F0-grip.jpg) |

[前版](joint/before.csv)で上腕骨と橈骨が交差した176件は[同じ486姿勢](joint/after.csv)で0件になった。[実機の628フレーム](evidence/joint25/live.csv)で、近景と軽量の左肘の3本の骨に交差0。上腕骨と橈骨の骨端からの距離標本は0.48〜2.63 mm。軟骨や靱帯は未実装。[動作72件](joint/motion.csv)では筋同士4件、筋と骨20件、筋と支持層38件の交差が残り、P2-03は未達。

## P2.24　上腕と前腕の断面（旧版の記録）

**F** で男女の左腕を同時に切り、**N** で軽量版に切り替える。左から上腕の34%、56%、前腕の45%。上が前、右が外側。水色が皮膚、黄が支持層、赤が筋、白が骨。姿勢にかかわらず安静時の断面を表示する。[Blenderでの編集と組織の範囲](arm/README.md)を参照。

![成人男女の基準体の断面](evidence/arm24/arm-base.jpg)

| 上腕前側 | 上腕後側 | 前腕屈筋側 | 前腕伸筋側 |
|---|---|---|---|
| ![Biceps](evidence/arm24/arm-Biceps4.jpg) | ![Triceps](evidence/arm24/arm-Triceps4.jpg) | ![Flexors](evidence/arm24/arm-Flexors4.jpg) | ![Extensors](evidence/arm24/arm-Extensors4.jpg) |

| 4項目を最大 | 同じ腕に脂肪を追加 | Mの上腕後側だけ減らす |
|---|---|---|
| ![複合](evidence/arm24/arm-combined.jpg) | ![支持層](evidence/arm24/arm-fat.jpg) | ![一人だけ変更](evidence/arm24/arm-isolated.jpg) |

[実機の測定](evidence/arm24/audit.log)では、上腕後側だけを−1から+1に変えると、肩と肘の中点から後ろの皮膚までの距離がMで47.9から71.4 mm、Fで36.3から54.7 mmに変化。脂肪を足した時の筋の頂点、Mだけ編集した時のFの全4層は不変。[静止208件](arm/report.csv)と[動作72件](arm/motion.csv)では追加した腕の組織と皮膚の交差0。動作中の骨と筋、筋と支持層などの交差、筋束間の空隙が残る。

## P2.23　運搬時の肘と指（前版の記録）

**G** で左手を伸ばし、Hold の表示後に **K** で小物を運ぶ。**D** で肘に寄り、**Z** で補正を切り替える。**E** で手元に戻る。BASE は同じ姿勢の補正前、CORRECTED は通常の表示。支点、小物、親指と人差し指の接触位置を固定して比較した。

| 近景 | 補正前 | 補正後 |
|---|---|---|
| M | ![男性の肘・補正前](evidence/elbow23/M0-elbow-base.jpg) | ![男性の肘・補正後](evidence/elbow23/M0-elbow-fit.jpg) |
| F | ![女性の肘・補正前](evidence/elbow23/F0-elbow-base.jpg) | ![女性の肘・補正後](evidence/elbow23/F0-elbow-fit.jpg) |

| 中指以降を伸ばした状態 | 握りに合わせて屈曲 | 軽量版の運搬 |
|---|---|---|
| ![手元・補正前](evidence/elbow23/M0-straight.jpg) | ![手元・補正後](evidence/elbow23/M0-grip.jpg) | ![軽量版の腕](evidence/elbow23/M1-arm.jpg) |

[成人原本](master/Adults.blend)と[専用前腕原本](master/Forearm.blend)には、左肘を曲げたまま編集できる形状キー SculptReach と SculptCarry を追加した。[編集方法と再取り込みの検査](elbow/README.md)を参照。近景Mの運搬終端で、肘の辺長比の95パーセンタイルは1.50から1.25になった。[実機60時点](elbow/real.csv)で外皮の非隣接三角形同士と小物の内部への交差は0件。自然な関節の厚みや左右の手での操作は引き続き検証が必要。

### 腕全体と指先を切り替える

**G** で左手を小物に伸ばし、**E** で肩から手までを見る。**M** で関節と角度を表示し、**K** で運ぶ。表示角は肘から手首、手首から中指の付け根へ向かう2本の線が空間でつくる角度。**E** で手元に戻り、**G** で離す。

| 基準 | 保持 | 運搬 | 手元 |
|---|---|---|---|
| M | ![保持](evidence/elbow23/M0-axis.jpg) | ![運搬](evidence/elbow23/M0-lift.jpg) | ![接触](evidence/elbow23/M0-grip.jpg) |
| F | ![保持](evidence/elbow23/F0-axis.jpg) | ![運搬](evidence/elbow23/F0-lift.jpg) | ![接触](evidence/elbow23/F0-grip.jpg) |

| P2.21の軽量F | 今回の軽量F | 低摩擦で滑る | 腕が届かない |
|---|---|---|---|
| ![P2.21](evidence/measure21/seg-pass-1-1-carry.jpg) | ![P2.23](evidence/elbow23/F1-grip.jpg) | ![低摩擦](evidence/elbow23/F-slip.jpg) | ![到達不足](evidence/elbow23/F-outside.jpg) |

[P2.22の936姿勢](wrist/README.md)と同じ条件で[外皮の交差](elbow/after-skin.csv)と[肘の断面](elbow/sections.csv)を再検査した。表面を平滑にする過程で[肘が細くなった試作](elbow/collapse.csv)は採用していない。

## P2.21　体節と支点を比べる

**M** で肩・肘・手首を金色、股関節・膝・足首を水色で表示する。**[ ]** で変更する項目を選び、**− / ＋** で調整する。**Height** は全高を変える。**Femur** は全高を保って大腿と下腿の配分を変える。**UpperArm** は上腕の長さを変え、前腕と指先を移動する。

| 基準 | 上腕 −1 | 上腕 ＋1 |
|---|---|---|
| ![支点](evidence/measure21/seg-reference.jpg) | ![短い上腕](evidence/measure21/seg-UpperArm-low.jpg) | ![長い上腕](evidence/measure21/seg-UpperArm-high.jpg) |

| 複合体型 | 同じ設定の軽量版 | 腕上げと回旋 |
|---|---|---|
| ![複合](evidence/measure21/seg-athlete.jpg) | ![軽量](evidence/measure21/seg-light.jpg) | ![挙上](evidence/measure21/seg-lift.jpg) |

| Mの保持 | Fの軽量版で運搬 | 届かず運搬を拒否 |
|---|---|---|
| ![保持](evidence/measure21/seg-pass-0-0-hold.jpg) | ![運搬](evidence/measure21/seg-pass-1-1-carry.jpg) | ![到達限界](evidence/measure21/seg-denied-1.jpg) |

[680件の体節測定](measure/after.csv)で全高を保つ条件の差は最大0.061 mm。前腕の回旋と軽量版の変形を修正し、[同じ588姿勢](measure/travel.csv)で外皮の交差がある姿勢は38件から0件になった。[実機の133件](measure/real.csv)のうち共通の床を使う117件で接地を検査。顔・手などを上下に揃えた16件は床の判定から外した。この節の画像は変更前のP2.21のもの。

| P2.20の復元失敗 | P2.21で保存 | P2.21の別プロセス起動 |
|---|---|---|
| ![旧版の初期化](evidence/measure20/restart.jpg) | ![設定を保存](evidence/measure21/seg-saved-segments.jpg) | ![別PIDで復元](evidence/measure21/reload.jpg) |

## P2.19で調べた胸郭、胸筋、乳房の支持と腹部

把持していないときに **D** で胴体に寄り、**Z** で横断と縦断を同時に見る。形態を変更すると、安静時の外皮、骨、筋、支持層を同じ位置で切り直す。薄青は変更前の外皮。もう一度 **Z** で戻る。上腕・腹・大腿の配分は[P2.16の比較](https://github.com/mereep11001zzz-sketch/livs/tree/59c0f46f1230958c03e4c2e18fb8afa7c63d225b/game/p2/volume)も参照。

| 基準 | 胸郭の幅 | 胸筋 | 複合 |
|---|---|---|---|
| ![基準](evidence/thorax19/section.jpg) | ![胸郭](evidence/thorax19/RibWidth-cut.jpg) | ![胸筋](evidence/thorax19/Pectoral-cut.jpg) | ![複合](evidence/thorax19/mixed-cut.jpg) |

| 同じ複合設定・外皮 | 骨 | 筋 | 支持 |
|---|---|---|---|
| ![外皮](evidence/thorax19/mixed.jpg) | ![骨格](evidence/thorax19/ribs.jpg) | ![胸筋](evidence/thorax19/fan.jpg) | ![支持](evidence/thorax19/fascia.jpg) |

| 出幅 −1 | 基準 | 出幅 ＋1 |
|---|---|---|
| ![下限](evidence/thorax19/side-1.jpg) | ![基準](evidence/thorax19/side0.jpg) | ![上限](evidence/thorax19/side1.jpg) |

| 長髪で回旋 | 同じ時点の軽量版 | 停止後 |
|---|---|---|
| ![回旋](evidence/thorax19/long0-turn.jpg) | ![軽量](evidence/thorax19/long1-turn.jpg) | ![停止](evidence/thorax19/long0-settle.jpg) |

[10項目の測定](thorax/README.md)では胸郭の幅と奥行き、胸筋、乳房の出幅・幅・高さ・間隔・上下の量感、腹部前面、胴幅を検査した。肩帯の重みと長髪を修正し、腕上げと首振りで再検査。幅と位置の連動、層の空白、髪の密度と流れには課題がある。

| 歩行 | しゃがみ | 手を閉じる | 手を開く |
|---|---|---|---|
| ![歩行](evidence/elbow23/motion-W.jpg) | ![しゃがみ](evidence/elbow23/squat-side.jpg) | ![指を曲げる](evidence/elbow23/close.jpg) | ![戻す](evidence/elbow23/open.jpg) |

Windowsの自動操作で、両者の歩行・しゃがみ、腕と手、瞬き、顎、首振り、固定小物の把持・移動・解放、別PIDでの保存復元を再試験。[ログ](evidence/elbow23/audit.log)には実行パス、PID、足底と指腹の測定、性能試験を収録。本人による試遊は未実施。

[P2.14の固定記録](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2)に、[表情866フレーム](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/face)、[頭髪の透過と干渉](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/groom)、[把持の摩擦対照](https://github.com/mereep11001zzz-sketch/livs/tree/a4e05d03ae888c865151d927ac84b96687054ffc/game/p2/grip)を保存した。P2.23では手首・肘と表示の変更に関係する経路を再試験。旧版の全条件を今回の合格には含めない。

## 試遊

ZIP内の全5ファイルを新規フォルダーへ展開し、`LIVS.exe` を起動。右上寄りの `P2.57b` を確認する。Dの常設版は維持する。Godotエディターは不要。パネルはキーの案内。

| 操作 | キー |
|---|---|
| 選択と表示 | Tab で編集対象M/F、V でペア・単独。F2 正面、F3 横、F4 背面、F5 斜め、F6 顔、F7 手、F8 足、F9 耳、O 頭頂、D 胴体、F 腕、Z 胸の安静時の断面と通常表示を切替 |
| カメラ | 右ドラッグ、ホイール、Spaceで現在の構図へ戻す |
| 肩の測定 | S で選択個体の左肩を拡大・解除、M で辺を表示。挙上角は下向きが0度。グラフの縦軸は安静時の辺長を1とした倍率。Gの後にもSを使用可 |
| 編集 | 1 で手、2 で足、[ と ] で項目、M で支点と長さ、− と ＋ で0.25ずつ変更。0 で選択中の体型・顔設定を中立にする |
| 比較 | L で皮膚→骨格→筋腱→支持。N で近遠用形状、P で簡略表現。Y は選択中の髪を順に切替、U は Fringe → Cutout → Dither → Blend。F6とOの画面では8で艶の有無を切替 |
| 頭蓋と首 | Home で開始・終了。M で接合部、T で角度、L で骨と皮膚、N で標準と軽量。Q で首振り、J で開口、B で瞬き |
| 骨盤と大腿 | 通常時9で表示・解除。Lで付着端と皮膚、Mで面積の色分け、Nで標準と軽量。8で左右、Tで方向、Cでしゃがみ、コンマ・ピリオドで屈曲の段階、Wで歩行。把持中の9は従来の指の検査 |
| 大腿の比較 | 6 で断面を表示・解除。← → で位置、8 で左右。膝・足の内部を表示中は先に解除 |
| 膝の比較 | 7 で表示・解除、8 で左右。コンマとピリオドでしゃがみ量、T で方向、L で層、6 で歩行速度と一時停止 |
| 足の内部 | 5 で表示・解除。T は内側、足裏、斜め上。L で層を切替。← → で指選択、↑ で反らす、↓ で曲げる。6 で歩行速度と一時停止。右側に踵と前足の皮膚高を表示 |
| 手指計測 | 4 で表示・解除、コンマとピリオドで開閉、L で皮膚と骨を切替。手の角度は局所回転の大きさを表示 |
| 歩行計測 | 3 で表示・解除、− と ＋ で静止時に左右へ寄せる量を調整 |
| 動作 | W 歩行、C しゃがみ、R 腕上げ、T ひねり、H 手の開閉、B 瞬き、J 開閉口、Q 頭を振る。瞬き以外は同じキーで戻す |
| 左上腕筋 | Gの後に4で比較。3で上腕骨側と尺骨側を切替。Mで収縮補正、Lで層、4で比較終了 |
| 把持 | F1 接触視点。G 接近、9 把持の寄り、寄りの間は T で方向、L で皮膚と骨。E 腕全体と手元の切替、M 支点表示。把持中は F で骨端と皮膚、骨端表示中は L で筋を重ねる。D で肘、Z で補正切替。Hold後に K 運搬、G 解放、G 初期化。開始前に I で低摩擦と通常を切り替える。Slip は摩擦不足。No contact は接触不成立。Out of reach は腕が届かない。動作中は操作を制限する |
| 専用比較 | A 成長比率の計測モデル、X 右前腕の専用形状。もう一度押すと元に戻る。専用形状には内部層なし |
| 保存と終了 | F10 保存、F11 読込、Esc 終了。通常はP2専用保存先。AとPは一時比較用 |

## 判定

| [P2試験](../../docs/implementation/phase-spec.md) | 状態 | 実測と不足 |
|---|---|---|
| 01 成人基準 | 未達 | [体幹と頭頸部の骨と外皮の交差](evidence/cranial50/axial.csv)を修正。[骨盤と大腿の付着](pelvis/README.md)を修正。[大腿の筋と支持層](thigh/README.md)を更新。同一の正投影・姿勢・光で双方の全身と寄りを確認。内部は[骨格](evidence/views/bone-angle.jpg)・[筋束](evidence/views/muscle-angle.jpg)・[支持](evidence/views/support-angle.jpg)の代理形状。全身の組織の厚みと付着から連続皮膚を生成する因果関係は未完成。外皮は複合体型の588姿勢で再検査。動作全区間は未検証 |
| 02 個体差 | 未達 | 単独・中間・複合・別の組合せを実行。下表の対応範囲に限る。境界全域の検査と年齢別原本は不足 |
| 03 動作・接触 | 未達 | [左腕の体積を再配分](contraction/allocation.md)。[左上腕筋の両端を骨に固定](contraction/humerus.md)。筋量の配分、骨の目印と末端長の維持が未達。[頭部と軸椎の回旋・下顎の追従](evidence/cranial50/contact.csv)を再検査。[股関節の屈曲](hip/README.md)を補正。境界での折れが残る。左右の上腕の90度挙上と[脇の伸縮](shoulder/README.md)を測定。P2.25で[左肘の3本の骨端](joint/README.md)を連続検査。 [解放のカメラ](framing/README.md)を修正。[手首・肘の角度と体表](elbow/README.md)、両側接触・運搬・解放を近景と軽量で検査。P2.23の近景で低摩擦と到達不足を確認。[支持足と体幹](gait/README.md)を再検査。[手の関節](digits/README.md)を再検査。[足の内部と接地](foot/README.md)を測定。[足指の屈伸・踵上げ](toes/README.md)を確認。[膝蓋骨と外皮の交差](knee/README.md)を修正。[歩行中の膝裏](flex/README.md)の伸縮は改善。[膝の隣接面](flex/creases.md)の90度超は解消。[親指の原本を調整](axis/README.md)。全動作の貫通検査と自然さは未達 |
| 04 保存 | 合格（試験範囲） | [体型・顔・髪・視点](evidence/allocation57/full-saved.json)を[別PIDで復元](evidence/allocation57/restore-result.json)。把持・瞬き・一時ポーズは保存せず安静復帰。不正な髪番号・身長を拒否して正常ファイルを維持 |
| 05 頭髪 | 未達 | [実機2,304件](evidence/lower52/drape.csv)と[再構成3,456件](lower/README.md)で固定区間外の皮膚交差0、隣接面90度超0。[4方式](evidence/lower52/optics.csv)と[艶・密度](evidence/lower52/paired.csv)を比較。生え際とつむじ、毛先の浮きと自然なまとまりは未達 |
| 06 軽量版 | 未達 | 初回切替は軽量へ24.022 ms、標準へ39.114 ms（フレーム全体）。実機の速度・メモリ予算は測定範囲で合格。近遠の実指と足裏も検査。毛先と見かけの密度が近遠で異なる。全個体の識別性と遠景の輪郭は未達 |

[P2.57bの実測](evidence/allocation57/audit.log)は Core i9-10850K、GeForce RTX 2070 SUPER、1152×648。20条件を2回測定し、両回とも[仮予算](PROTOCOL.md)内。最長フレームは体型を再設定したときに記録した。

| P2.57b | 異なる4体の中央値 | 画面外に4体追加した中央値 | 最大p95 | 変更込み最長 | RAM標本最大 | 専用GPU標本最大 |
|---|---:|---:|---:|---:|---:|---:|
| [初回](evidence/allocation57/bench-run.jsonl) | 4.719 ms | 7.998 ms | 8.889 ms | 42.912 ms | 535.91 MiB | 289.66 MiB |
| [再測定](evidence/allocation57/repeat-run.jsonl) | 4.700 ms | 7.975 ms | 9.097 ms | 39.241 ms | 526.16 MiB | 289.66 MiB |

[P2.56cの実測](evidence/humerus56/audit.log)はCore i9-10850K、GeForce RTX 2070 SUPER、1152×648。同じWindows試験先で20条件を2回測り、両方とも[仮予算](PROTOCOL.md)内。本人の試遊は未検証。

| P2.56c | 異なる4体の中央値 | 画面外に4体追加した中央値 | 最大p95 | 変更込み最長 | RAM標本最大 | 専用GPU標本最大 |
|---|---:|---:|---:|---:|---:|---:|
| [初回](evidence/humerus56/bench-run.jsonl) | 4.699 ms | 7.951 ms | 8.732 ms | 41.274 ms | 536.65 MiB | 289.65 MiB |
| [再測定](evidence/humerus56/repeat-run.jsonl) | 4.702 ms | 7.928 ms | 9.610 ms | 40.905 ms | 520.11 MiB | 287.66 MiB |

[P2.55dの実測](evidence/heads55/audit.log)は Core i9-10850K、GeForce RTX 2070 SUPER、1152×648。同じWindows試験先で20条件を2回測り、両方とも[仮予算](PROTOCOL.md)内。最大p95は前版7.834 msより2回とも長かった。計測時の負荷と造形変更の影響は分離できていない。本人の試遊は未検証。

| P2.55d | 異なる4体の中央値 | 画面外に4体追加した中央値 | 最大p95 | 変更込み最長 | RAM標本最大 | 専用GPU標本最大 |
|---|---:|---:|---:|---:|---:|---:|
| [初回](evidence/heads55/bench-run.jsonl) | 4.906 ms | 8.171 ms | 9.536 ms | 41.292 ms | 524.83 MiB | 287.66 MiB |
| [再測定](evidence/heads55/repeat-run.jsonl) | 4.729 ms | 8.017 ms | 9.305 ms | 40.066 ms | 527.35 MiB | 287.65 MiB |

| 測定項目 | P2.38a | P2.39 | P2.40 | P2.41 | P2.42 | P2.43 | P2.44 | P2.45 | P2.46 | P2.47 | P2.48a | P2.50f |
|---|---:|---:|---:|---:|---:| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 異なる4体の中央値 | 8.908 ms | 4.048 ms | 4.022 ms | 4.113 ms | 4.298 ms | 4.084 ms | 4.123 ms | 4.352 ms | 4.0165 ms | 4.071 ms | 4.0605 ms | 4.182 ms |
| 画面外に4体追加した中央値 | 16.661 ms | 7.230 ms | 7.300 ms | 7.271 ms | 7.647 ms | 7.350 ms | 7.209 ms | 7.557 ms | 7.2905 ms | 7.3265 ms | 7.3065 ms | 7.5785 ms |
| 全条件中の最大p95 | 18.797 ms | 7.622 ms | 8.282 ms | 7.931 ms | 8.163 ms | 8.068 ms | 8.153 ms | 8.196 ms | 8.019 ms | 7.686 ms | 7.881 ms | 8.692 ms |
| 筋量変更の処理 | 33.805 ms | 37.778 ms | 38.280 ms | 39.075 ms | 41.404 ms | 39.531 ms | 38.704 ms | 41.077 ms | 38.984 ms | 38.648 ms | 31.319 ms | 31.384 ms |
| 体節再設定の処理 | 38.114 ms | 41.305 ms | 41.412 ms | 42.406 ms | 44.647 ms | 43.002 ms | 41.419 ms | 43.738 ms | 42.189 ms | 41.598 ms | 33.923 ms | 35.740 ms |
| 変更込みの最長フレーム | 46.704 ms | 45.465 ms | 45.496 ms | 46.466 ms | 48.910 ms | 47.266 ms | 45.557 ms | 48.261 ms | 46.343 ms | 45.755 ms | 38.130 ms | 40.157 ms |
| 作業セットの標本最大 | 501.89 MiB | 536.15 MiB | 528.97 MiB | 527.63 MiB | 524.07 MiB | 616.75 MiB | 547.07 MiB | 552.10 MiB | 564.25 MiB | 561.60 MiB | 515.76 MiB | 521.15 MiB |
| 専用GPUメモリの標本最大 | 240.83 MiB | 262.84 MiB | 262.83 MiB | 262.83 MiB | 260.83 MiB | 301.66 MiB | 297.66 MiB | 299.66 MiB | 305.66 MiB | 301.65 MiB | 283.65 MiB | 283.66 MiB |

P2.39から足裏の計算経路を短くした。P2.40の膝の追加補正は出力時に計算する。端末やドライバーが異なる条件の余裕は未検証。

## H01〜H10

下表の evidence/views はP2.08の画像。body16 はP2.16、thorax19 はP2.19、measure21 はP2.21、wrist22 はP2.22、elbow23 はP2.23、arm24 はP2.24、joint25 はP2.25、shoulder29 はP2.29、locks30 はP2.30、coverage31 はP2.31、distal32 はP2.32、gait33 と limb33 はP2.33、frame34 はP2.34、digits35 はP2.35、foot36 はP2.36、toes37 はP2.37、knee38 はP2.38a、flex39 はP2.39、crease40 はP2.40、thumb41 はP2.41、axis42 はP2.42、fibers43 はP2.43、strip44 はP2.44、drape45 はP2.45、hip48a はP2.48a、cranial50 はP2.50fの画像。P2.19で胸郭から外皮の関係、脇の追従、長髪の補正を更新。[新版の回帰ログ](evidence/cranial50/full-run.jsonl)を参照。数値入力はノーマライズした −1〜1 の造形係数。実在者の身体計測値ではない。A、Xは専用の離散切替。正規の設計は[ヒトリヴ](../../docs/design/01-human-liv.md)と[可変素体](../../docs/design/01-human-liv-adaptation.md)を参照。

| ID | 変更・確認したもの | 不変条件と追従・不足 |
|---|---|---|
| H01 未達 | [成長比率](evidence/views/growth.jpg)と[歩行](evidence/views/growth-walk.jpg)、[加齢と姿勢](evidence/views/older.jpg) | 計測モデルは別の体節長、頭蓋、顎と骨支点を使用。子どもの解剖学的な専用造形、加齢の組織差は未完成 |
| H02 未達 | [骨盤と付着](evidence/pelvis47/hip-edited.jpg)・[頭・首・胸郭・胴・骨盤・上腕・前腕・大腿・下腿](measure/README.md)を全高と分けて変更 | 長さの交換、支点追従、到達拒否を確認。[大腿・下腿と膝の追従](evidence/crease40/edge.csv)も実測。全高の変更は鉛直方向の倍率。極端な比率での筋付着や自然な可動域は未検証 |
| H03 未達 | [肩幅](evidence/measure21/seg-Shoulders-high.jpg)、頭蓋・骨盤・胸郭の幅と前後径、[手首](evidence/measure21/seg-Wrist-high.jpg)と[足首](evidence/measure21/seg-Ankle-high.jpg)の周長 | 肩と股関節を左右へ移動して四肢の長さを保持。太さの変更で指先・足先を維持。周囲組織の厚みと複合時の限界を要検査 |
| H04 未達 | [左上腕の配分と外層・近遠の検査](contraction/allocation.md)・[左上腕筋の起始と二頭筋との体積配分](contraction/humerus.md)・[浅頭・深頭と尺骨側の停止面](contraction/heads.md)・[左上腕筋の14区間と尺骨側の付着](contraction/loadpath.md)・[左上腕の筋腹と皮膚の連動](contraction/README.md)・[内転筋と大腿直筋](pelvis/README.md)・[四頭筋と皮膚の連動](thigh/README.md)・[肩の筋の経路](shoulder/README.md)・[上腕と前腕の4項目](arm/README.md)・[複合](evidence/views/muscular.jpg)・[筋束](evidence/views/trained-muscle.jpg) | 他個体の入力・外皮差分は不変。筋力に連動しない。個々の筋端と皮膚の連動は部分的 |
| H05 未達 | [大腿の支持層](evidence/thigh46/full-transfer.jpg)・[脂肪](evidence/body16/Fat-4.jpg)・[筋量に加算](evidence/views/muscle-fat.jpg)・[配分変更](evidence/body16/Distribution-4.jpg) | 腹・[上腕](evidence/body16/ArmShare-4.jpg)・大腿の安静時の移し替えで体積差を保存。全身の組織厚、骨格入力や運動との組合せは不足 |
| H06 未達 | [胸郭・胸筋・乳房と腹部の10項目](thorax/README.md)、[断面の実測](thorax/sections.csv) | 2,130件の静止検査と88姿勢の挙上で選定部位の交差0。支持層の幅と位置は少し連動。実際の組織厚、全動作の検証は不足 |
| H07 未達 | [環椎・顎・口腔内壁](cranial/README.md)と[頭蓋](evidence/views/Skull.jpg)、[頬](evidence/views/Cheek.jpg)、[顎](evidence/views/shape-Jaw.jpg)、[耳](evidence/views/shape-Ear.jpg)、[まぶた](evidence/views/Lid.jpg)、[眉](evidence/views/Brow.jpg)、[鼻](evidence/views/Nose.jpg)、[口](evidence/views/Lip.jpg) | 表情中も入力を維持。顔の変更は順次加算。[眉の形と位置](evidence/face14/h1726.jpg)を外皮から再計算。[まぶたと顎](face/README.md)を別操作。目の配置と横顔の自然さ、目の周囲の厚みに課題。最大幅の[表示余白](evidence/body16/ears.jpg)を修正 |
| H08 部分合格 | [手足の10項目](extremities/README.md)と[手根・中手・指節](digits/README.md)の切替。掌幅と厚み、指長・指腹、親指基部、足幅・甲・足先長と厚み・かかと | 指の支点と接触の追従、[別プロセスの復元](evidence/digits35/reload-result.json)、[ソース固定後の8組](digits/post-source.json)を検査。[足の内部](foot/README.md)は外皮との交差を[静止728件](evidence/foot36/static.csv)と[固定後128件](evidence/foot36/new.csv)で確認。[足指の独立操作](toes/README.md)と固定後の[男性](evidence/toes37/newM.csv)・[女性](evidence/toes37/newF.csv)を再検査。[親指の支点・軸回転と小指](axis/README.md)を再検査。指ごとの形態差、手の腱・支持層、親指の姿勢、足底全体の荷重変形は未達 |
| H09 部分合格 | [頸椎の回旋](evidence/cranial50/skull-motion-yaw-left.jpg)を分離。Posture、Asymmetry、WeightShift。左右の肩の高さ、体幹角度、骨盤の寄せ方を一時ポーズと分離 | [支持足と骨盤](gait/README.md)、[別プロセスでの復元](evidence/gait33/reload-result.json)を確認。[前足の接地移行](evidence/crease40/foot.csv)と[左右の膝の伸縮](evidence/crease40/area.csv)を検査。[股関節の面積比](evidence/hip48a/surface.csv)を改善。床反力と自然な荷重移動は未検証 |
| H10 部分合格 | [専用前腕](evidence/views/forearm.jpg)、[挙上・ひねり](evidence/views/forearm-raised.jpg)、[軽量](evidence/views/forearm-far.jpg) | 右手と指の骨を削除し前腕末端を新設。左手は保持。左手の[接触検査](extremities/32dv-samples.csv)は通過。[専用形状での把持・保存](limb/README.md)に加えてP2.35で[手の変更後に再検査](evidence/digits35/surfaces.csv)。専用の内部層、他の四肢差や日常動作全般は未達 |

[複合例](evidence/views/heldout.jpg)は造形時に使わなかった入力値の組合せ。調整後の再試験なので独立した被験者評価や未知データでの検証には数えない。

## P2.45 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[前版の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/50ed30e49b0537a89ebf9c14578f3d085f614ecf/game/p2)を照合し、[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/6d08e115d81a42a6db8e68e1814dd4620a32b3bf/game/p2) `6d08e115d81a42a6db8e68e1814dd4620a32b3bf` をWin64へ出力。編集原本の変更は[髪](master/Hair.blend)のみ。変換済み12点中、男女それぞれの長髪2点を更新した。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/4365f678b752b3160da339223a47cb26e05435ff/game/p2) `4365f678b752b3160da339223a47cb26e05435ff`。[内訳](dist/LIVS-P2.45-Win64.json)・[証拠ハッシュ](evidence/drape45/media.sha256)・[再取得](evidence/drape45/retrieval.log)。動画のフレーム番号は0始まり。[全身](evidence/drape45/stills.json)・[髪と表情](evidence/drape45/groom-stills.json)・[長髪と体型](evidence/drape45/drape-stills.json)。試験はWindowsの自動操作。本人の試遊は未検証。

|取得先|バイト|SHA-256|
|---|---:|---|
|[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/dist/LIVS-P2.45-Win64.zip)|47,241,672|`500ab5399a819e3e23a11572f4a89c66fd596f90bf6074d9b1132db39c0c5690`|
|[長髪と腕上げ 38.4秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/evidence/drape45/drape.mp4)|7,718,201|`612cfb92eb74428f9e1b13f120b7f66f59b0c5457f4cb69be42586d289472faa`|
|[3髪型と表情 68秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/evidence/drape45/groom.mp4)|23,836,628|`37a9d5f9905a76b3932b6c8303240ec2c7db157431bfe10943afb68357b7a6d6`|
|[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4365f678b752b3160da339223a47cb26e05435ff/game/p2/evidence/drape45/P2.45.mp4)|4,691,146|`f182edd2e4f216efe7ff1fc4e029afdb42d9262c9b26cf2a7376b96479dafaac`|

## P2.44 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.43の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/dfa2ff880b651cfcd8b7028f6dd1c5615a88853f/game/p2)を照合し、[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/b5342a0a88687bbd241e4d089c2310564220a6c1/game/p2) `b5342a0a88687bbd241e4d089c2310564220a6c1` からWin64へ出力。編集原本5点と変換済み12点はP2.43と一致。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/9df0a747e4ecb6567ac7c16308b2ce87361d3df7/game/p2) `9df0a747e4ecb6567ac7c16308b2ce87361d3df7`。[実行一式の内訳](dist/LIVS-P2.44-Win64.json)・[証拠ハッシュ](evidence/strip44/media.sha256)・[全身の動画フレーム](evidence/strip44/stills.json)・[髪の動画フレーム](evidence/strip44/groom-stills.json)・[再取得](evidence/strip44/retrieval.log)。番号は0始まり。本人の試遊は未検証。

|取得先|バイト|SHA-256|
|---|---:|---|
|[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9df0a747e4ecb6567ac7c16308b2ce87361d3df7/game/p2/dist/LIVS-P2.44-Win64.zip)|47,232,731|`e612ecfa334dd4190afc67089a67c9de81a4ce765a634a43b0f80aeed2c9d2cf`|
|[髪と表情 68.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9df0a747e4ecb6567ac7c16308b2ce87361d3df7/game/p2/evidence/strip44/groom.mp4)|23,475,712|`70ee671661bbecac576a5b102ce371e9845000c4c41d6db82d758c445376307a`|
|[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9df0a747e4ecb6567ac7c16308b2ce87361d3df7/game/p2/evidence/strip44/P2.44.mp4)|4,522,612|`8d87f908515b5c83acf45cbd29a024e7e2158682ca0f97c85e62c2bf14fbd4f5`|

## P2.43 固定保存点

- 初期点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.42の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/9400f96976425509c07c47d796f7eceaed6e0129/game/p2)を照合し、[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/283b41d1afd3312189f39d30b174c98c911cb594/game/p2) `283b41d1afd3312189f39d30b174c98c911cb594` で書き出した。変更した編集原本は [Hair.blend](master/Hair.blend) のみ。成人・専用前腕・成長計測・口腔原本とゲーム用6ファイルは同一。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5/game/p2) `ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5`。[一式の内訳](dist/LIVS-P2.43-Win64.json)・[証拠ハッシュ](evidence/fibers43/media.sha256)・[ゲーム内の全身操作](evidence/fibers43/stills.json)・[再取得と再計算](evidence/fibers43/retrieval.log)。Windowsで自動操作した。本人の試遊は未検証。

|取得先|バイト|SHA-256|
|---|---:|---|
|[Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5/game/p2/dist/LIVS-P2.43-Win64.zip)|47,230,034|`dc6f429ba9826829c72e342cc50798a2909516f394fc0c1d5659fdd97b81c225`|
|[髪と表情 68.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5/game/p2/evidence/fibers43/groom.mp4)|23,288,451|`d6c2b13bc21bb5d021e52bc0593a82b8df6496e3ca3495b3ffe0ff27b6c58d60`|
|[全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/ccb819a542c5cd9536cfe0e7e6ecd6cb52e9cfd5/game/p2/evidence/fibers43/P2.43.mp4)|4,515,830|`c17e904b2ea6e678dac2b94459f0fdd2c15964b2e0e3da02928e5aeba152986d`|

## P2.42 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.41の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/bcfb1699590c44f895c627a2778df015e7eeb6fb/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/db4f9af2299faac7330d2be911ebcb7660e887d6/game/p2) `db4f9af2299faac7330d2be911ebcb7660e887d6`。[成人](master/Adults.blend)・[専用前腕](master/Forearm.blend)の両親指支点を変更。ほかの3原本と変換済み8ファイルは維持。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2) `4abc5f5eb47b080d90289a60a3c5211f56b1be99`。[ファイル別の版・ハッシュ](dist/LIVS-P2.42-Win64.json)・[画像・動画・ログのハッシュ](evidence/axis42/media.sha256)・[再取得ログ](evidence/axis42/retrieval.log)。動画のフレーム番号は0始まり。[全身](evidence/axis42/stills.json)・[手と小物](evidence/axis42/digits-stills.json)はそのまま、[専用前腕](evidence/axis42/extremities-stills.json)は先頭の復元41画面を足す。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/dist/LIVS-P2.42-Win64.zip) | 47,226,828 | `a48250f75544d250478af84b4ade9d1db7c4e134fe7e2a6cb7847fc5830bbf90` |
| [親指・把持・運搬 21.0秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/evidence/axis42/digits.mp4) | 1,216,434 | `b7b41e625361cc2607943c9067d931af075cc2ebd5958e656ddd84d216b0337e` |
| [専用前腕 29.9秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/evidence/axis42/extremities.mp4) | 1,905,056 | `964b5b79ca85d4ceef78219cf29bc3fb762e325106a487a37f5bc5098af1e69f` |
| [全身・保存・復元 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2/evidence/axis42/P2.42.mp4) | 3,984,608 | `244eefff88fe96f0f3ee3df1be03a70f37a65133eec56a9462a0fcd43cf520b0` |

## P2.41 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.40の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/95621ddebbda42b94d7f8dc834668eb99ec2ca80/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/1124f0e9aee03b1c21a6b6de2a10ecbb190f7788/game/p2) `1124f0e9aee03b1c21a6b6de2a10ecbb190f7788`。5点のBlender原本、12点の変換済みモデルはP2.40と同一。ゲーム側の手の形状補正・駆動と計測を更新。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/911af03a926787a9075119476e8890ae6787f53d/game/p2) `911af03a926787a9075119476e8890ae6787f53d`。[ファイル別の版・ハッシュ](dist/LIVS-P2.41-Win64.json)・[画像・動画・ログのハッシュ](evidence/thumb41/media.sha256)・[再取得ログ](evidence/thumb41/retrieval.log)。動画のフレーム番号は0始まり。[全身](evidence/thumb41/stills.json)・[手の開閉](evidence/thumb41/digits-stills.json)はそのまま、[専用前腕](evidence/thumb41/extremities-stills.json)は先頭の復元41画面を足す。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/911af03a926787a9075119476e8890ae6787f53d/game/p2/dist/LIVS-P2.41-Win64.zip) | 47,227,018 | `d9ed5dbdd87bfcb5907754204aa8ff157a5143b7f9f643ba99ebe0e7df58fd01` |
| [手の開閉と把持 16.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/911af03a926787a9075119476e8890ae6787f53d/game/p2/evidence/thumb41/digits.mp4) | 1,016,015 | `7f999ca36cba049e2fab92e42ba8abc5c3890bed136ef533685b9853678c59ee` |
| [専用前腕 29.9秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/911af03a926787a9075119476e8890ae6787f53d/game/p2/evidence/thumb41/extremities.mp4) | 1,917,198 | `16fca4bd3bfaac251116e4bbea4671c32d7f71cd4b05587c13421c5ee38f96a6` |
| [全身・把持・保存 42.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/911af03a926787a9075119476e8890ae6787f53d/game/p2/evidence/thumb41/P2.41.mp4) | 4,026,491 | `5ebd7860d18c74e320e433e76e9b8265459c0a91ef798a337953163cd6d00707` |

## P2.40 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.39の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/12c6df6682cbf8efeef6c947b68b49cd7959f3af/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/8e00c4dc6efce5761ebc311b17d10024249b652e/game/p2) `8e00c4dc6efce5761ebc311b17d10024249b652e`。5点のBlender原本は維持。MとMXの実行用データに[曲げ補正と法線](src/flexion.py)を生成。FとFX、頭髪、成長比較、口腔のデータは前版と同じ。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/d0c20636e432ed60f245fef4a83e72f7a500da8e/game/p2) `d0c20636e432ed60f245fef4a83e72f7a500da8e`。[ファイル別の版・ハッシュ](dist/LIVS-P2.40-Win64.json)、[画像・動画・試験データのハッシュ](evidence/crease40/media.sha256)、[全身のフレーム番号](evidence/crease40/stills.json)、[膝のフレーム番号](evidence/crease40/knee-stills.json)。動画は0始まり。[Windowsの試験用リンク](evidence/crease40/full-result.json)で自動操作。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/d0c20636e432ed60f245fef4a83e72f7a500da8e/game/p2/dist/LIVS-P2.40-Win64.zip) | 47,225,719 | `96d4b9d9713b875cb0781d290e4c45aa2c1ace7063a3ffda9b818d8758e26333` |
| [膝の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/d0c20636e432ed60f245fef4a83e72f7a500da8e/game/p2/evidence/crease40/knee.mp4) | 1,345,938 | `26a9b72d8334bef17371145c2235d3df09cb47e3ba60635ba1ba47001b85a46c` |
| [全身の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/d0c20636e432ed60f245fef4a83e72f7a500da8e/game/p2/evidence/crease40/P2.40.mp4) | 4,021,275 | `a4ef57b54a98774342eb814ae31b4c00b68e5f8dd920fbe218e32e9810a7e689` |

## P2.39 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.38aの保存点](https://github.com/mereep11001zzz-sketch/livs/tree/a6c9fa1b3889598b6fca587765f64ce41795df93/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/29e3f8610707d13a4b9c0d0789ef2aecaa39d4aa/game/p2) `29e3f8610707d13a4b9c0d0789ef2aecaa39d4aa`。5点のBlender原本は維持。男女と専用前腕の実行用データに、膝の動きに対応する[補正と法線](src/flexion.py)を生成する。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/3f8e88e34bebfa77ce2b7a23a11fbc39db8730ea/game/p2) `3f8e88e34bebfa77ce2b7a23a11fbc39db8730ea`。[ファイル別の版・ハッシュ](dist/LIVS-P2.39-Win64.json)、[画像・動画・試験データのハッシュ](evidence/flex39/media.sha256)、[全身のフレーム番号](evidence/flex39/stills.json)、[膝のフレーム番号](evidence/flex39/knee-stills.json)。動画は0始まり。[Windowsの試験用リンク](evidence/flex39/full-result.json)で自動操作。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3f8e88e34bebfa77ce2b7a23a11fbc39db8730ea/game/p2/dist/LIVS-P2.39-Win64.zip) | 47,224,138 | `d3f0c0fa665bc59a8e4f541a63281764d5d47421e9e31cd37d0d0ed9634b4181` |
| [膝の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3f8e88e34bebfa77ce2b7a23a11fbc39db8730ea/game/p2/evidence/flex39/knee.mp4) | 1,348,096 | `38f020be61a2f88eccb3403810f623f0ad69d2f83a294d1a180de3bbacce0fb0` |
| [全身の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3f8e88e34bebfa77ce2b7a23a11fbc39db8730ea/game/p2/evidence/flex39/P2.39.mp4) | 4,021,774 | `3e07335ed1555e5285da4243e4e81012a7dacc7479dd072578fa553faabec224` |

## P2.38a 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.37の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/9de7e4418a16b927a08e752ad9ad91e58c53452b/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/18392eaa7ecb13e39196ca47973dcb7d44944870/game/p2) `18392eaa7ecb13e39196ca47973dcb7d44944870`。[通常成人](master/Adults.blend)と[右前腕の専用形状](master/Forearm.blend)を更新。頭髪・成長比較・口腔の原本を維持。3髪型の近遠用データは男女とも旧版と同一。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/030637ec74721931c3e07d6e908706286bb015aa/game/p2) `030637ec74721931c3e07d6e908706286bb015aa`。[同梱物とSHA-256](dist/LIVS-P2.38a-Win64.json)、[画像・動画・測定ファイルのハッシュ](evidence/knee38/media.sha256)、[全身のフレーム番号](evidence/knee38/stills.json)、[膝のフレーム番号](evidence/knee38/knee-stills.json)。動画は0始まり。Windowsは[試験用リンクから自動操作](evidence/knee38/full-result.json)。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/030637ec74721931c3e07d6e908706286bb015aa/game/p2/dist/LIVS-P2.38a-Win64.zip) | 46,934,068 | `d368749864655df9cc3533aa3821b4e52b3f3caf38785d06f5ef437c5a2a119c` |
| [膝の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/030637ec74721931c3e07d6e908706286bb015aa/game/p2/evidence/knee38/knee.mp4) | 1,234,763 | `50c2536e5eeb4a460b441ce5e3c5d1c10e335a598092a32427c3750bace507a2` |
| [全身の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/030637ec74721931c3e07d6e908706286bb015aa/game/p2/evidence/knee38/P2.38a.mp4) | 4,017,462 | `4b8ba095aed805a0ee1c40815efaef4aebe03b768ebd6c45ac46c221d20868f5` |

## P2.37 固定保存点

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.36の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/3d997fe75493f89617c801659f17ff86729346c3/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/f10d781b8958b409a7db51290e0752b439a138c6/game/p2) `f10d781b8958b409a7db51290e0752b439a138c6`。[通常成人](master/Adults.blend)と[右前腕の専用形状](master/Forearm.blend)を更新。頭髪・成長比較・口腔の原本を維持。男性の軽量版では頭皮への[固定位置](evidence/toes37/roots.csv)を再計算した。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/f16890b0fc10ea1fcad00ac7eb81f80d9088340b/game/p2) `f16890b0fc10ea1fcad00ac7eb81f80d9088340b`。[同梱物とSHA-256](dist/LIVS-P2.37-Win64.json)、[画像・動画・測定ファイルのハッシュ](evidence/toes37/media.sha256)、[全身のフレーム番号](evidence/toes37/stills.json)、[足のフレーム番号](evidence/toes37/foot-stills.json)。動画は0始まり。Windowsは[試験用リンクから自動操作](evidence/toes37/full-result.json)。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/f16890b0fc10ea1fcad00ac7eb81f80d9088340b/game/p2/dist/LIVS-P2.37-Win64.zip) | 46,674,745 | `0303537c764cca25d442d21eb3c657e886e333524f8484b77443592c376a982b` |
| [足の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/f16890b0fc10ea1fcad00ac7eb81f80d9088340b/game/p2/evidence/toes37/foot.mp4) | 1,478,072 | `d00267f3be5a336be0f37307acdb6731af869b4262f050df82e23b86b87a934c` |
| [全身の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/f16890b0fc10ea1fcad00ac7eb81f80d9088340b/game/p2/evidence/toes37/P2.37.mp4) | 4,021,264 | `f511f4a8cae2a3895457b18493ec304811c45175f9b2fecd8dba0bf1fd3172e5` |

## P2.36 固定保存点（旧版の記録）

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.35の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/d87d4b90b81a63b3799d86f55ad5686231394000/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/ab0bb645a65f18ba836f1c99efc80866543bce03/game/p2) `ab0bb645a65f18ba836f1c99efc80866543bce03`。[成人男女の原本](master/Adults.blend)で足の内部を更新。専用前腕・髪・成長比較・口腔の原本と成人外皮を維持。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/9de93cbe3fe0d9e1afd6e750f695efc212e9eb9e/game/p2) `9de93cbe3fe0d9e1afd6e750f695efc212e9eb9e`。[同梱物とSHA-256](dist/LIVS-P2.36-Win64.json)、[画像・動画・測定ファイルのハッシュ](evidence/foot36/media.sha256)、[全身のフレーム番号](evidence/foot36/stills.json)、[足のフレーム番号](evidence/foot36/foot-stills.json)。両動画とも0始まり。Windows自動操作は[同じ試験用ショートカット](evidence/foot36/full-result.json)から起動。本人の試遊は未検証。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9de93cbe3fe0d9e1afd6e750f695efc212e9eb9e/game/p2/dist/LIVS-P2.36-Win64.zip) | 46,445,985 | `7eeec5c42cc7a50bf0bef39239c206016e2c9a7e03b900647512d87707765f48` |
| [足の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9de93cbe3fe0d9e1afd6e750f695efc212e9eb9e/game/p2/evidence/foot36/foot.mp4) | 778,028 | `da4e221f536a3f9240e0e1e71559f9d69eb220bb725550f069ec6cadb3b612c5` |
| [全身の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/9de93cbe3fe0d9e1afd6e750f695efc212e9eb9e/game/p2/evidence/foot36/P2.36.mp4) | 4,015,430 | `dbe1f84d50c14bb65bd2139e75bc2a9f58277b842381758f38fe8e59a80287e7` |

## P2.35 固定保存点（旧版の記録）

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.34の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/26d07ecdfbf6685ce4e9bc091c39523ace9e7b39/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/2d052d3f297f5d0e5622bae4b473a295d81a352d/game/p2) `2d052d3f297f5d0e5622bae4b473a295d81a352d`。[成人男女](master/Adults.blend)と[専用前腕](master/Forearm.blend)の手を更新。[髪](master/Hair.blend)、[成長比較](master/Growth.blend)、[口腔](master/Oral.blend)は維持。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/27530f724cee4cebc12d2356cd9ba5ea5c85fdb7/game/p2) `27530f724cee4cebc12d2356cd9ba5ea5c85fdb7`。[ファイル一覧とハッシュ](dist/LIVS-P2.35-Win64.json)、[画像・動画・ログの照合](evidence/digits35/media.sha256)、[指の画面番号](evidence/digits35/digits-stills.json)、[全身](evidence/digits35/stills.json)、[専用前腕](evidence/digits35/extremities-stills.json)。専用前腕は41を足すと動画番号になる。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/27530f724cee4cebc12d2356cd9ba5ea5c85fdb7/game/p2/dist/LIVS-P2.35-Win64.zip) | 45,967,486 | `b7f88db6a5c7c42e6985aaf514f13fa77af15497532d7ea7b2e15d14b61ef5fd` |
| [指の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/27530f724cee4cebc12d2356cd9ba5ea5c85fdb7/game/p2/evidence/digits35/digits.mp4) | 997,373 | `899152db1ce92f22b6200e5319f9438be8d7739f99acb9af62f0d48d19d157ba` |
| [全身の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/27530f724cee4cebc12d2356cd9ba5ea5c85fdb7/game/p2/evidence/digits35/P2.35.mp4) | 4,009,420 | `497f3a67fe4bf0104dab2da98fac3d15c5933ff8cc6a1f5837ea38991063e84c` |
| [専用前腕の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/27530f724cee4cebc12d2356cd9ba5ea5c85fdb7/game/p2/evidence/digits35/extremities.mp4) | 1,884,727 | `12576d903790a805a14bec43f56da89993e5028795108ee932d1816161fa97a8` |

## P2.34 固定保存点（旧版の記録）

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.33の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/e4c7a29bd38d292653ce787fd768c662b6484c9b/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/61ceffa3682ad378239c71f6c25a4a0cbe07ad68/game/p2) `61ceffa3682ad378239c71f6c25a4a0cbe07ad68`。[編集原本5点](https://github.com/mereep11001zzz-sketch/livs/tree/61ceffa3682ad378239c71f6c25a4a0cbe07ad68/game/p2/master)と変換データ12点はP2.33から変更なし。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/fda404da9a0af767f5429ad05cbfdde6237be8ba/game/p2) `fda404da9a0af767f5429ad05cbfdde6237be8ba`。[同梱物とSHA-256](dist/LIVS-P2.34-Win64.json)、[画像・動画・ログのハッシュ](evidence/frame34/media.sha256)、[通常の静止画](evidence/frame34/stills.json)、[専用前腕の静止画](evidence/frame34/extremities-stills.json)。専用前腕の番号に41を加えると動画のフレームと一致する。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/fda404da9a0af767f5429ad05cbfdde6237be8ba/game/p2/dist/LIVS-P2.34-Win64.zip) | 45,793,596 | `df86756b875f051931419f7e4bc48489e0dce999d0c0dbf95ec1765f5ebae191` |
| [操作の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/fda404da9a0af767f5429ad05cbfdde6237be8ba/game/p2/evidence/frame34/P2.34.mp4) | 4,004,201 | `c0f7b9be7a6d86b9aa694bd2bf2772896bb861284036860874cf1f1448be0fc3` |
| [専用前腕の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/fda404da9a0af767f5429ad05cbfdde6237be8ba/game/p2/evidence/frame34/extremities.mp4) | 1,864,426 | `30522a7a4754baa6dd8fc898681399579cb60f9f6af424424e0571b4d8828f0f` |

## P2.33 固定保存点（旧版の記録）

- 起点 `bb2e74f66a2e0e174a323995937794d650efd16d`。[P2.32歩行対照](https://github.com/mereep11001zzz-sketch/livs/tree/db5d873924b08bb8731f418d9d8727680c3c343c/game/p2)から継続。[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/6456754a27a6c1437e3ddc33f561e4abcb72c501/game/p2) `6456754a27a6c1437e3ddc33f561e4abcb72c501`。原本は[成人男女](master/Adults.blend)、[専用前腕](master/Forearm.blend)、[頭髪](master/Hair.blend)、[成長比較](master/Growth.blend)、[口腔](master/Oral.blend)。
- [固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/55f75d8224e9bc9d9f807b1101f47e2ec5d900cb/game/p2) `55f75d8224e9bc9d9f807b1101f47e2ec5d900cb`。[変換データと同梱物](dist/LIVS-P2.33-Win64.json)と[画像・動画・ログのハッシュ](evidence/gait33/media.sha256)。

| 取得先 | バイト | SHA-256 |
|---|---:|---|
| [Win64 ZIP](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/55f75d8224e9bc9d9f807b1101f47e2ec5d900cb/game/p2/dist/LIVS-P2.33-Win64.zip) | 45,793,614 | `d52249d44c4ffe65368fb60ffaf34c05e2cd0c03df318687e4ab541f48a72486` |
| [歩行の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/55f75d8224e9bc9d9f807b1101f47e2ec5d900cb/game/p2/evidence/gait33/gait.mp4) | 3,192,518 | `af519bd8d71fe224675afa3755aabbd81ed3d508a175cc3604d34ab84e063572` |
| [操作の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/55f75d8224e9bc9d9f807b1101f47e2ec5d900cb/game/p2/evidence/gait33/P2.33.mp4) | 4,047,526 | `678480a2bb8025c7004317a7bfbfe90b523aa106007a36019cde8387152f369b` |
| [専用前腕の動画](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/eeb61ebde71bda3ccd026b6f451c78f9ad143057/game/p2/evidence/limb33/limb.mp4) | 1,925,763 | `bf04577373a84f43a0500c02aa955c73c31bb9b0baa8d2879ef6dc89164f4bcc` |

[専用前腕の実機記録](evidence/limb33/media.sha256)と[再取得検算](evidence/limb33/retrieval.log)は同じP2.33を使用。

[歩行714枚](evidence/gait33/gait-run.jsonl)と[復元41枚](evidence/gait33/reload-run.jsonl)は[歩行の番号](evidence/gait33/gait-stills.json)に対応。操作は[先頭1,229枚](evidence/gait33/full-run.jsonl)と[復元41枚](evidence/gait33/restore-run.jsonl)。[冒頭の画像](evidence/gait33/stills.json)も0始まり。

**次の検査**　上腕の筋量配分と筋間中隔、親指と手首の自然さ、指の筋腱、足の内部層、荷重と蹴り出し。全身の内部層の連続性、年齢別造形、頭髪の毛先と本人の試遊も残る。P2は未完了。
