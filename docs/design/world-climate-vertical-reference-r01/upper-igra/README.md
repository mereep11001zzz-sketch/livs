# WORLD114 | 地球の実観測上空プロファイル（IGRA 2.2）

NOAA NCEIの品質管理されたラジオゾンデの完全観測記録を公式HTTPSから取得し、ZIP CRCを照合。2001〜2020年、固定8観測局（Muscat, Salalah, Kuwait, Doha, Abu Dhabi, Dhaka, Athens, Tateno）を対象に、925/850/700/500hPaの標準圧力面のみ選択。00/12 UTCの名目時刻を独立集計。未観測の圧力面や時刻は補間しない。地球参照であってLIVSの位置、地形、気候を直接コピーしない。

- 公式出典: [NOAA NCEI IGRA version 2.2](https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive) / [データ DOI](https://doi.org/10.7289/V5X63K0Q)。
- [公式 sounding format](https://www.ncei.noaa.gov/pub/data/igra/data/igra2-data-format.txt)、[月平均 format](https://www.ncei.noaa.gov/pub/data/igra/monthly/igra2-monthly-format.txt)を現物保存。個票からの本集計は公式月平均プロダクトではない。
- 観測局現行座標は取得済み公式[station list](https://www.ncei.noaa.gov/pub/data/igra/igra2-station-list.txt)。過去の移転や器材変更は別途 station history を点検する必要がある（更新・均質化は未実施）。
- data-provenance.json に実原本の取得先、ZIP CRC、全原本SHA・サイズ、選択行SHAと圧力面観測件数。個別のダウンロードログは失敗と成功を区別。
- selected-station-records.txt は公式観測局一覧から選んだ正確な行。Doha の標高 -999.9 は欠損コード。
- 原本自体は別の作業領域に保存し、成果物は2001〜2020年の選択圧力面レコード（ヘッダは元のレコード数を保持、選択行のみ入っているため原本と同形式の完全 sounding ファイルではない）。原本再取得と比較集計は extract_igra.py で再現可能。

## 凍結処理
1. 各観測局ZIPはCRCと内蔵ファイル名を照合。年2001〜2020、名目時00/12 UTC、圧力面完全一致、標準レベルの観測値のみを採用。時刻・日・圧力面の重複は最初のレコードのみ保持、除外件数を記録。
2. NOAAの欠損・QA除外コード (-9999, -8888) を値としない。風の出発方位から東向きU=-speed sinθ、北向きV=-speed cosθを計算。風速平均は成分平均から算出する風速と同じでない。T, RH, 露点差, 高度は観測から、蒸気圧・比湿は概算Magnus式で露点差を優先、なければRHを使って算出（NOAA公式 vapr と区別、氷面飽和の別扱い未実施）。
3. 各年各暦月の平均はその月に10以上の該当観測がある場合のみ有効。各暦月の20年間平均は有効な年を等重み。季節DJF/MAM/JJA/SONは平均月の日数で重み付け。3暦月すべてに値がある場合だけ季節数値を出し、各月15/20年以上が揃ったものを比較用カバレッジOK（本プロジェクトの閾値でありWMO公式気候平年値ではない）。低カバレッジも区別して保存するが確定値として使わない。00/12 UTCを混ぜて一日の平均としない。
4. validate_extract.py は選択圧縮原本を読み直し、重複・圧力面・年月日時・SHAを照合。独立計算でU/V/Tの年別月平均を再集計し、全月・季節集計の値と件数を再確認する。湿度推定式の実測検証とは区別する。

## 制約
観測点は局地の大気を代表するが、地域の全地点や広域流れ全体を保証しない。観測局位置・機器・時刻・データ源の変化を均質化していない。年ごとの欠測の偏り、日変化、観測偏りがありうる。下層（925/850）・中層（700/500）とLIVS概念層の対応は物理的な層定義を別に固定するまで暫定。水蒸気量から直接降水量を決めない。上空の実験値が得られても世界気候の合格でも修正係数採用でもない。利用条件: [IGRA data policy](https://cds.climate.copernicus.eu/licences/igra-data-policy)、NOAA引用 DOI 10.7289/V5X63K0Q。ゲーム本体に観測データを埋め込むものではない。

## 実測と再読込結果
全8局で原本を取得できた。計271,606件の標準圧力面レコードから年別月平均88,973行、月別6,912行、季節2,304行を算出。季節の比較カバレッジ合格は1,031行、月別3,345行（欠損・カバレッジ不足を含む全行にフラグ）。year-month-values.csv.gz は元CSVの5,611,194 bytesから1,028,015 bytesへ可逆圧縮、展開一致SHA照合済み。原本SHA・全選択レコードの再読込と独立U/V/T再計算・全月/季節集計確認PASS。図は実数値のみ、低カバレッジは白抜き。欠損・不足を削除せず示す。

代表例（00UTC、DJF→JJA、いずれもカバレッジ合格）: Muscat 500hPa U +19.26→−4.68m/s、Salalah 850hPa U −2.44→+3.49、V −2.25→+2.05m/s、同500hPa U +7.37→−2.97m/s。Abu Dhabi 500hPa U +20.58→−5.00m/s。Tateno 500hPa U +31.40→+10.66m/s。地球全体を季節一様の上層東向き／西向き風で扱わない根拠になる。Salalah夏850hPa比湿概算8.24g/kg、Muscat 7.74g/kg、Abu Dhabi 5.70g/kg、Dhaka 14.67g/kg。Doha季節値は15/20年カバレッジ未達のため正式比較へ流用不可。個別の値・期間・件数はCSVを参照。
