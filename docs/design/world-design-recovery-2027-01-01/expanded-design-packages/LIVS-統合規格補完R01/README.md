# LIVS 18共通基盤・統合境界補完 R01
2026-12-31 / 設計・人工検証のみ。実装・制作開始承認ではない。

前回の固定版 [統合監査](https://github.com/mereep11001zzz-sketch/livs/blob/0f35b822f35175f9df60f2f538e6560a990ed49f/docs/design/world-foundations-integration-audit-r01/README.md) を親とする追加契約。32章、280詳細度、311範囲、既存18基盤・10設計波・W130 22ゲートを変更しない。旧9補遺と旧検査結果も上書きしない。

## 何を補ったか
- P01〜P13：局所不変条件4件、適用範囲曖昧5件、複数記録境界4件。
- 原本13件をそのまま入力。理由別拒否または証拠待ちを確認。曖昧な5件は、成立する正例と成立しない反例を別にした。
- 追加人工検査は `verification.json`。実際のゲーム、ネットワーク競合、Windows、身体動作、描画、音声、5億規模は未実施。旧760件は独立コピーで再現し全9報告一致。
- これは全I-CONTRACT合格の宣言ではない。検査器は限定境界の設計オラクルであり、全種類・全参照・永続化・並行実行を実装していない。

## 正本と再現
- [統合ルール](integration-rules.md)：新規設計規約と適用条件、責任主体、失敗の扱い。
- [境界結果](boundary-results.md)：13件の結果と確認範囲。詳細は verification.json。
- `probes/` と `schemas/`：前回の人工入力と9補遺＋W101スキーマをそのまま保存。スキーマは型検査用で、旧規格の意味を書き換えない。
- `check.py` / `verify.py`：Python 3・jsonschema・referencing を利用。ディレクトリ内で `python verify.py`。入力は cases/ に生成される（ケースは規格の実世界の物理値ではない）。
- `source-manifest.tsv`：参照原本とハッシュ。欠落参照を自動補完して通過させない。
- `remaining.md`：残課題と設計順。AUTH は未承認。
