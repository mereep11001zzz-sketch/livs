# LIVS｜設計正本・判断・検証証拠の復旧統合 2027-01-01
2027-01-01 JST。これは本編の実装完了宣言ではなく、**以降の設計・実装がGitHubだけから再開できるようにした原本の統合入口**。通常開発ブランチは `codex/livs-native-engine`。旧版・比較用・不合格を消さない。

## 開発の入口
- 32章の範囲原本： [world-player-experiences-r03](../world-player-experiences-r03/README.md)（311範囲行）
- 280件の詳細度の採用回答照合： [world-player-experience-depth-r01](../world-player-experience-depth-r01/README.md)・[監査](../world-player-experience-depth-r01/audit.md)・[詳細度索引](../world-player-experience-depth-r01/depth-index.tsv)・章01〜32
- 18共通基盤： [world-experience-foundations-r01](../world-experience-foundations-r01/README.md) と `../world-execution-contract-f*-r01/`。設計作業の保存点 S10 = 35b2b07cb022a722ff6ee5c31ad7b38c38160f31。WORLD142 = 3fadb6a0b528159322c16410ca8af8971d62d94c はその祖先。
- 旧物理/人体/実行の証拠：[world-playable-foundation-r01](../world-playable-foundation-r01/README.md)（W142までの実証、製品認定ではない）
- LIVSスキル： [skill architecture](../livs-skill-architecture-r01/README.md)、[SKILL-INDEX.md](SKILL-INDEX.md)。スキル登録・試験・正式認定を分ける。
- 設計採用と後勝ち修正：[DECISIONS.md](DECISIONS.md)、[DECISION-ROUTING.tsv](DECISION-ROUTING.tsv)。過去の回答は上記280件監査と採用章本文に紐づく。現在の固定暦は365日・世界日185実分であり、旧56日設計は履歴。
- 世界の詳細原本：`workspace/`。作業フォルダ名を保持し、月次地形・供給・気候モデルと再現スクリプトを関連付ける。回収したパッケージ内の別構成は `expanded-design-packages/`。同名異版は [PACKAGE_VARIANTS.tsv](PACKAGE_VARIANTS.tsv) に記録、上書きなし。
- 原本配布資料：`originals/`。既存の保存済みPDF・画像・モデル・ZIP等を元のバイト列で保存。50MiB超はGitファイル制限と転送安定性のため分割し、`rejoin.json` と `restore_original.py` で完全復元可能。
- [MANIFEST.tsv](MANIFEST.tsv)：全回収入力と展開ファイルのSHA-256・サイズ・所在。 `python verify_archive.py` で検証。 `EXCLUSIONS.tsv` は再生成可能なPythonバイトコード等のみ。 `recovery-summary.json` は回収時点の集計。
- 正式な採用基準と未成立の候補を同列にしない。新しい世界気候は未採用、食料供給98.046098%も旧気候条件下の計画候補に留まる。

## 次の設計・実装の運用条件（本人指示 2027-01-01 JST）
1. 既存のGitHub稼働ブランチ・固定コミット・前段の合格条件を確認。差分作業だけを行い、採用済み原本を勝手に削除や上書きしない。
2. 設計判断、入力・物理条件、編集原本、モデル/コード、根拠、試験・比較、不合格・未確認、ログ・監査、再現方法、引継ぎをGitHubへ保存。LIVS専用スキルも同様。コード、ファイル添付やチャットの報告だけでは完了にしない。
3. コミット後にリモートrefのSHAとファイル一覧・内容ハッシュを確認し、固定リンクを渡す。ブランチ更新未成立なら未反映と明記し、完了扱いにしない。
4. 次の設計・開発へ進む前に採用・検証・未達を更新。設計候補の採用範囲と製品実装/Windows実機・本人受入は分離。
5. 現在の次工程は湿潤大気・海流・海氷の連成と365日全球気候再検証。先に今回のGitHub復旧・欠落監査を終える。

## 復旧結果の照合
[PUBLICATION_STATUS.md](PUBLICATION_STATUS.md)、[DECISION-COVERAGE-AUDIT.json](DECISION-COVERAGE-AUDIT.json)、[REMOTE_VERIFICATION.json](REMOTE_VERIFICATION.json)、[PUSH-GROUPS.tsv](PUSH-GROUPS.tsv) から確認できる。GitHubで開発する際は必要な作業範囲だけを部分クローン/疎チェックアウトすることもできる（履歴・アーカイブは保持、巨大原本を毎回ダウンロードする必要はない）。
