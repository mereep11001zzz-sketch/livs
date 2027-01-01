# LIVS R02並行系統 D — 非 self 参照の明示発行アダプター試験

**状態：設計限定の合成fixture試験。正式世界への適用、実行権限・製品機能・実際の永続化は未成立。**

## 1. この改定の範囲

R01の原本10スキーマ（18基盤の9補完＋W101）、134種、native self必須85種を変更していない。
従来「候補locatorはあるが発行済みidentityがない」と明確に拒否していた49種のうち、代表実証・世界基準の接続に近い14種に限定して、**独立の権威fixtureによる明示発行と原本検索**を実行した。残る35種は従来どおり `ADAPTER_REQUIRED`。本番適格となった種は0/49。85種の既存self経路も本改定で本番資格を得ることはない。

| 種 | 発行主体候補 | locator（原本の必須項目、contextを必ず含む） |
|---|---|---|
| WorldBaseline | 基準世界台帳 | lineage_id / baseline_release_id |
| PlanetGeometry | 基準地形権威 | planet_id |
| ClockState | 共有世界時計 | time |
| ControlLease | 操作権リース台帳 | lease_id / lease_epoch |
| SpatialPlacement | 物理配置台帳 | entity / placement_version |
| FramePose | 座標系台帳 | frame_record / pose_version |
| ComponentSlot | 民生部品設計台帳 | blueprint / slot_id |
| ContactAssessment | 接触測定台帳 | object_a/b / geometry_a/b / pose_a/b / query_kind / start / end |
| Command | 命令記録台帳 | command_id |
| Receipt | 受領記録台帳 | command_id / payload_hash / status / commit_seq |
| CommitEvent | 確定記録台帳 | commit_seq |
| CommitBundleManifest | 確定記録台帳 | commit_event（元の埋め込み原本） |
| Snapshot | スナップショット台帳 | commit_seq / state_hash |
| CheckpointManifest | チェックポイント台帳 | checkpoint_id |

これらは**検索候補**であり、IDではない。元の型にselfを注入せず、元JSONのフィールド構造を保存する。
例：ClockStateの`time`は同一時刻に複数の記録が成立し得る。ContactAssessmentも同一姿勢・区間で繰返す測定があり得るので、衝突したlocatorを先着順で解決しない。発行権威が同一locatorに確実な識別記録を供給できるまで拒否する。

## 2. 原本・権威・参照の流れ

```
既存スキーマ原本（不変）
   ↓ 原本の型・context・ハッシュ確認
外部発行台帳（source_key / exact locator / issued opaque ID / revision）
   ↓ 独立の権威owner・region・epoch・readers・半開の有効期間
Exact reference（world/branch/contract/id/version/revision + kind）
   ↓ 元payloadとそのhash・source_keyを解決
設計限定結果 IDENTITY_RESOLVED_FIXTURE
```

- `build_fixture.py` は合成世界のみ。ID21行を人間可読な明示リストで用意し、authority registry・payload・journal・trust pinの4ファイルを作成する。検索コードはIDを新しく生成しない。locatorやSHA256をIDに変換しない。
- `adapter.py` は外部から供給された固定trust pinと3入力全体の照合から始める。合成試験の整合性固定であって、運用の署名や権威実在性の証明ではない。利用者入力のowner/epochを権威として採用しない。
- exact keyに対する複数発行、同版のlocator競合、同一source_keyに対する複数発行は別の拒否理由。古い版も正確な履歴参照として取得可だが、**最新・有効な操作・確定成果という意味ではない**。
- 権威所有者、世代、地域、世界、枝、アクセス、有効範囲、元型、元context、locator、原本ハッシュが成立して初めて限定結果。参照の権威照会時点は合成単調値で、世界時間や操作時間に直接変換していない。
- ClockState側は世界時間rate 288/37の合成サンプルを保持。半開区間のゲーム操作や予約を実証するものではない（時間設計の実証は並行別系統）。PlanetGeometryの半径は既決設計値の合成例であり、実物の地形原本との結合を証明しない。
- WorldBaselineはdraft、基準原本参照・承認は未解決。ComponentSlotとContactAssessmentは民生戸棚の仮データであり、3Dの接触や実物部品を検証していない。元の内包参照の大部分は旧形状fixtureのまま、個別意味・内包依存の完全解決は対象外。

