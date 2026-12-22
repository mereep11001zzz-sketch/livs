# LIVS Native Engine Cloud：再現手順

制作開始は [LIVS設計資料集](../design/README.md) と [共通制作・検証仕様](../design/production-standard.md) に従う。以下の既存スモークと試遊結果は技術基盤の検証であって、次の体験や造形を合格にするものではない。

このプロファイルは LIVS 専用。既存の Godot 版プロファイルを変更しない。起点は GitHub の `codex/livs-native-engine`。検証報告は必ず実行した完全 SHA に固定する。

## Codex Cloud
- 対象リポジトリは `mereep11001zzz-sketch/livs` のみ、本人専用。権限の拡大、秘密情報の追加、外部ダウンロードを必須にしない。
- Linux 開発機の前提は Bash、C++17 コンパイラ（現行検証は g++）、Python 3、Blender。CMake/CTest が揃う場合は利用し、なくても組み込みの g++ 経路で動く。既存のインストール済みツールを使い、版を記録する。
- Codex への起動指定は **GPT-6.3 Astra / Persistent** を優先し、利用可能な起動 UI または起動引数で明示する。対応画面では `/goal` で開始し、到達条件・中断時の記録・終了条件を入れる。この手順はアカウント全体で設定が固定されたことを意味しない。Persistent が通らない場合は黙って別の思考モードへ落とさない。
- リポジトリ直下で `bash tools/cloud/native-development.sh "$(mktemp -d)"`。同一コマンドでネイティブビルド、ワールド・衝突・保存・再読込、CPU描画、ステージ別ログ・成果物照合・CPU計測、Blender GLBと不正データ検査、MCP経由の造形・ボーン・リグ・PBR・Geometry Nodesの再生成を確認する。出力は新規作業領域。公開準備やゲーム本体の自動再開は行わない。
- Windowsは [独立したCI](../../.github/workflows/livs-native-win64.yml) として管理する。GitHubの保有するジョブの終了ステータスとログを確認する。CIのコンソール検査は、ウィンドウの操作性、見た目、ユーザーによるプレイを証明しない。

- 造形は [Blender MCP＋プロシージャル制作](../../tools/cloud/art_workflow.md) を標準とする。形状、骨、リグ、シェーディングは編集可能な別工程として保存し、独自ランタイムとは GLB 等の明示した契約で受け渡す。標準化の決定を、Geometry Nodes の自動検証やMCPの常設登録が終わったこととは見なさない。

## 新規 Cloud プロファイルの最小設定

登録名は `LIVS Native Engine Cloud`、公開範囲は本人だけ。既存の `LIVS Cloud` をリネームしない。対象リポジトリは LIVS のみ、ネットワークの追加開放・SSH・外部共有・HTTP公開・秘密情報の追加は基本設定に含めない。ゲームエンジンや外部モデルのダウンロードを初期設定に含めない。

Install script は環境にあるツールの確認だけを行う。Blender、Python、C++17 コンパイラがなければ、不足を表示してからサポートされる範囲で整える。Start skill はこのブランチの `AGENTS.md` と指定された検証SHAを起点に、新しい出力ディレクトリで統合スモークを実行する。Cloud の初期 checkout が `main` の場合は作業を開始せず、指定枝を隔離して確認する。環境の登録・新規チャットからの選択・テスト実行はそれぞれ別の確認項目。

## 一括検証で生成される証拠

- `build/native-evidence.json`：ビルド方式・環境・結果、段階ログ、出力のチェック値。 `python3 -B tools/cloud/native-evidence.py verify <build-dir>` で出力の消失・改変を拒否できる。CPUの合成シーンで出した時間は実ゲームのFPSに読み替えない。
- `mcp-rig.log`：小型フィクスチャを既存MCPで造形し、名前付き2ボーン、ウェイト、曲げ量、材質、スキン付きGLBの出力を順に試験する。Godotは起動しない。
- `mcp-geometry-nodes.json`：柵の基本、同条件での再生成、高さ、本数、間隔の5ケース。同じ形状の照合、保存した `.blend` の再読込、GLB 5件、範囲外・任意コード欄・上書きの拒否を確認する。柵の結果で植生、髪、人物、布まで通ったとは扱わない。

## Blender MCP を Codex に登録

