# LIVS Codex Cloud 開発基盤

[固定版の検証結果](cloud-verification.md)

このレビュー枝は Reunion R01.04（ad8ae7fc76cc9d3046953b45a46454b97ea799cd）を起点とする環境整備。既存ゲーム・保存形式・試遊配布物は変更しない。R01.04 の入力短押し修正は別件の中断ポイント。今回の検査に含めず、合格としない。

## 専用環境を作る

[公式 Codex Cloud 設定ガイド](https://developers.openai.com/codex/environments/cloud-environments)に従い **LIVS / Private（Only me）** を作成し、GitHubの `mereep11001zzz-sketch/livs` のみ接続する。以下を環境の Install script / Start skill に設定する。既存のデフォルト環境や中断中のタスクを編集しない。新しいクラウド実行時は、デフォルトブランチではなくこのレビュー枝を指定し、実際のSHAを確認する。

- Install script（このレビュー枝がチェックアウトされた状態）: `bash tools/cloud/bootstrap.sh`
- Start skill: `source "${LIVS_TOOL_CACHE:-$HOME/.cache/livs-cloud}/env.sh"` 後、空の出力先を使い `bash tools/cloud/check.sh /tmp/livs-evidence-<固有ID>`。セットアップ時は Bash / Python 3.11+ / curl / unzip / tar / xz と、Blender/Godotの共有ライブラリを確認してから公開（Private）。作品素材はインストールスナップショットに入れない。
- 必要な外向き通信：GitHubのcheckout・公式Godotリリースとその配信先、Blender公式配布先。AIを有効にする場合だけ依存パッケージ・重みの公式配布先を追加。許可がない場合は報告し、勝手に全インターネット許可へ切り替えない。
- 固定：Blender **4.5.3**（Cloudの初期固定。既存の作者原本との互換は別途確認）、Godot **4.5.1 stable f62fdbde1**。公式配布チェックサムを照合してから展開。Win64書き出しを担当する環境だけ `LIVS_INSTALL_WIN_TEMPLATES=1` を指定する（全テンプレート配布は大きいので普段の環境には入れない）。Windows release x86_64だけ抽出し、既存ReunionのSHAとも照合する。
- LTSの更新は固定バージョンを別レビューで変え、同じ検査を取り直す。キャッシュと成果物を公開checkoutに置かない。

## 担当と合流点

| 担当 | 編集範囲 | 合流時に渡すもの |
|---|---|---|
| 統合 | 設計・セットアップ・成果台帳 | 起点SHA、ツール版、合否を統合し一つのレビューへ |
| ゲーム | Godot、専用シミュレーション、配布・回帰検査 | asset ID、メートル、床原点、ゲーム上で必要な部品、衝突・動作の契約 |
| 造形 | Blender原本、画像→3Dの試作、材質・リグ・LOD | 編集原本、GLB、出典・許諾、角度比較、シルエットと可動の検査 |

[Codexのエージェント定義](https://developers.openai.com/codex/multi-agent)に沿い `.codex/agents/` に2担当を定義。Cloudからカスタム定義が見えない場合も、既定サブエージェントに表の担当と範囲を明示して分ける。作業枝や作業領域を分けて同じファイルを同時編集しない。共通契約：Godot取り込み後 **メートル、+Y上、+Z前、床Y=0**、単位と向きの検証、安定したasset ID。Reunionの人物は `game/reunion/HOST.md` と `actors/liv.gd` を正本とし、既存の骨格と衣装・まぶた名を維持。一般素材の試験をM01/F01合格と混同しない。

## 画像から3Dを制作する

- **一枚絵**：まず[TripoSRコード](https://github.com/VAST-AI-Research/TripoSR)／[重み](https://huggingface.co/stabilityai/TripoSR)（MIT）を切替可能なラフ生成器として扱う。形の裏側は推定と記録。顔・四肢・関節はスカルプトと動かせる面の再構成を優先。
- **実寸図・機構・建物**：Blenderで断面や寸法からパーツを作る。建物の遠近は[fSpy公式チュートリアル](https://fspy.io/tutorial/)を援用し、画像から見えない長さは既知寸法と区別。
- **重複する実写の別角度**：[COLMAP公式手順](https://colmap.github.io/tutorial)と[AliceVisionのMeshroom実演](https://www.youtube.com/watch?v=v_O6tYKQEBA)を基に復元。生成した三面図は測定写真として扱わない。
- **顔・髪・人体**：[Snowのスカルプト](https://studio.blender.org/training/stylized-character-workflow/timelapse-sculpting-snows-head/)、[顔のリトポロジー](https://studio.blender.org/training/stylized-character-workflow/live-face-retopology/)、[Hair Assets動画](https://studio.blender.org/training/geometry-nodes-from-scratch/introducing-hair-assets-in-blender-35/)で造形・変形・毛流れを別々に検証。[Blender Human Base Meshes](https://www.blender.org/download/demo-files/)のCC0資産は個別に版と出典を記録。[Z-Anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy)（CC BY-SA）は参照のみ。採用画Bの顔・体とAの髪は個別許可のある非公開入力から参照する。私物を公開Actionsログ・成果物・Gitに入れない。
- **共通出力**：原画、判断済み/未確定の寸法、編集可能な .blend、軽量GLB、同アングルの無彩色比較、回転プレビュー、許諾と変更履歴。形・用途・品質の設定は題材別。窓は開口と当たり判定、カップは穴・空洞・接地、頭は耳・口・瞼・開閉を確認。
- **GPUの採否**：`nvidia-smi` の表示は列挙だけ。Python環境に固定した依存と重みを入れ、許諾済みの公開サンプルを一枚だけCUDAで実行、GLBをBlenderとGodotで開き、型番・VRAM・処理/修正時間を保存する。TripoSRは公式目安約6GB、[TRELLIS.2](https://github.com/microsoft/TRELLIS.2)は公式24GB以上。未対応・不明・通信不可を記録して、先にCPUによる編集・レンダー・取り込みを通す。OpenAIのCloud設定ガイドはCUDAやVRAMを保証していない。GPU付き別ホストの契約や外部への非公開素材送信は、別の承認なく行わない。CPUラフをAI生成合格と数えない。

## 合否を区別する

1. **Linux CPU**：小物の編集原本・レンダー・GLBを実際に生成し、Godotで部品と寸法をチェック。本体Reunionの表示なし世界テストを固定版で別に通す。
2. **Win64書き出し**：非公開環境で既存の `game/reunion/tools/package.py --godot "$LIVS_GODOT" --models <非公開入力> --out <未作成出力先> --commit <SHA>`。配布ZIPのEXE・PCK・BUILD.jsonとモデルの対応を確認。書き出しだけではWindows起動合格にしない。
3. **Windows Cloud実行**：許可済みの隔離Windows環境で同ZIPを展開し、通常起動時の試遊専用セーブ先と再起動、左右のモデル、カメラ、再会イベントを確認する。CIのGUIなし試験と描画・本人試遊を分ける。公開リポのCIには自作公開フィクスチャのみ。WineはWindowsネイティブの代用にしない。
4. **造形品質・GPU**：合格は同条件画像と実機証拠から個別に決める。試験合格と作品採用を分け、未実行を合格にしない。

参照: [Godot公式書き出し](https://docs.godotengine.org/en/4.5/tutorials/editor/command_line_tutorial.html#exporting)／[Windowsホステッドランナー](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners)／[公開Actions成果物のアクセス](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)

GPU機を用意できた場合のみ、別環境に版を固定したTripoSRと依存をセットアップし、同じPython環境で `python tools/cloud/probe_triposr.py --checkout <上流checkout> --out <未作成の別出力先>` を実行する。成功でもまず推論のみ。 

Win64のネイティブヘッドレスを別Windowsクラウド環境で自動化する場合は、信頼済みの非公開ビルドだけを `pwsh -File tools/cloud/verify_win64.ps1 -Zip <zip> -Commit <sha> -Report <新規json>` に渡す。自動検査は試験スロットに隔離され、通常起動の保存とは別判定。
