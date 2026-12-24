# LIVS Native: 開発エージェント共通ルール

このファイルは LIVS 独自エンジンの作業ブランチに適用する。最初に [LIVS設計資料集](docs/design/README.md)、[共通制作・検証仕様](docs/design/production-standard.md)、[Cloudセットアップ](docs/implementation/livs-native-cloud-profile.md)、[独自エンジンの合格基準](docs/implementation/livs-native-engine.md)、[3D制作標準](tools/cloud/art_workflow.md) を読む。環境や依存が変わる場合は該当する仕様と一次資料を確認し、選定理由・実行結果を記録する。

**現在は制作停止中。** 2026-12-24本人指示でCloud制作・レンダー・自動進行を停止。本人の再開指示までは設計の整理と既存資料照合のみ。[停止記録](docs/design/human-liv-integration-r01/pause-summary-20261224.md)と[頭部比較試験仕様](docs/design/human-liv-integration-r01/README.md)参照。

- **設計資料集を起点にする。** 最新の[共通制作・検証仕様](docs/design/production-standard.md#現行の開発工程本人決定)を優先。必要な設計・画像・比較条件→小規模実物検証→独立レビュー・修正→基礎→部位・機能→組合せ→実ゲーム。試作と本制作を区別し、必要な入力を省かず、確定資料は合格後に集約。別Codex Cloudタスクによる独立再現と実ゲーム検証まで完成としない。旧P0〜P7・旧Godot資料は履歴。
- **起点を固定する。** 作業ブランチと完全SHA、対象原本の版を冒頭で記録。Godot/Unreal/Unityを新ランタイムに持ち込まない。旧版、main、Steam、本番セーブは明示された範囲以外で変更しない。ライセンス未確認の素材・モデル重み、私的原本、機密、ローカルキャッシュは公開GitHubに入れない。
- **公開GitHubを制作の受け渡しに使う。** この公開リポジトリへコミットするファイルは、作業枝も含めて誰でも取得できるものとして扱う。公開権を確認できた制作資料・原画・モデル・描画・検査結果は、Codex Cloud が対象リポジトリのチェックアウトから実ファイルを読める場所へ保存する。まだ非公開の原本、権利不明の参照、個人情報・鍵・セーブ・秘密付きURLはコミットしない。公開範囲の指定は main への統合やゲームの正式採用を意味しない。
- **ファイルは開けるところまで確認する。** 受け渡しには完全コミット SHA、リポジトリ内の相対パス、用途・版を記録する。索引の相対リンクと固定コミットからの取得を確認し、PDF・画像は読み込み、アーカイブは展開検査、Blender 原本は別プロセスで開き直す。GitHubでプレビューできない形式は、ダウンロード先と対応アプリを明記する。サブモジュール、LFS ポインタ、期限付きアーティファクト、外部リンクは、目的のファイル本体が取得できたことを確認するまで合格にしない。リンクだけで済ませず、公開可能な成果物は実ファイルを優先する。公開不可の入力が必須なら作業を止め、置き換えて合格としない。
- **制作とランタイムを分ける。** 全3D素材はBlender MCPで版固定済みの生成・検査処理を走らせるのが基本。Geometry Nodes、制作スクリプト、シェーダーノード、リグ、シミュレーション、手作業の原本を用途別に使い分ける。MCPに任意コード実行を追加しない。同じ設定で再生成できることと、必要な部分だけが変化することをテスト。Blenderで成功しただけでゲーム表示を合格にしない。
- **画像根拠と多方向反復造形。** ヒトリヴを含む全要素の造形は採用原画、既存の適切な多方向参照、寸法・構造を使う。不足角度や局所は追加リファレンス画像を生成・整備し、補完と観測を区別。実原本の正面、左右、背面、上下、斜め、局所/断面を同条件で比較→修正→再比較し、根拠・不合格・完成条件を記録。推測のみ、正面のみ、数値だけで合格にしない。詳細は共通制作仕様。
- **役割と受け渡し。** 造形、骨定義、リグ、材質、ゲーム/ランタイム、検証・配布のオーナーを決める。同一ファイルを並行編集しない。造形・骨・ rig を別のチェックポイントとして保存し、統合前に実物を開き直す。共通仕様の変更は影響先と一緒に検証。制作エージェントと別のチェックで採否を確認する。
- **小さく通してから広げる。** 合格済みの作業は作り直さず退行のみ見る。新規または構成変更時は独自ビルド、保存復元、Blender出力、Windowsの適用される試験を実行。修正箇所だけ再レンダーできるよう入力と出力を分ける。専用シーンを使い、外見の比較は同じカメラ・光・解像度・ポーズで行う。
- **結果を再現できる形で残す。** 中断点、実行コマンド、ツール版、検査結果、レビュー画像・必要な動画・編集原本の保存先を残す。未設定・未実行・失敗・合格を明確に分ける。別Cloudの試験、Windowsの画面なし起動、ユーザーの試遊を混同しない。対象枝にGitHubで保存し、固定リンクから読み直す。
- **起動設定。** Codexの作業を発注する時は利用できる場合、GPT-6.3 AstraのPersistentを明示する。完了条件・止める条件・保存点を一つの `/goal` に入れる。選択できない場合は無断で別モードに落とさない。

優先する試験は「独自エンジンで本当に遊べるか」と「モデル修正が次の試遊版へどれだけ早く届くか」。プロジェクトの要件に不要な大型依存や有料環境は追加しない。

- **UIはLIVSの体験を起点にする。** 全UIの設計・画面・検証は [livs-ui-ux](.agents/skills/livs-ui-ux/SKILL.md) と [全UI共通基準](docs/design/ui-interaction-standard-r01/README.md) を使う。対象・意図・反応の操作性を先に検証、後から独自の見た目を作る。UIの外観不採用と操作試験を混同しない。生成画像を実ゲームの証拠にしない。

- **造形はLIVS専用の形状・外観スキルを使う。** [livs-modeling-art-direction](.agents/skills/livs-modeling-art-direction/SKILL.md) を全造形、[livs-organic-sculpt](.agents/skills/livs-organic-sculpt/SKILL.md) を有機形状、[livs-production-mesh](.agents/skills/livs-production-mesh/SKILL.md) を変形用・製品化の該当工程に用いる。[技術と評価](docs/design/modeling-skill-standard-r01/README.md)。ランドマーク・穴・数値の合格から外観を推定しない。原画、複数方向、面/量感/曲率/接続と独立レビューを先に行う。

- **布・髪・柔軟物は形状・物性・実時間の物理を分離。** [livs-cloth-tailoring](.agents/skills/livs-cloth-tailoring/SKILL.md)、[livs-hair-groom-dynamics](.agents/skills/livs-hair-groom-dynamics/SKILL.md)、[livs-deformable-physics](.agents/skills/livs-deformable-physics/SKILL.md) と [技術候補/合格基準](docs/design/livs-deformable-physics-skills-r01/README.md)を該当作業で使用。Blenderのベイクをリアルタイムゲーム物理としない。毛根・型紙/縫合・物性とゲーム状態を保ち、身体/衣服/毛の接触を実際に検査。

- **スキルは三層で構成する（本人決定）。** [全開発スキル体系](docs/design/livs-skill-architecture-r01/README.md)を参照。共通・担当別・専門技術を組み合わせる。既存の登録7スキルはそのまま使用し、未作成候補を利用可能と扱わない。制作停止の指示を優先し、同じ処理を再実行しない。

- **スキルの採用は実際の比較検証を条件とする（本人決定）。** [評価基準R01](docs/design/livs-skill-architecture-r01/skill-eval-standard.md) と対象の評価ケースを使い、Cloudで発見・実行・品質改善・再現性を区別し、必須条件に退行がないことを確認。未実行や資料掲載だけで正式採用としない。

- **外部技術はLIVS向けに最適化する（本人決定）。** [原画再構築・独立視覚評価の候補技術](docs/design/livs-skill-architecture-r01/reconstruction-review-r01.md)。新規の [livs-reference-reconstruction](.agents/skills/livs-reference-reconstruction/SKILL.md)・[livs-visual-quality-review](.agents/skills/livs-visual-quality-review/SKILL.md) は評価候補（Cloud起動/比較を未確認）。再開承認後、外部ライブラリの導入と採用は事前評価。正式採用と混同しない。

- **全造形の制作方式（本人決定B）**：[ハイブリッド造形・再生成契約](docs/design/livs-skill-architecture-r01/hybrid-sculpt-workflow.md)。プロシージャルを基本に局所スカルプト・曲面制御を併用。編集前ベース/差分/原本/合成・再生成/回帰証拠を保存し、一律のパラメータ変更だけで造形品質を保証しない。

- **スキル・技術の自律改善（本人決定）**：[改善サイクル](docs/design/livs-skill-architecture-r01/continuous-improvement.md)。失敗の因果を分け、技術/スキル/設計入力を改善し、隔離比較・独立再検証・退行確認・固定保存を繰り返す。未観測部分や不可逆・範囲外の変更を勝手に確定しない。改善できない場合は原因と次の成立する方法を記録し、同じ失敗の無限反復を避ける。

- **対象に応じ最適な技術を選び検証する（本人決定）。** [スキル体系](docs/design/livs-skill-architecture-r01/README.md)、[T05/T13/T09専門候補](docs/design/livs-skill-architecture-r01/anatomy-motion-material-r01.md)。共通基準を守り、全技術の総当たりをせず、選定理由と限定比較・性能制約を残す。解剖と個体差、自然運動、マテリアル/シェーディングの新規3候補の定義を使用対象に応じて比較検証する。正式採用は未検証。

- **ランタイムと世界の制作技能候補。** [技術選定・3候補](docs/design/livs-skill-architecture-r01/runtime-action-state-r01.md)。独自ランタイム、個体の自律行動、世界状態の保存・同期を別責務として必要な候補を比較検証。ゲーム/外観・GPU性能/Windows試遊を未実施のまま合格にしない。