信頼済みの LIVS チェックアウトでは [プロジェクト設定](../../.codex/config.toml) で `livs_blender` を stdio 登録する。リポジトリ直下から起動し、`codex mcp get livs_blender --json` で設定を確認する。ホスト側の信頼設定をこのリポジトリから強制しない。公開URL・トークン・アカウント全体の設定変更は不要。[OpenAI公式の登録ガイド](https://developers.openai.com/codex/mcp)

- プロジェクトから Codex CLI が登録を読み取ることを確認した。
- 隔離したCodexアプリサーバーが、同じ定義で Blender MCP プロセスを起動し、柵の生成・検品・出力を含む10ツールを列挙した。
- 実行側は stdio の造形/骨/リグ/PBR/Geometry Nodes スモークで確認した。Codex の管理されたCloudチャットでネイティブツールとして出現・呼び出しできるか、再利用する専用Cloudの正式登録とは別の判定とする。

## 独自エンジンでの人物プレビュー

`8f80322514d609b55c5576ccb16c9771beb86d2c` は、独自CPUレンダラーが別々に作った合成男女GLBを読み、両方のスキニングで画像が変わることをLinux Cloudで確認した起点。アセットは [生成元と出典](../../tools/cloud/art/native_people.md) に記録。これらは制作承認を求めるモデルではなく、私的コンセプトや過去の原本は同梱しない。cgltf はGLBの読み取りに限定（MIT、[同梱ライセンス](../../engine/third_party/cgltf-LICENSE.txt)）。

Win64試遊はCIの成功後、[PLAY.txt](../../engine/fixtures/PLAY.txt) に従って別フォルダへ展開。1/2で切替、WASDまたは矢印で移動、Escで終了する。通常起動ではセーブを作らず、旧版を上書きしない。CIは画面なしの描画に加え、通常のWin32ウィンドウにテスト入力を送り、両方が動いたかを確かめる。これは本人のキーボード試遊、採用コンセプトの再現、製品品質の歩行・髪の合格とは異なる。

## 検証の境界
- 別のLinuxクラウド機で統合コマンドを実行：Blender 4.3.2、Python 3.12.16、g++ 14.2.0。ゲームエンジン依存なしでランタイム、保存、描画、静止GLBの受け渡しに成功。Dracoは任意で未使用。
- 実際のCodex Cloud（GPT-6.3 Astra Persistent）で `cf757b6084aacbb35f664a364533d950556c3c2f` のC++17ビルド・保存・描画・Blender静止GLB出力が合格。二度のPPM/GLBが一致。専用設定の正式登録とは別判定。
- [Windows CI](https://github.com/mereep11001zzz-sketch/livs/actions/runs/50690862857)で同じSHAのWin64ビルド・コンソール起動・描画ファイル出力・保存復元が合格。対話画面とキーボード、配布物の確認は別。
- 静止GLBの受け渡し確認と、独自ランタイムで人物モデルを取り込み、肌や髪を描画してリグで動かすことは別。後者はこのゲートに含まれない。
- Cloud上のGPU、本人のWindowsキーボード実操作、正式採用コンセプトの3D再現度は、別途合格した記録があるまで未検証のまま区別する。

2026-12-21 JST: 統合コマンドで独自ランタイムのビルド、出力照合、既存MCPのリグ/PBR、柵のGeometry Nodes 5ケースを別Linuxクラウド（Blender 4.3.2／g++ 14.2／Python 3.12.16）で一括再検証済み。ランタイム変更 e020417 の[Windows CI再検証](https://github.com/mereep11001zzz-sketch/livs/actions/runs/50692500065)も合格。

2026-12-21 JST: [Windows自動操作試験](https://github.com/mereep11001zzz-sketch/livs/actions/runs/50693577868) で `8f80322514d609b55c5576ccb16c9771beb86d2c` のネイティブEXEを起動。Win32ウィンドウの表示と描画、Dで最初のモデルが移動、2で別モデルに切り替え、Wで二体目が移動し、各入力後にフレームが変化することを自動試験で確認した。外部Visual C++再頒布ランタイムのDLL依存なし。試験用ZIPと版・ハッシュの控えの生成に成功。GUIの自動試験は実物のウィンドウ入力経路を通すが、本人の試遊ではない。

2026-12-21 JST: 別の実際の Codex Cloud タスクでプロジェクト設定付きの `b275b20ed850c5e96b2fa0636fcb499c37f625f9` を確認。`livs_blender` 10操作は設定にあり、隔離アプリサーバーでの検出および直接stdioの試験とは別に、管理されたCloudタスクのツール一覧に `livs_blender` は現れず、ネイティブ呼び出しは確認できなかった。本人専用の新規 `LIVS Native Engine Cloud` は保存できていない。旧 `LIVS Cloud` は無変更。作成入口が利用できる場合は [公式手順](https://learn.chatgpt.com/docs/environments/cloud-environments) に従って本人専用で別登録し、新しいプロファイルを選んだタスクで操作を1件実行するまで合格扱いにしない。
