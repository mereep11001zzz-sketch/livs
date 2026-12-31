# WORLD108｜177国の設計台帳と地理候補IDの確定

WORLD107の5地域独立国案をユーザーが選択したため、**177国を以後の設計数の基準**とし、WORLD106の保留形状を同一セルのまま候補国IDへ移す。国境・首都位置・実人口・現実の政治的地位の採用ではない。元の設計データは固定コミット `cf3abd30e421bc55b65c8f9bdc6d8bc75b6976e3` に保存したまま。

## 新規ID
|国ID|グリッド指数|地理参考|架空国名|首都名候補|W106旧保留コード|セル|面積 km²|人口参考予算（未採用）|
|---|---:|---|---|---|---:|---:|---:|---:|
|P143|175|オマーン|サーヴェル Savel|ミルハーン|264|2,954|12,889.257|243,072|
|P144|176|アラブ首長国連邦|ラデーヴァ Radeva|ザルミーア|260|780|3,403.392|505,626|
|P145|177|クウェート|タルミール Talmir|アズレフ|262|137|597.775|225,386|
|P146|178|カタール|カディーム Kadim|ハディール|261|125|545.415|144,673|
|P147|179|パレスチナ地域|テルマリス Telmaris|ミルダラ|255|47|205.076|243,422|

旧172国のID・指数1〜172、特殊指数173/174は変更しない。W107-NATION-OMNなどは旧案への参照別名として保つ。全4,043セルのみ指数と割当状況を切り替え、陸海・位置・標高に変更なし。旧172国に紐づかない697セルは未割当のままとし、パナマ地理参考の545セルを含む8種の保留数値ラベルを保つ。

## 数値名前空間
W106では参照コードの一部に175〜179が一時割当されていたが、いずれも実グリッド内セル数0。今回W108で175〜179を新国の安定指数に使うため、旧デコーダを流用してはならない。W108グリッドは専用の `numeric-namespace-contract.json` で対応づける。実在する未割当の旧数値ラベル181,208,209,252,282,333,334,339は数値・セルとも保持、新規保留ラベルは今後1000以上の別範囲とする。割当状態値3はW108の新国設計候補のみで、法律・主権・最終国境の確定を意味しない。旧割当状態値2はW108には残っていない。

## 人口・都市の扱い
W105の都市人口3.5億・農村1.5億・合計5億のグリッド原本は変更していない。旧172国のグリッド上総数は個別に照合済み。397拠点ID・位置・所属も照合済み。新国の旧W105グリッド人口・拠点数は表現済み対象がないため0だが、実人口・市街地容量・自然25%入力は未検証なのでnull。W107の参考予算計1,362,179人は別欄であり人口総数に加えず、後で自然・供給・都市網を照合して世界5億の中で比較配分する。旧グリッドと旧拠点を維持したまま新しい位置・住民を勝手に生成しない。

## 成果
- `new-country-stable-mapping.json/csv`：5件の候補国・以前の別名・比較基準。
- `country-ledger-177.json/csv`：全177件の設計候補国台帳、旧人口と新予算を分離。指数173/174は国家行に含めない。
- `territory-remap-sparse.npz`：4,043セルのrow、col、変更前後指数・状態。
- `territorial-allocation-candidate.npz`：候補全グリッドの陸・領域指数・割当状態。
- `numeric-namespace-contract.json`：名前空間契約、保留ラベルと旧版の衝突防止。
- `build-ledger.py`・`validation.json`：再現手順と218件全合格。旧人口グリッド・旧ID・拠点、全セル・保留・再読込照合。設計検査のみ、実国境・機能・ゲームは未検証。

## 再現
固定コミットから以下のbasenameを入力フォルダに取得（sha256はvalidation.json）。
- `docs/design/world-coastline-repair-r01/ledger/final/{territorial-allocation-candidate.npz,stable-country-ids.csv,source-mapping.csv,added-components.csv,stable-id-mapping.json}`
- `docs/design/world-urban-supply-review-r01/{global/hubs.json,population/population-candidate.npz,population/country-grid-summary.csv}`
- `docs/design/world-restored-region-comparison-r01/countries/recommended-country-candidates.json`

`python build-ledger.py --source <input-folder> --out <output-folder>`
