# T02/T03 専門技術調査と評価 R01

2026-12-24 09:28 JST：本人B「外部技術を活かし、LIVS専用のスキルとして最適化」。外部スキルは直接輸入を前提にしない。採用条件は[Cloud比較評価](skill-eval-standard.md)。技術を選び、既決の原画と全要素の多方向リファレンス、新規独立造形、Blender MCP、独自エンジン、Cloudに適合させる。以下は一次資料読取と新規スキル候補の設計。コードや依存ライブラリ・外部素材は取り込んでいない。

## 使用候補と理由
|技術|使いどころ|制約・採用前の試験|
|---|---|---|
|[OpenCV 4.13 PnP](https://docs.opencv.org/4.13.0/d5/d1f/calib3d_solvePnP.html)、[カメラ校正](https://docs.opencv.org/4.13.0/dc/dbb/tutorial_py_calibration.html)|既知の3D対応点と画像の投影/カメラ校正、登録点と評価点の分離。現行投影契約と比較|[公式ライセンス変遷](https://github.com/opencv/opencv/wiki/OpenCV-Change-Logs)：4.5以降Apache2。版を固定し利用部分/依存を確認。自由な描画/不一致四面から真のカメラや奥行は一意に求められない。非人体の既知座標で独立計算と実レンダーを照合|
|[libigl](https://libigl.github.io/tutorial/)|符号付き距離/等値面、調和変形・ARAP、差分幾何/法線・曲率、形状拘束。必要なら局所改修の数値比較|[公式リポジトリ](https://github.com/libigl/libigl) はMPL2中心、一部GPL等を含む。ライセンス境界と商用配布を確認。依存導入なし。一つの形状を強制ワープせず、局所制約保持・接続/厚さ/退行で検証|
|[COLMAP](https://colmap.github.io/tutorial)|校正済みの同じ実物の多方向写真から特徴対応、SfM/MVS。実在の形状調査に適用可能|[本体BSD/依存独自条件](https://github.com/colmap/colmap)。生成絵が同じ実物を撮った写真ではないため原画→人体を直接復元する道具にしない。密再構成のGPU依存や第三者コード/データ条件は版別検証。現Cloudで未実行|
|[Mitsuba 3 形状最適化](https://mitsuba.readthedocs.io/en/v3.6.1/src/inverse_rendering/shape_optimization.html)、[CPU対応](https://mitsuba.readthedocs.io/en/latest/)|制御された同一形状・カメラ・光で複数レンダーの逆問題を検証する研究候補。画像と形の比較、差分方向の妥当性に利用|[LICENSE](https://github.com/mitsuba-renderer/mitsuba3/blob/master/LICENSE)、同梱依存の確認が必要。LLVM CPU variantがあるが環境可否・時間・RAM未測定。光・色・形の曖昧性があり、原画に対して画素損失を最小化するだけでは似た顔に保証されない。小規模CPUだけ試す|
|[Blender Agent Studioのモデリング](https://github.com/ifBars/blender-agent-studio/blob/main/plugins/blender-agent-studio/skills/blender-modeling-workflow/SKILL.md)、[Scenario造形/リトポロジー](https://github.com/scenario-labs/skills/blob/main/README.md)|視点固定、主要体積と局所面の修正、独立レビュー、造形と製品トポロジーの分離|既存調査でMIT、Scenario対象5.2。LIVS 4.3.2/CPUでは版別の存在を確認し原文・実行コードを取り込まない。[既存詳査](../modeling-skill-standard-r01/README.md)|
|[LIVS既存投影契約](../human-liv-projection-contract-r01/README.md)、[四面重複制約](../human-liv-envelope-constraints-r01/README.md)|同一原本のカメラ/断面・ハッシュ検証、輪郭の空間制約。すでに行った非人体数理の再演を無条件に繰り返さない|G1の同一原画/自然立位/別姿勢の実物を優先。四面の共通占有上限は真の凹形状・体積を決めない。測定点は視覚の代用でない|

## 実行するスキル候補
- [livs-reference-reconstruction](../../../.agents/skills/livs-reference-reconstruction/SKILL.md) T02。原画/補完/カメラ→主要部構成→断面/制約→全方向→検査へ渡す。
- [livs-visual-quality-review](../../../.agents/skills/livs-visual-quality-review/SKILL.md) T03。根拠画像/不一致を独立に観察し、実数値との照合・原因仮説と優先順位・同条件での退行確認を行う。既存の [livs-modeling-art-direction](../../../.agents/skills/livs-modeling-art-direction/SKILL.md) は制作側の原画・作風、[organic sculpt](../../../.agents/skills/livs-organic-sculpt/SKILL.md) は形状造形、[production mesh](../../../.agents/skills/livs-production-mesh/SKILL.md) は変形/製品化のまま。新規スキルはその重複を避け、T02は入力制約→形状、T03は独立判定→改善指示を担当する。
 
## 評価の独立性
全対象でスキルの発見/明示選択/非対象選択抑制、対照ありの実際の成果比較。最初は新規の非人体で、正確な3D原本からレンダーした四面と測定点、検査用に伏せた斜め/断面を評価用に用意する。作業側に正答メッシュを渡さない。同原本の矛盾画像、不可視領域、凹部、左右差、別カメラを負例として、意図的に失敗した場合を判別する。人体のG1では髪で隠れる耳輪の不確かさ、明確な耳垂退行、目/鼻/唇/顎の面の差、数値と外観を分離する。採用原画を変更せず、R04作業の成果を重複制作しない。 
実装の効果・起動・実環境の導入は未実施。成果を保存してから正式採用を判断する。

## 09:30 JST｜本人決定：ハイブリッド造形
[制作・再生成契約](hybrid-sculpt-workflow.md)。生成ベース＋局所曲面/スカルプト＋変形用仕上げの編集原本・差分と再現証拠を分ける。T02の入力からT03の独立判定へ接続。原画が似ないのに同じ数式の再調整だけを繰り返さない。
