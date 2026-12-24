# LIVS造形技術・スキル再評価 R01（2026-12-24 08:48 JST）
本人の要望：「今モデリングあんまうまくいってないよね」「スキルを探すべきでは？」。原画を再現する造形と細部の品質を改善する。既存Blender MCP、Geometry Nodes、ノード、ボーン/リグ、独自ランタイムの技術を捨てず、原画を読んで造形する工程と検査を強化。正式原画Bの顔・身体・肌/Aの自然な髪、完成モデル流用禁止、Codex Cloud/Persistent方針を維持。

## 1. なぜ値が合っても見た目が悪いのか
DV01 R01・R02で、位置合わせした顔のランドマーク、穴・交差、寸法や断面の計算、原本再読込が改善した。一方、顔の眼窩→まぶた→頬、鼻翼→頬→口、唇→顎、耳の付け根、身体の筋肉/脂肪のつながり等の**面の方向、曲率と量感**が自然でない。点を合わせても面の連続性・光の回り方・立体の奥行は決まらない。原画の観測可能点を合格にしても見た目は別判定。R03の保存中間点 [824ecf5](https://github.com/mereep11001zzz-sketch/livs/tree/824ecf5076c1fa1292054495739ea4feb453c319/docs/design/human-liv-g1-design-validation-r01/dv01) は同じ原画点設定で M32/32、F24/24、監査の対象では指摘なし。ただし同固定版のreview.jpgは未保存のためR03外観未確認。女性推定耳は差36.649px、髪の遮蔽・対応点の違いを明示、誤って耳全体を動かさない。 [独立再集計](../human-liv-g1-design-validation-r01/visibility-audit-r03.json) 。実ゲーム0/115。

## 2. スキル探索の結果（第三者コードは未導入）
|外部候補・一次資料|応用する技術|LIVSの制約・採否|
|---|---|---|
|[Scenario Blender Sculpting](https://github.com/scenario-labs/skills/blob/main/skills/dcc/blender/scenario-blender-sculpting/SKILL.md)、[Expert](https://github.com/scenario-labs/skills/blob/main/skills/dcc/blender/scenario-blender-expert/SKILL.md)| 頭蓋・顎・頬骨の量感と面を形成、粗い段階で比率/回転レビュー、局所の造形反復 | [MIT](https://github.com/scenario-labs/skills/blob/main/LICENSE)。対象Blender 5.2、ライブGUI手段も使う。現行Cloudは4.3.2/headless・GPUなしを前提、既存MCPとAPI確認から始める。実行スクリプトを盲目的にインストールしない。髪・衣服で不合格形状を隠さない。|
|[Scenario Blender Retopology](https://github.com/scenario-labs/skills/blob/main/skills/dcc/blender/scenario-blender-retopology/SKILL.md)| 目・口・関節の閉ループ、辺の流れ、分割後の外形を確認 | MIT。自動全体リメッシュを変形用の最終形としない。個体別の表情/接触/変形を検査、他の人物の形状を移植しない。|
|[Scenario Blender全15専門スキル](https://github.com/scenario-labs/skills/blob/main/README.md)| 造形、UV/ベイク、シェーディング、髪、リグ、アニメーション、Geometry Nodes、照明、ハードサーフェス、転送などの領域の道具立て | MIT、5.2前提。コード・依存・MCP・外部サービスを導入することは別。現行Blender 4.3で使える相当技術を版固定で比較。|
|[Blender Agent Studio Modeling Workflow](https://github.com/ifBars/blender-agent-studio/blob/main/plugins/blender-agent-studio/skills/blender-modeling-workflow/SKILL.md)| 原画角のカメラ固定、対応点・輪郭比較、造形の大きな違いから修正、別角度で奥行を検証、制作段階の証拠 | [MIT](https://github.com/ifBars/blender-agent-studio/blob/main/LICENSE)。現行の投影契約と比較データを活用し、外部ツール名や自動数値・Simsなど別の作風をそのまま適用しない。|
|[Blender Studio Planar Head](https://studio.blender.org/training/stylized-character-workflow/5d3a1bd54bc3ff1bb9513d3e/)、[Head Retopology](https://studio.blender.org/training/stylized-character-workflow/5da058397dfc052a67018c02/)、[Design Sculpting](https://studio.blender.org/training/realistic-human-research/design-sculpting/)| 頭部の骨格・量感・面の読み方、設計造形と変形用トポロジーを分ける | 公式の教材ページ。公開検索で内容概要は確認したが全文/動画視聴・演習を行ったとは主張しない。学習素材のアクセス範囲を守り、講師の完成モデルは利用しない。|
|[Blender 4.3 Adaptive Resolution](https://docs.blender.org/manual/en/4.3/sculpt_paint/sculpting/introduction/adaptive.html)、[Remesh](https://docs.blender.org/manual/en/4.3/sculpt_paint/sculpting/tool_settings/remesh.html)、[Retopology](https://docs.blender.org/manual/ja/4.3/modeling/meshes/retopology.html)| 低解像の形の変更から高解像のDetailへ、Voxel Remesh/Multiresの用途とデータ喪失、変形用の再構築 | 現行版の公式ドキュメント。原本の面/UV/形状キーを壊すリメッシュは作業複製のみ。5.2のAPIの存在を仮定しない。|
|[Blender 4.3 Hair Curves](https://docs.blender.org/manual/en/4.3/modeling/geometry_nodes/hair/generation/generate_hair_curves.html)、[Interpolate](https://docs.blender.org/manual/en/4.3/modeling/geometry_nodes/hair/generation/interpolate_hair_curves.html)、[Attach](https://docs.blender.org/manual/en/4.3/modeling/geometry_nodes/hair/utility/attach_hair_curves_to_surface.html)| 毛根の表面追従、ガイド曲線と補間、毛流れ | Aの自然な髪。彫刻の大きな髪束ではなく細い流れ、毛根/生え方/長さ/密度/クセ/質感を分離。人体の現在造形には先に目を向ける。|
|[JCaraballo blender-character](https://github.com/JCaraballo113/agent-skills/blob/main/skills/blender-character/SKILL.md)、[drjzlyan blender-skill](https://github.com/drjzlyan/blender-skill)| 再現可能な制作スクリプト、部位監査、性能や肌/髪との工程分離 | 前者はメッシュ/数値中心で造形の見た目を別評価する必要。後者はCUDA・モデル重み等への依存を含み現行Cloudで未検証。どちらも完成モデル/画像変換の利用は現方針に合わず導入しない。|

## 3. LIVS専用3スキル：全造形に共通、対象別に選ぶ
[livs-modeling-art-direction](../../../.agents/skills/livs-modeling-art-direction/SKILL.md) はすべての造形で使用。[livs-organic-sculpt](../../../.agents/skills/livs-organic-sculpt/SKILL.md) は有機形状の造形と原画再現、[livs-production-mesh](../../../.agents/skills/livs-production-mesh/SKILL.md) はトポロジー・変形・UV/材質・LOD・転送。担当者数を増やすこと自体を目的とせず、各段階の責務と合否の切れ目を明確にする。実際のCodex Cloudでスキル見つける/使える/造形改善するかは別試験。外部ソースの全文・モデル・コード・依存は取り込んでいない。

**最優先：完成品質を狙うビジュアル工程**
1. 原画、四面、上下面、局所/断面、ポーズと寸法を固定。原画で確認できる面・推定と不可視の補完を別に記述。参照の対応点からカメラを校正し、その後の造形変更は同じカメラで比較。見えない奥行を点の値だけで決めない。
2. 粗密を段階化：髪なし灰色で頭蓋・下顎・頬・眼窩/顔の面と全身の大きな量感→部位の曲面・接続（まぶた・鼻翼・口・顎・耳、手足など）→必要なディテール→材質。各工程で大きな問題を優先し、細部やポリゴン数を増やして隠さない。人体以外は体積・輪郭・面の方向・主要構造・接合・使い方で同じ順を設計する。
3. 数値照合は必要条件。視覚照合では原画角/四面/上下/斜め・固定カメラとライト、さらに別方向の照明の陰影/シルエット/表面法線・曲率・断面を用いる。男性と女性を同一形状のスケール違いにしない。誤差幅内でも目鼻口・丸み/立体の違いは指摘し、修正する。合格目標を形状、材質、照明、表情、服/髪に分ける。
4. 独立レビュー：各部位ごとに何が違うか、原因の仮説、根拠の画像/断面、優先順位、変更箇所・副作用を記録。必要な参考図が欠けるなら生成/補完を提案、一次資料と照合し、原画より優先しない。旧不合格モデルを製品の土台にしない。既存DV01の今の独立形状は検証候補として修正し、合格した証拠を別工程で確認する。変更が同条件で改善しない/退行するなら小パラメータの反復を中止し、原因の工程へ戻って再設計。完成原本が別人に見える場合は材質や髪でごまかさない。
5. 外形が成立してから変形用ループ・骨格、接地/把持、姿勢・瞬き/表情、皮膚/髪/服、材質、LOD/GLB/独自エンジンを検証。部分形状やハードサーフェスは形状と組立の機能試験を対応づける。ゲーム外観・動作・性能・保存は別ゲート。実ゲーム0/115。
[適用台帳](application-matrix.csv) と [起動/品質の評価ケース](skill-evals.csv)をCloudの次の実案件で照合する。数値だけの合格を拒否し、未実施の工程は明記する。全資料画像は各要素に必要なものを揃える。

## 08:52–08:57 JST｜布/髪/柔軟物の専門化と追加OSS探索
[全技術・OSS候補20件と試験17件、専用3スキル](../livs-deformable-physics-skills-r01/README.md)、[Humanoitの固定版ソース/ライセンス調査](../livs-deformable-physics-skills-r01/humanoit-source-review.md)。他の完成モデル・外部重み・有料サービスは導入せず、技術だけ活用。独自エンジンでの実時間物理は技術比較後の検証対象。実物・実ゲーム未合格。

## 09:28 JST｜原画→3D再構築と独立視覚診断の専門候補
[新規2候補と技術選定](../livs-skill-architecture-r01/reconstruction-review-r01.md)。既存3件の責務を保持し、再構築の入力・形状制約、独立レビューの根拠/誤差/退行を専門化。Cloudでの効果は未検証。
