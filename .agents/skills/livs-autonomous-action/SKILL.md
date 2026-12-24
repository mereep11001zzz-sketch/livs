---
name: livs-autonomous-action
description: Design and implement LIVS's autonomous decision-making, perception, goals, planning, learning, memory and context-aware actions; test individual personality/experience/body-state differences and unfamiliar objects or interrupted actions. For actual world state and saving use the persistent-state skill; does not substitute dialogue prose or fixed character-specific animations for simulation.
---
# LIVSの自律行動・認知・意思の共通制御

[行動契約](../../../docs/design/human-liv-action-contract-r01/README.md)、[人生設計](../../../docs/design/01-human-liv-life-foundations.md)、[技術選定](../../../docs/design/livs-skill-architecture-r01/runtime-action-state-r01.md)を対象に合わせ読む。ヒトリヴ以外も種ごとの知覚・身体・目的・生態の定義に従う。

- 世界の事実、本人が知覚/推測したこと、信念・記憶、目的/計画、実際の結果を別の型で持つ。個性、経験、能力、体調・環境の差で同じ状況に別の判断が生まれるようにする。世界の情報を知らない個体へ無条件にコピーしない。
- 意図・目的→条件評価→候補/予約→実行→観測→選び直し。同じ行為の原語を身体能力と新しい物の形/機能・サイズ・材質・権限へ適応させる。本人とプレイヤー入力/委任は同じ世界の制約を通す。目標に対する理由のない乱数、名前付き専用アニメ、会話文だけの成功を代用にしない。
- GOAP/Utility/BT等は適合する比較候補で、LIVSの状態・物理/行動契約に従う。経路候補は衝突/接触/到達成功とは別、[自然運動](../livs-adaptive-motion/SKILL.md)に実行を渡す。身体や注意、物/資源予約、権限の競合を一貫して解決する。不可能な行為は失敗原因と合法な別手段、協力、中断を返す。現実の武器・危害への転用につながる詳細は含めず、安全な生活行為で技術を試す。
- 学習は行為の結果、成功/失敗、指導、反復・忘却を記録し、既知と未見の場面の応用、無関係な技能への漏れ、身体差/経験差/性格差を別々に変えた因果比較。実際の行動ログ/映像、拒否/中断/再計画、保存復元と同一条件再現を検査し、人工台帳とゲーム合格を区別。遠方簡略でも知識/資源の因果状態を保持。
- コード/AIデータ・評価条件を固定SHAへ保存し、仕様上未決の社会/言語/個体差を推測で確定しない。候補スキルの効果比較は未実施。
