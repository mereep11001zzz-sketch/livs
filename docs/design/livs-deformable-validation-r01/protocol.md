# 設計検証 R01 の試験計画

2026-12-24 JST。起点は `codex/livs-native-engine` の `a29dca5e50356be6a872605d4360dd19feaeaa8f`。保存先は `work/livs-deformable-validation-r01` だけ。対象は新作の試験片と数値実験。人体・完成服の流用、G1、原画、製品コード、実ゲーム0/115の変更は対象外。

## 読んだ基準と担当範囲

[共通ルール](../../../AGENTS.md)、[設計資料集](../README.md)、[共通制作](../production-standard.md)、[Cloud](../../implementation/livs-native-cloud-profile.md)、[エンジン](../../implementation/livs-native-engine.md)、[制作手順](../../../tools/cloud/art_workflow.md)、[技能基準](../modeling-skill-standard-r01/README.md) を適用。技術候補と評価は [柔軟物](../livs-deformable-physics-skills-r01/README.md)、[ソースレビュー](../livs-deformable-physics-skills-r01/humanoit-source-review.md)、[20候補](../livs-deformable-physics-skills-r01/oss-candidates.csv)、[17試験](../livs-deformable-physics-skills-r01/simulation-evals.csv) の固定版に従う。

| 使用したリポジトリ内スキル | 適用 |
|---|---|
| [livs-cloth-tailoring](../../../.agents/skills/livs-cloth-tailoring/SKILL.md) | [布R02](../human-liv-cloth-quant-r02/README.md)の円形試験、地の目、曲げと接触 |
| [livs-hair-groom-dynamics](../../../.agents/skills/livs-hair-groom-dynamics/SKILL.md) | [毛R02](../human-liv-hair-quant-r02/README.md)の表面アンカー、弧長、曲率、ガイドと描画毛 |
| [livs-deformable-physics](../../../.agents/skills/livs-deformable-physics/SKILL.md) | SI、CPU、入力分岐、拘束、状態復帰 |
| [livs-modeling-art-direction](../../../.agents/skills/livs-modeling-art-direction/SKILL.md) | 無地、同尺度多面、接触部と時間変化の目視 |
| [livs-production-mesh](../../../.agents/skills/livs-production-mesh/SKILL.md) | 変形トポロジー、表面対応、原本と検査の分離 |

## 判定方法を先に固定

- SI、右手 Z 上、正面は −Y 側から。円形試料は直径300 mm、台180 mm。同じ形状・質量・重力から曲げだけ変える。上面投影の和集合からドレープ係数を計り、端の折れとたるみを別に記録する。[Petrak ほか 2021](https://doi.org/10.3390/ma14216259) は試験寸法・比較指標の参考。実測布への物性校正は対象外。
- ピン布と障害物、初期に離した二層、接触を切った対照。ガイドは非人体の平板から直毛・カールの長短を下げ、支持移動と風を与える。固定画角の初期・途中・終端、断面、接触の近景、真上と側面、連続図、計算時間、入力と寸法が必要。人物四面・キャラクターの作風・着用・UIは該当しない。
- 初期交差を拒否し、有限性、ピンと根の誤差、最大伸びと侵入、離れ・接触の履歴を調べる。厚さ不足は交差と分ける。接触が起きない例で接触成立とはしない。独立プロセスの原本再読込と、同一条件の再計算を別々に評価する。
- [Macklin・Müller・Chentanez 2016, 式16–18](https://mmacklin.com/xpbd.pdf) に基づく独立実装。時間刻み、反復、分割数、力学入力の要因を分ける。共通時点の保存から同じ入力なら位置と速度が一致し、入力変更後の自由点には変化が必要。失敗条件と観測不能な項目を残す。実測前に性能予算や商品品質の合格線を決めない。
- OS03・04・08を優先。インストール済みの Blender と OS のコンパイラで新規実装する。Humanoit、NeDO、外部キャラクター、第三者のコードや学習資産は使わない。既存のMCPは操作を列挙する。試験専用の固定処理はローカルで隔離し、任意コード、外部通信や権限の追加を避ける。実行環境は [実測値](evidence/environment.json) を参照。
