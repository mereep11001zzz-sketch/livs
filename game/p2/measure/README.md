# H02・H03 体節と幅の検査

開始時の codex/hl-00-review と作業ツリーは fa3ef318e3ddf8d17782b442066efe708ea5b541 で一致し未コミット変更なし。[P2.19保存点](https://github.com/mereep11001zzz-sketch/livs/tree/fa3ef318e3ddf8d17782b442066efe708ea5b541/game/p2)を対照にする。P2起点 bb2e74f66a2e0e174a323995937794d650efd16d。既存成人の男女と専用前腕が対象。成長計測用の表示を年齢別原本の合格に使わない。

### 測定前の取り決め

[旧版で値を渡した結果](before.log)は個体、入力、全高、最大頂点変位、肩から肘、肘から手首、膝高、足首高の順で単位はmm。UIにない値も直接渡して対照を作った。P2.19は上腕・前腕の入力や手首・足首の太さが変形に使われず、肩幅を変えると左右の上腕が平行移動した。全高は裸足で床から外皮最高点まで、支点はモデルに定義した骨の始点。医学的な骨長や人口平均には換算しない。

- H02。全高と体節の交換を区別。頭、首、胸郭、胴、骨盤、大腿、下腿の間で長さを移した時の安静全高差は同一LODで1 mm以内とする。規格化した操作値ごとに増減する相手を明記。上腕と前腕は各関節間の距離で独立に測る。肩幅変更で腕の長さ、骨盤幅変更で脚の長さが0.1 mmを超えて変わったら失敗。
- H03。手首・足首は関節の近くで骨軸に垂直な断面の周長を比較。遠位の指や足先を太さの入力で動かさない。胸郭は[内部断面の前回検査](../thorax/README.md)を使用し、頭蓋・骨盤の幅と奥行きは別々に操作する。
- 基準、±0.5と±1、複合、境界、補正に使わない例を区別。安静と入力時の両方で、近景と軽量の外皮、肩と腰の支点、支持足の床差、他個体の不変性を測る。接地は[既定の2 mm](../PROTOCOL.md)、握りは両側の指腹各6 mm²以上、符号付き隙間±2 mm以内、固定小物への貫通0。腕が届かない場合は運搬を拒否し、届いた条件とは分ける。
- Windowsでは同一試験先の一式を入れ替えて形態を編集し、歩行・しゃがみ・把持と別プロセスでの復元を試す。実行パス、ビルドID、ファイルのハッシュを確認。画面操作前後に標準矢印とI字を実描画で確認。常設先と本人のセーブは使用しない。

### 参照記録

- [OpenSim 3.3 How Scaling Works](https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim33/pages/53674051)（Jennifer Hicks、2018-06-27）の係数計算と部位別の適用。骨の長さ、関節位置、筋の付着と表示形状を分け、同一姿勢での差を取る。H02・H03。質量の推定には使用しない。
- [Standards for anthropometry assessment、第4版第4章](https://www.researchgate.net/publication/328150335_Standards_for_anthropometry_assessment_Chapter_4_in_Kinanthropometry_and_Exercise_Physiology_4th_ed_pp_68-137) の図4.53、4.60〜62の測定説明。上腕と前腕の区間を分け、手首と足首には軸に沿った幅とは別に断面の周長を使う。ここでの基準点はゲームの骨と皮膚による近似で、実験参加者の人体計測点とは違う。
- [Godot 4.5 Skeleton3D](https://docs.godotengine.org/en/4.5/classes/class_skeleton3d.html) の set_bone_rest、reset_bone_poses、create_skin_from_rest_transforms、get_bone_global_pose。個別の静止姿勢と一時姿勢を別にし、世界座標で関節と接触点を照合。P2-02、03、04。
- 以上は参照のみ。本文・図・モデルや実装の複製は同梱しない。既存モデルの利用条件は[資料台帳](../PROTOCOL.md)参照。
