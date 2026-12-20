# LIVS制作チームとBlender MCP

関連: [Codex Cloud開発基盤](cloud-development.md)・[固定版検証の記録](cloud-verification.md)。プロダクト側の承認者（けーくん）と、進行・統合を担う親エージェントを分ける。役割定義は `.codex/agents/` 。この枝のコードを保存してもCodex Cloudのアカウント設定やMCP登録が自動的に変わるわけではない。

## 役割と納品

| 担当 | 仕上げるもの |
|---|---|
| 造形 | シルエット・厚み・トポロジー・UV。採用画と複数方向で比較し、画像にない面は推定と記録。 |
| ボーン | 支点・親子・軸・名前・基準姿勢・接続ソケット。契約が固まってからリグ担当へ。 |
| リグと動き | ウェイト・制約・補正・動き。無変形時と曲げた時を比較し、制御リグと書き出し骨を区別。 |
| シェーディング／ノード | 面・肌・髪・布のノード、PBRと色空間、テクスチャ、焼き込み、負荷。Blender原本とGodot用を分離して同条件で比較。 |
| 専用シミュレーション | 世界時間・個体ID・予定・保存。アートなしでも検査可能にする。 |
| Godotゲーム | 操作・カメラ・シーン・接触・インポートと配布。仕様に合わせて統合。 |
| QA | 造形、接触・変形、入出力、配布版の差異を独立判定。自動試験と本人レビューを混同しない。 |

初期は造形・材質の見本・ゲームまたは中核を並行、**実アセットのボーン→リグ→変形試験→書き出しは順番**。役割は常設するが全員を毎回起動しない。まず最大3担当を並行し、同じ.blendやGodotファイルを複数人で編集しない。統合者が資料版、部品名、座標、入力SHA、出力、次の担当、合否を1枚に残す。戻すときは最後の合格原本から差分だけ直す。

### シェーディングとノードのレビュー

- 原本に名前付きのノードと制御値を残す。まず無彩色の造形、次に同じ照明の材質見本、最後にGodot上の実表示。Blenderで美しく見えるだけでは通さない。
- 色テクスチャと粗さ・金属度・法線の色空間を明記し、UV境界・スケール・繰り返し・髪の透過を点検。材質・頂点・テクスチャの予算は対象距離と実測に基づき別途決める。
- 実行版へ渡らない手続きノードは、承認した材質だけPBR用に焼くか、Godotで同等表現を作る。元ノードを消して置換しない。焼き込み画像・カラープロファイル・エンジン上のスクショを別に保存。
- 今回のMCPで自動検査するのは試験素材の **Principled BSDF、ベース色、粗さ、金属度の引き渡し**。髪・肌・布・Geometry Nodesの本番品質とあらゆるノードの焼き込みは対象外、未検証。

## MCP（初版）

`tools/cloud/mcp/server.py` は同じクラウド実行機の標準入出力（stdio）だけで動く。任意のPython実行や公開TCP/HTTPエンドポイントは提供しない。ツールは固定のBlender処理だけ。作業フォルダは `LIVS_MCP_ROOT` 、Blender実行ファイルは `LIVS_BLENDER`。共有する場合も限定された非公開作業場所を使う。原本は上書きせず、次の工程で別ファイルに保存。同一IDの既存成果は置換しない。

1. `model_blockout`: 技術試験用の可変長メッシュを作る。
2. `define_bones`: 支点と親子を持つ2ボーンを追加。
3. `bind_rig` → `inspect_rig`: ウェイトと曲げ動作を実際に確認。
4. `shade_pbr`: 編集可能なPBRノードを追加。
5. `export_glb`: 変形を再検査してGLBにする。`inspect_approved` は許諾・信頼確認済みで担当者が `<asset_id>/approved.blend` に置いた原本を読み、骨格とメッシュ台帳だけを返す。外来の .blend を無検査で渡さない。

`LIVS_BLENDER=/path/to/blender LIVS_GODOT=/path/to/godot python3 tools/cloud/mcp/test_stdio.py` でMCPを実際に呼び、パス拒否・上書き防止からGodot取り込みまで確認する。[Codex MCP公式案内](https://developers.openai.com/codex/mcp)に沿った明示登録用の `tools/cloud/mcp/client.example.toml` を用意。Codex Cloudの利用環境でstdioの接続先が使えるかは `/mcp` のツール表示と1回の実呼び出しで別途確認する。Web側でリポ設定が読まれない場合、まず同じCloud作業機からstdio検査を実行し、グローバル設定変更や公開エンドポイント作成はしない。

参考: [MCPのstdio仕様](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)、[Blender glTFの材質・アニメーション](https://docs.blender.org/manual/ja/4.5/addons/import_export/scene_gltf2.html)、[Codexの担当定義](https://learn.chatgpt.com/docs/agent-configuration/subagents)。

2026-12-21 JST: 別のLinuxクラウド検証機のBlender 4.3.2とGodot 4.8でstdioの実呼び出しを確認。60頂点のウェイト合計と35°曲げ、GLB上の骨階層・アニメーション・PBR値の読み戻しを確認。Codex Cloud自体のツール登録、Windows実行、本番モデルの品質は未検証。
