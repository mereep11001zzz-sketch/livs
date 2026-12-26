# WORLD133 独立目視・旧K/Mと新3診断形状（不合格維持）

[事前規則](review-preregister.md)を候補の閲覧前に固定。旧K/M NPZ、旧局所JPEG、旧レビュー、原画B・スタイル正本の15元ファイルをGit blobとSHA256で照合した（[sources.json](sources.json)）。原本は再配布しない。新3形状は同一M元原本の外周差分だけを適用し、同一カメラ・原点・倍率・角度別ライト、幾何法線／深度バッファの独立ソフトウェア描画で比較した。カメラ方位はY負＝正面として固定した比較上の名称。旧Cyclesレビューのカメラや光と完全一致するという意味ではない。腕の遮蔽は実断面で補う。形状作成者から幅の概要通知を受けたので完全盲検ではない。X1/X2はSHA順の独立ID、X3は追加案のため非盲検。

![同一条件で全5案](WORLD133-matched-visual.jpg)

**新X1/X2/X3すべて目視不合格**。正背面の旧Mのえぐれは軽減するが、脚上端の襟状帯、骨盤の棚状稜線、側面前後のくさびは残った。X1は最大外周の稜線がX2より柔らかいが、不合格の同じ部位を残す。X3は旧えぐれが外へ軽く張り出す波に変わる。三候補とも新たな人体の完成ではなく、局所計算診断。採用/人体の自然性、実寸解剖、皮下組織、接触・姿勢・ゲームは判定しない。目視と別の技術計算を混同しない。

![水平断](section-overlay.png)
![縦断](vertical-overlay.png)

[詳しい結果と次の制約](visual-findings.md)。水平断／縦断の描画はメッシュ辺と切断面の交点を線で描いた（骨盤周辺外包のみ、内部組織なし、描画範囲外の部位は除外）。B原画は着衣正面であり、実人体側面、骨支持・断面の測定資料ではない。既存G2A-12不合格を保持する。次の候補では方向別の外周接線を拘束し、固定面・各組織・体積・非対象部位を守り、実際の外周が滑らかに接続することを示す。数値のみの合格や本制作再開は認めない。

再現：Python3 + NumPy/Pillow/Matplotlib。固定元NPZは w132-body/source/ に回収（sources.json）、差分は w133-mesh/。同階層のフォルダ構成で、python w133-visual/render-review.py --baseline、python w133-visual/render-review.py --candidate w133-mesh/candidate-A.npz w133-mesh/candidate-B.npz、python w133-visual/render-review.py --third w133-mesh/candidate-C.npz。手順は section-review.py と vertical-section.py。各描画ハッシュはmap JSONに保存。実ゲーム合格0。
