# R06-D｜W142実ネイティブ入力・SQLite実証境界

**結論：既存のLIVSネイティブ実行器と、R05権限台帳の試験上の橋渡しには成功。食事等の本番実行接続・権限の統合とは異なる。**

- 参照固定コミット：W142 `3fadb6a0b528159322c16410ca8af8971d62d94c`、R05 `b62db96d7dc31963cdf2af8c50c0469c21696ab7`。W142取得ファイル14件は現在ブランチのGit blob SHAとも一致（W142-SOURCE-LOCK.json）。R05の元データは `ledger05/` にコピー。改変せず利用。
- W142 native C++17 CLIを元のソースからコンパイルし、実際の固定FX01 GLB、標準入力（`--input`）、ネイティブ動作ディスパッチ、永続化、別プロセス再読込を使う。CMakeが環境にないため同じソース・リンク依存をg++で指定。以前の `engine/` プレビューと区別する。
- W142内部の `Scene::player_id`、`peer_id` は `liv:w131-aya`、`liv:w131-ren` で一致。一方、Sceneには食事、椅子、食材、在庫、W131予定の実時間、R05の世界・支店・権限epochおよびSQLite APIがない。Mioも対象外。
- 固定入力 `door A 90 reqR06 aya 0` → `move 1 0` を2回独立実行。tick 2で扉A角90°・revision 1、Ayaの位置(-950,1100) mm。ネイティブ状態再読込は同一バイト。再読込後の同一要求、権限不許可、要求ID衝突の否定例を確認。
- ネイティブ状態・trace・run・geometry・digestのSHAを固定された実プロセス再実行から取得し、R05 SQLiteのA/Bそれぞれに **既存R05予約の試験証跡** として追加。R05命令ハッシュへの証跡SHA結合とSQLite foreign keyにより、イベントと証跡を同一トランザクションで確定。後段故障を注入し原子ロールバック、別接続で再読込・同一要求再送・内容改変を検証。証跡は実動作ではあるが、予約を本番許可する権限は持たない。
- ネイティブのtick 2とR05の仮想時刻23400000000 µsの間に時間換算や予定遂行の関係は一切主張しない。後者はR05既定テスト範囲内の独立入力。扉／移動の実績を食事の実績と置換しない。ネイティブmealコマンドも実際に拒否される。R05の合成完了証跡を水増しせず、各在庫3のまま。証跡はローカル固定試験のもので、認証・署名されたネットワークサービスではない。外部呼出し者から任意の証跡を受け付けるAPIではない。

## 再実行
Linux/g++/OpenSSL開発ヘッダ/Python3+SQLite JSON関数が必要。

```sh
cd contract
PYTHONDONTWRITEBYTECODE=1 python bridge.py
```

`evidence/` のみ再生成。固定源は不変。画像PPMはネイティブが内部に生成するが、本試験では描画評価しないため保存対象から外した（rootのアセット接続検証とは別）。`TESTS.json`, `TRACK-SUMMARY.json`, `evidence/*-ledger.json` とSQLite実DB、native trace、save/reopen出力が検証結果。

## 残課題
1. W142/engineの本番共通行為ディスパッチ、権限照合、時刻、座面・接触、物理食材在庫の共通APIを実装する。
2. 上流の人体・接触・給食入力が実測合格した後に native body evidence と finite stock authority を接続し、シナリオの実績を独立照合。
3. 実機Windows入力・描画・複数プレイヤー・本番永続化・不正耐性はまだ未検証。
4. 既存R05の結果と世界確定・本番承認を変更しない。**production_authorization=false、actual_gameplay=false、actual_body_actions=0**。

## 今回の結果
- 新規34/34、失敗0。独立再実行の成果38ファイルSHA-256一致（SQLite DBを含む）。
- R05原本160件をローカル保存済みR05と照合。R05 manifest記載158件一致、入れ子manifest 2件は元manifest自体に記載されないためローカルコピー一致のみ。W142固定取得14件のGit blob一致。
