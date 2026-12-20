# LIVS Native Engine Cloud：再現手順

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

## 検証の境界
- 別のLinuxクラウド機で統合コマンドを実行：Blender 4.3.2、Python 3.12.16、g++ 14.2.0。ゲームエンジン依存なしでランタイム、保存、描画、静止GLBの受け渡しに成功。Dracoは任意で未使用。
- 実際のCodex Cloud（GPT-6.3 Astra Persistent）で `cf757b6084aacbb35f664a364533d950556c3c2f` のC++17ビルド・保存・描画・Blender静止GLB出力が合格。二度のPPM/GLBが一致。専用設定の正式登録とは別判定。
- [Windows CI](https://github.com/mereep11001zzz-sketch/livs/actions/runs/50690862857)で同じSHAのWin64ビルド・コンソール起動・描画ファイル出力・保存復元が合格。対話画面とキーボード、配布物の確認は別。
- 静止GLBの受け渡し確認と、独自ランタイムで人物モデルを取り込み、肌や髪を描画してリグで動かすことは別。後者はこのゲートに含まれない。
- Cloud上のGPU、配布用Win64パッケージ、Windows GUI/キーボード実操作、正式採用コンセプトの3D再現度は未検証のまま区別する。

2026-12-21 JST: 統合コマンドで初心点のネイティブビルド、出力照合、既存MCPのリグ/PBR、柵のGeometry Nodes 5ケースを別Linuxクラウド（Blender 4.3.2／g++ 14.2／Python 3.12.16）で一括再検証済み。ランタイム変更 e020417 の[Windows CI再検証](https://github.com/mereep11001zzz-sketch/livs/actions/runs/50692500065)も合格。
