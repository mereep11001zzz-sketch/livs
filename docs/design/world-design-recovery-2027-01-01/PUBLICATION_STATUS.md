# GitHub原本の反映状況
- 起点: S10（35b2b07cb022a722ff6ee5c31ad7b38c38160f31、W142と32章・18基盤を含む）
- 原本とスキル差分を含む現行 archive head: `2e4bf9c070ded9d0f03c43268ac664523b487cde`
- 保存済み原本546件を取得しバイト数・同一性検証済み。ローカル作業資料954件、展開資料1147件、論理原本台帳2647件をSHA-256全件照合。大容量4原本はハッシュ確認付き分割保存。生成Pythonバイトコード19件は再生成可能なため除外、他の原本除外0件。
- 新規Git cloneのremote treeに対してローカル原本と全ファイルのGit blob SHA-1照合: 2676件、不一致0。別ブランチのスキル相違版368件もSHA一致。
- 実独立取得は代表9ファイル、詳細 [REMOTE_VERIFICATION.json](REMOTE_VERIFICATION.json)。全約2GBの再ダウンロードではなく、新規Git treeの全対象blobハッシュとローカル元バイトの結合照合。
- [DECISION-COVERAGE-AUDIT.json](DECISION-COVERAGE-AUDIT.json) で採用詳細度280/280、範囲311/311、32/32章、18基盤、177国、後勝ち暦、125スキル候補を照合。不一致0・参照欠落0。
- [PUSH-GROUPS.tsv](PUSH-GROUPS.tsv) の全7追記コミットを通常ブランチへ反映済み。既存枝の原本は保持。mainへ勝手に統合しない。
- 検証・制作採用と実ゲーム製品合格は別。次は湿潤大気・海流・海氷の連成設計。GitHubをソースとする。
