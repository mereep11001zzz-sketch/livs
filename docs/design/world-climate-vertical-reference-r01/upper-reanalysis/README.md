# WORLD114: Planette公開ERA5圧力面実取得
**実数取得成功、2001年単年の比較サンプル。気候標準値（2001–2020）ではない。** 
固定W113地点23点の緯度経度を維持し、ERA5の0.25°グリッド最近傍を選択した。国全体の平均ではない。850hPa、700hPa、500hPaの実際の東西風 u・南北風 v・気温 t、850hPaと500hPaの比湿 qを12か月分取得して保存。q700は配信元の変数仕様上欠測、補間しない。低圧面が地表より下になる高地地点は参考扱いで、地表気圧による厳密なマスクは未実施。単年値を平年値・LIVS合格に流用しない。

## 復元手順
- Python 3.12、icechunk==2.6.0、zarr==3.5.0、numpy==2.5.5。隔離環境にインストールし、`PYTHONPATH`で指定。依存物そのものは同梱しない。
- 同じフォルダ内のW113固定`sites.json`を使用して `python retrieve-planette.py 2001`。既存の各NPYは再取得せず保存値を使うので、新規フォルダで独立再取得する。続けて `python summarize-planette.py`。
- 公開S3月平均スナップショットID `6YE1Z5DKSY64170PDQ6G`、匿名読取。月平均は日値から作成される配信元集約値。座標/時間、変数属性、dtype、形状を検証した。2001年1〜12月インデックス729〜740（元配列時間の30か月チャンク24）。各変数の元グリッド全体チャンクを読み、固定23点の元float32値だけをNPYとして保存。全チャンクの保存ではない。
- seasonal-sampleは各月の日数で加重。DJF-calendar-year は2001年内の1・2・12月という非連続3か月、季節事例の比較専用。MAM/JJA/SONは連続。
- sample-manifest.jsonに配信元スナップショット、対象点と選択グリッド、時刻、値ファイルのSHA256、decoded array SHA、単位、限界。NPYの配列は各月×固定地点23で一致。季節CSV/JSONは92行。
- U正は東向き、V正は北向き。JJAのU850→U500はARE +1.85→−5.08、QAT +2.95→−3.68、KWT +4.52→+0.23、OMN +1.54→−5.48、Dhofar +4.88→−1.96 m/s。DJF-calendar-yearの500hPa東向きはARE +18.06、QAT +19.14、KWT +19.83、OMN +16.19 m/s。C1-Sの夏のV850 +7.35、V500 +3.31 m/s。これは上層風の単純一律反転または下層コピーを支持しない事例、ただし平年・独立30ゲートの合格ではない。

## 出典
- Planette.ai (2025), Planette ERA5 Archive: https://github.com/PlanetteAI/planette_era5_archive
- AWS Open Data: https://registry.opendata.aws/planette_era5_reanalysis/
- ERA5, Hersbach et al. (2020): https://doi.org/10.1002/qj.3803
- NSF NCAR ERA5: https://rda.ucar.edu/datasets/d633000/
- 配信元指定のCopernicus製品ライセンス、クレジット要。https://cds.climate.copernicus.eu/api/v2/terms/static/licence-to-use-copernicus-products.pdf

## 他の経路
IRI の試行は認証画面へ遷移、APCC公開URLは接続timeout、ERDDAPはtimeout。Planetteの匿名S3リストはHTTP 200、Icechunk v1はリポジトリ形式v2を要求するため不可、v2.6で実配列アクセス成功。旧来Zarr階層の存在も匿名リストで確認したが、二重取得は不要。実取得ログ`icechunk-v2-open.log`・`planette-numeric.log`、HTTPレスポンスメタデータ、README記録を残した。気候計算は再実行していない。
