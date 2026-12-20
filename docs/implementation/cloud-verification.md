# Cloud 開発基盤の検証記録 · 2026-12-21 JST

検証したソース: Reunion R01.04 `ad8ae7fc76cc9d3046953b45a46454b97ea799cd`。世界中核・テストの8ファイルはそのコミットのGit blobと照合済み。試験はLinux x86_64の別クラウド機で実施。ユーザーのWindows・停止中のCodex・既存常設版には触れていない。

| 範囲 | 結果 |
|---|---|
| Linuxインストール | PASS。Blender 4.5.3 LTS、Godot 4.5.1.stable.official.f62fdbde1。公開元のアーカイブハッシュを照合。 |
| Blender → GLB → Godot | PASS。CPUで試験用小物の編集原本とPNGを作成。GLBをGodotで読み込み、個別の本体・把手、Y=0と高さ0.16 mを確認。 |
| Reunion 中核 | PASS。216検査、不正入力拒否36件。M01/F01それぞれ216,000 tickと保存復元60回の連続検査。画面・本番アートなし。 |
| Windows向けエクスポート | PASS（試験用小物のみ）。4.5.1の公式テンプレートを照合し、Linuxからx86_64のEXEと別PCKを書き出し。 |
| Win64ネイティブ実行 | NOT_RUN。書き出しとは別。Reunion実モデル入り試遊版の再出力・通常保存・人による試遊もしていない。 |
| 画像→3DのAI | NOT_RUN。検証機でNVIDIA GPUは確認できなかった。Codex Cloudの対象環境の割り当ても未検証。 |
| アカウント専用のCodex Cloud環境 | NOT_PUBLISHED。設定画面へのサインインが必要。既存の環境設定を変更していない。 |

再現: [Cloud開発基盤](cloud-development.md)。固定版で小物のスモーク試験後、テンプレート導入済みの同じ環境で `bash tools/cloud/export_fixture_win64.sh <検証出力>`。別Windows機で起動はしていない。理想的な造形の採用判定ではない。

試験出力の識別: EXE SHA-256 `78ccc576e8f8bffd7ef6ad6f36ebd72a41e609a1052225a55b3407c96ea84065`、PCK SHA-256 `183302210109b8a6ba753af3cac8150fa1fddac9679fde5a972ae17d7a8c6ee6`。
