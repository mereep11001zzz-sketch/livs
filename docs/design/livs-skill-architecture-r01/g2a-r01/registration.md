# G2a　事前登録と停止条件

2026-12-25 10:22 JST 本人の限定許可。専用枝 `work/livs-g2a-body-generation-r01`。起点 [bd20f8cc §19](https://github.com/mereep11001zzz-sketch/livs/blob/bd20f8ccd9f9900c6c469a0641542889522753d7/docs/design/livs-skill-architecture-r01/executable-integration-design-r01.md#L866-L924) を固定し、[§9](../executable-integration-design-r01.md#L176-L233)・[§16](../executable-integration-design-r01.md#L575-L656)・[§17.1](../executable-integration-design-r01.md#L781-L788) と[数理対照CSV](../g2-reference-review-r01/G2-section-values.csv)に従う。[作風](https://github.com/mereep11001zzz-sketch/livs/blob/f48fd0528723ecd6815457de84b65175b2553ede/docs/design/livs-style-guide.md)は維持。本試験はSI単位の人工形状に限定する。

- [規則・閾値・カメラ・拒否対照](../../../../tools/cloud/g2a/protocol.json)と[P0〜3入力](../../../../tools/cloud/g2a/registered.json)を一緒に読む。各行は筋、脂肪、骨相当、その他のkg。頭頸を固定し、残りの中央、両腕、両脚でP0比率を保存する。座標は右+X、前+Y、上+Z。右 .R と左 .L は別ID。面積と密度を丸める前に計算する。層は排他的、表面質量は0。入力ハッシュはキー順JSON（UTF-8、ASCIIエスケープ、空白なし、非有限値禁止）のSHA-256。形状は意味ID、SI座標、面、区画と同一版の物理量に結び付ける。
- G2a-0 で[符号付き四面体積分](../../../../tools/cloud/g2a/metrology.py)と別担当の[独立検査器](../../../../tools/cloud/g2a/independent.py)を[箱と楕円台](../../../../tools/cloud/g2a/calibrate.py)で照合する。後者は直交3方向の面積分と3次求積。三角面の重複・方向・開き、空洞付き閉殻、境界IDと座標、別側、不正慣性、平行軸二重適用、45°とTR01の非対角成分と符号を確認する。半径線形は不合格となるべき対照。周方向は32〜256点、軸方向は各半分を1〜32分割し誤差源を分離する。正解・拒否・独立確認・[未見入力の封印](holdout-seal.json)がそろうまでP0に進まない。
- G2a-1 でP0だけを生成する。比較対象は骨盤分岐の共有断面と局所体積再構成。下端2輪郭、中央、上端は同一入力。局所修正は面積・端面・支持・閉体積・対応と閾値を維持するものに限る。外包と64区画は別に検査し、頭頸・左右上腕・前腕・手の代理も各1回だけ計上。物理量には実閉面を使い測定結果を入力値で埋めない。目標は各組織、各部位、各組織総量、全体とも絶対差0.01 kg以内。寸法・支持・重心は1 mm以内。慣性各成分は箱で参照成分の0.1%、身体で最大絶対成分の0.5%と、1e−6 kg·m²の大きい方以内。無断移動・穴・交差・重複・不正な反転は0。意図した支持板の角、明示した未造形の代理は本物の足・肩・手と混同しない。
- [手順](../../../../.agents/skills/livs-visual-quality-review/SKILL.md)に従い、方式・得点を隠した別担当が同じ倍率・無地・中立姿勢の全方向、斜め、別光、接続拡大、横断・縦断で差と局所負例を先に判断する。段差、急な折れ、過度のくびれ、不自然な融合が未解決なら保留または不合格。目視を数値で上書きしない。P0で02〜05、必要な再読込と独立目視のどれかが未達なら個体差に進まない。
- G2a-2 はP0が通った共通生成器の版を固定してからP1〜3、E群と未見入力に限る。右大腿内側の目印は意味IDを先に照合。筋・脂肪の固定、左右、許可範囲、旧版復帰、別出力先の再生成と正規化記録を確認。成立2、不成立1を採点後に変更しない。G2b以降は停止。
- [G1回収版](https://github.com/mereep11001zzz-sketch/livs/blob/cfd50235efca968d9a875535bb905f657554b108/docs/design/livs-skill-architecture-r01/executable-r01/recovery.md)の150ファイル照合済み。変更境界・復帰の考え方、正投影の基底、上書き防止と正規化を利用。星形の全身適用、旧人体・外部完成モデル、依存追加なし。既存の部位設計・個体生成・曲面接続・独立目視スキルを参照した。スキルの有無による改善は比較しない。

## 実行環境

LIVS Cloud / Persistent、Debian 13 x86_64、AMD EPYC 9V74、CPU枠4、16 GiB、開始時空き約723 MiB。Python 3.12.14（PSF）、NumPy 2.3.5、SciPy 1.17.0（BSD系）、Pillow 13.0.0（MIT-CMU）、既設VTK 9.3.1（BSD、必要な場合だけ）。数値演算のスレッドは1。Blender 4.3.2（GPL、同梱NumPy 2.2.4）で背景起動・メッシュ作成API・BVH・Cycles・保存APIの存在を確認。MCP stdio 0.2.0で初期化・10機能を確認。関節試験用のmodel_blockoutは不使用。校正はPython、必要な場合のBlender原本と検査は同じCloudのCLI/APIと既存inspect_approved。モデルビルド名や別Cloudの再現は確認対象外。
