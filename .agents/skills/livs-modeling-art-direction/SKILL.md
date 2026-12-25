---
name: livs-modeling-art-direction
description: LIVSの原画・設計資料をもとに人物、動植物、家具、建築、地形、道具、車両などあらゆる3D素材の新規造形、参照の照合、比較レビュー、見た目修正を行う時に使用。数値やポリゴン数だけで合格させず、同一原本の複数視点と独立視覚評価を通す。UI設計や造形を伴わないゲームコード修正には使用しない。
---
# LIVS 造形のアートディレクション
最初に[全世界スタイルガイド](../../../docs/design/livs-style-guide.md)、対象別ガイド、[共通技術](../../../docs/design/modeling-skill-standard-r01/README.md)、[制作標準](../../../docs/design/production-standard.md)、対象の正本・採用原画を読む。旧完成モデルや外部完成モデルを流用せず、Blender MCPを基本にCodex Cloud/Persistentで制作する。LIVSの中程度スタイライズドと参照に沿った素材表現を維持。採用画像を正本、言語を再現・判定のルールとする。対象別の未承認見本は候補のみ。既存の画像・仕様を先に確認し、不足だけを用意する。新規実行には本人承認が必要な停止状態を守る。
1. 原画の観測/推定/不可視を明記し、四面/上下/局所/断面/寸法/状態別の不足を台帳化。必須の参考図は用意し、推測だけで決めない。カメラは原画の位置合わせ後に固定。
2. 大きな形・寸法・主要面・構造/接合・余白を確認してから複雑な細部を増やす。別角度を犠牲にした正面の補正をしない。灰色形状で問題を露出させ、ライト/シェーダーと独立に確認。
3. 同じ原本・カメラ・ポーズ・ライトの比較と、補助角度/光の方向を用いて面/曲率/量感/輪郭/局所をプレビューする。ランドマーク・IoU・寸法・穴の計算は視覚の代用でない。各不一致を「場所、根拠写真/断面、原因仮説、修正する工程、検査」に記録する。
4. 不合格は候補を保存し局所/主要形の問題を先に直し、同条件で再検査する。退行は理由を説明し別候補と比較。類似した失敗を繰り返す時は入力または造形方式へ戻り、推測で反復しない。本人の途中承認は不要な範囲で継続、最終採用と実ゲームは別。
5. 有機形状は [livs-organic-sculpt](../livs-organic-sculpt/SKILL.md)、製品トポロジー/変形は [livs-production-mesh](../livs-production-mesh/SKILL.md) を該当段階で併用。一次資料・版とライセンスを確認し、未承認依存を追加しない。完成図・比較・編集原本・再現処理・試験を固定SHAへ保存する。未検証は合格と記載しない。

- Consult the [whole-project Blender and Nano technique mapping](../../../docs/design/livs-skill-architecture-r01/README.md) when relevant. Load only the matching discipline for an authorized task, not every upstream instruction; keep LIVS accepted art, original-reference evidence, distinct asset/individual identity, function, editable originals and independent review. Upstream workflows, fixed proportions, engine presets and asset budgets are candidates, never substitutes for actual evidence.

顔・頭部の詳細造形に限り [顔の局所凹凸・接続の詳細工程](../../../docs/design/human-liv-individuality-r01/vr01-vr02-reference-r01/face-relief-workflow.md) を参照。採用原画に合わせる色付き参照と灰材の形状確認を分ける。単独の生成画像は実3D・実断面の証拠ではない。
