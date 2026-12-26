# WORLD101｜自然原本・国別台帳・共通世界データ契約の並行設計 R01
2026-12-26 19:18 JST B。固定WORLD100監査（72b30f8fbf833685b3a2dd630f00b53fa539b0ac）に従い、自然データの回収、国別台帳、共通データ契約を独立担当で並行して設計・再検証した。ゲーム/モデル/Codex本制作は開始していない。既存作風、W69–99の候補値、確定方向を維持。

## R｜自然計算原本：22/22 欠損パスを再生成・照合・内容保存
[回収全台帳](recovery-manifest.json)（集約163配列、個別dtype/shape/SHA-256、98固定ソースSHA、当時の比較範囲、W71/W85再検証）。[保存方式台帳](storage-index.json)（22コンテナ、総281,659,368 bytes、9ファイルは元のパス、13ファイルは78個の分割Git blobs）。旧ファイルそのもののコンテナSHAが記録されていないため、過去の圧縮バイト列と一致したとは主張しない。

- 16件は少なくとも1つの当時記録されたdecoded/canonical配列SHAと完全一致（W51、W52、W53、W54×2、W55×2、W57 adjusted、W58 balanced、W59、W60×2、W62、W63 ice、W64、W65 water_overlay）。残り6件は元配列SHA未記録で、W56 temperature-snowmix、W57 moisture ledger/attribution/winds、W63 conditioned-surface/conditional-routing の保存数値/要約/独立検査/再現比較を照合。これらは計算候補の再現であり、現実の観測・正式採用は別。
- W51最高8,500m・最深-10,500m、陸1,632,806セルが一致。W60は別の局所修正版で変更943セル・保存SHA一致。W71既存の3主島/離島局所パッチと合成atlasは変更せず、W60由来入力land/ocean/height/outlet、W71候補land/ocean/height/atlasを全て照合。
- W85はW51全球標高＋W65 water_overlay＋W71パッチを維持。510道路の最大勾配は保存値と510/510一致。W60を誤って全球へ置換すると2件不一致になることを確認。356拠点、510道路、163海路、383鉄道参照、240航空路、61,233経路セル再読取検査で媒体違反・終点不整合0。[W85再照合](W85-readonly-replay.json)。実インフラ・実航行・運行・実ゲームではない。
- 大容量は直接Git blob送信の制限で、4MB未満のlossless partsとして格納した。[分割索引](recovery-chunks-manifest.json)にバイト長/パーツSHA/元ファイルSHAを記録。該当チェックアウトのルートで `python3 docs/design/world-parallel-r01/materialize-recovered.py .` を実行すれば元のNPZパスへ復元する。既に存在する異なるファイルは絶対に上書きしない。W53は実際にGit固定refから5パーツを別ディレクトリに再取得し、元16,125,024 bytes・SHA一致まで確認。全他パーツはGit blob IDの一致と、元のローカルファイルのSHAを証拠とする。全件の別端末での復元再試験は未実施。
- 旧設計原本・ハッシュ記録・地理設定を上書きしない。再現された実データが利用可能になったが、個別の自然条件の採用・新地形設計・実世界物理は別途検証。

## C｜国別台帳：172国域候補の再現可能な仕様・実データ
[国別台帳](../world-country-ledger-r01/README.md)。40の固定原本Git blobを保持し、172候補国域、528需要区、356都市中心、500,000,000人口、236,058,650世帯候補、224組織候補/ブランドIDを保存。14,965件の検査・失敗0。N01〜N30の仮名とP001〜P142の個別固有設定未確定、実首都/人/施設/事業者なしを明記。ミナシロの具体例を格納。
W79が国域へ整数配分した診療需要と、W95が528区へ整数配分して国域へ再集計した診療成分に48国の差（+1 が24、-1が24、全球0）。両版を保存し、統合では別scenarioとして比較のみ。次の統合制度で唯一参照すべき版を決め、古い検査を黙って置換しない。実需要とは扱わない。

## D｜共通世界データ契約：型・状態版・権限・因果
[契約案](../world-data-contract-r01/README.md)。JSON Schema 2020-12、既存12行動レコードとの対応表、担当/引渡し、DesignRef/DesignAggregate/DesignMap、EntityState、時刻/座標、Command/Receipt/Reservation、Inventory/LedgerPosting、権限/事実/知識・CommitEvent、Transfer/Snapshot/Migration/Branch等の契約案。人工61件すべて合格。実プレイ/実際の分散同期/永続化/性能は未検証。

## Q｜統合：国別台帳の設計参照を共通契約へ橋渡し
[橋渡し検査](bridge-validation.json)。172国のDesignRef＋528区のDesignRef（700）、3,132 DesignAggregate（人口・世帯・国域需要・仮接続・W79/W95別シナリオ・未知施設数）を生成。3,832件すべて共通スキーマ検証に合格。未知の実医療施設数172件はnullと理由を維持。W79/W95の診療需要各50mは別シナリオ、足さない。ランタイム実体のデータは0。全章の実装・実運用の証拠ではない。
[橋渡し原本](country-contract-bridge.json.gz)・[生成コード](build-country-contract-bridge.py)・[独立並行作業の統合条件](integration-contract.md)。候補の「同一ID」「出典」「未知とゼロ」「実状態と見込み」を実際の台帳に組み込む最初の設計試験。正式採用には国別の地理/歴史/言語/文化・制度・企業・施設の詳細、実個体/物/場所のID、共通物性・実行/保存/同期・独立試験が必要。次はミナシロ等の代表国で具体化の再現性を検証し、その方法を他国へ展開する設計順を提案。ヒトリヴG2aの外観不合格、実機未合格は維持。