## 3. 確定因果とスナップショット

alpha/betaの2組を独立に発行。alphaには同IDのpending版とcommitted版があり、旧版を取得できても成果にはできない。確定チェーンは次の条件を個別に確認する。

1. 6種の厳密参照／アクセス・権威・外部発行の解決。
2. 命令ID・要求payload hash、Receipt status / commit_seq、CommitEvent command_id / receipt_ref / commit_seq が一致。命令前の確定を拒否。
3. CommitBundleManifestの埋め込みReceipt/Eventは、それぞれ外部解決された原本と完全一致。
4. 独立ledgerの確定メンバー（exact refsとpayloadのdigest）、権威世代、確定番号が一致。別の正しく発行されたeventでも代用できない。
5. Snapshotのwatermarkだけでは確定帰属を認めない。独立ledgerのcheckpointメンバー、snapshotのrule/time、CheckpointManifestの内部snapshotが一致すること。合成例の単一receipt hashが保存されたreceiptに一致する。
6. 結果は `JOURNAL_LINKED_FIXTURE`、実行・正式権限は常にfalse。

ここで使ったcheckpoint/prefixは**単一確定の合成試験用**で、製品の複数commitのprefix/root、確定bundleの全state deltaや資産の再生、実トランザクション、分散権威移管、リトライ／クラッシュからの復旧を証明していない。commit_seqをidentityにしたり、CheckpointManifestを最新head保証に使ったりしない。

## 4. 再検証・結果

```sh
PYTHONDONTWRITEBYTECODE=1 python verify.py
```

入力や原本を再生成せず、保存済みfixtureのtrust pinで試験する。`build_fixture.py` はfixtureの意図的再作成用であり、本番原本を生成するツールではない。
`verify.py` は全発行行の正対照と1条件ずつ変えた負対照、意図的に矛盾した独立台帳、正しい別チェーンの誤利用、未対応35型の拒否を検査する。既存62境界試験は別の一時ディレクトリに原本を複製して再実行し、元 `verification.json` と13ケースファイルがバイト一致することを検査する。

- 詳細件数・理由分布：`RESULTS.json`（新規実行全件、旧62件完全再現）
- 個別の期待値と実際：`TESTS.json`。
- 49種の現状：`COVERAGE.json`。14/49は合成identityアダプターのみ試験済み、35/49対象外、49/49本番未成立。
- `SOURCE-LOCK.json`：R01独立取得の固定原本50ファイルのサイズとSHA256、R01のpublication manifest hash。今回再利用したコピーを `source/` に保存。原本を編集していない。
- R01の独立取得の固定点は 045a4808c6f22b65d78d3432fd9d71331c80fa60、親指定の後続固定点は de9d5abefe5c826a77a650713f81b01b5f7d2c7e。後続固定点との独立remote照合は統合担当で行う。

## 5. 次の合格条件（未着手）

- 原本とtyped schemaに適合する実世界ID発行権威、署名／承認、世界・枝・版ごとに一意な発行行、観測時点と操作権限を別契約で保持。
- 物理配置／部品／接触評価の各native参照と測定元、世界時計のトランザクション、確定束とsnapshot全prefixに、代表実証の確かな入力原本を接続する。
- 未対応35種の型別発行契約（DesignRef・集約設計値などは実体ではないことを明示し、live IDをそもそも与えない別経路も検討）。
- 実際の永続台帳・再送・再起動・権威移管、同時要求／競合下の権限・在庫・部品状態、完全な因果／履歴再現。既存の13境界試験／134型／全既決事項を再監査する。
- 製品化・実世界運用の承認は本試験とは独立のゲート。今回追加で閉じた製品ギャップ数も認定スキル数も0。
