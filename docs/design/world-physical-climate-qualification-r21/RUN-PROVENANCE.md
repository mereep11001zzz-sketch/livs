# R21 実行版・診断の由来
- R20-Bの全公開原本を再取得済み復元領域で照合し、変更なしの物理入力と2代表群・一括再構成を再利用。R20の3柱のJSONはハッシュ付きの R20-MATCHED-CONTROLS.json で参照する。
- short-* は予算新方式の初版（moving_column-short.py、R20原本に進捗出力だけを追加して再現したソース）、control-* / matched-* / full-* は moving_column-pre-sweep.py の条件。short-2 はR20-Bと同一の0.625秒600世界秒の再実行を比較。
- rk-* は同pre-sweep版と修正版 rk_cohorts.py。初版はNumbaによるtemp関数型推論のエラーで物理実行に至らず、rk-v1-fail.log と rk_cohorts-v1.py を保持した。修正版は保存エンタルピーから既存と同じ式で温度を求める。2段の中間計算は候補、最終混合は2代表群再構成で保存。リミッタが作動する場合の2次精度は保証しない。
- sweep-* / sweepfull-* は moving_column-sweep1.py（小滴/氷粒の質量比<=0.01のみ連続着氷）。ratio-* / nocollision-* は最終 moving_column.py。追加比境界0.001 / 0.0001は同じ率・凍結熱制限の感度試験。閾値を物理的採用値として扱わない。
- 実行条件は matrix.json（key以外をsimulateに渡す）。progressは60世界秒の地面到達量をログ出力し、状態は各条件完走時NPZで保存。条件途中のログは完走結果に代えない。RK v1のエラーおよび乾雪gamma初期範囲外は保持。
- scheme mapping: collision_scheme 2=旧20% / 3=凍結親指数最小比 / 4=正逆exact pair / 6=指数ペア生存 / 7=100%正値Euler / 8=2代表群SSPRK2 / 9=連続着氷1% / 10=0.1% / 11=0.01%。連続着氷のその他衝突は指数ペア生存。
- 連続着氷の diagnostics[k,2,3:6] は通常未使用の位置を使い、raw/液滴可用/熱制限後の連続イベント数を別記録する。混相diagnosticのraw熱欄は旧通常イベントのみ、連続分の可用・実熱は別集計に反映。これを全raw熱量とは解釈しない。普通の衝突と連続着氷の順序は固定幾何の1段分離であり、実粒子分布の広がり・収集後の幾何変化を正確に積分したと主張しない。
- 数値の絶対誤差/時間刻み基準はGATES-FROZEN.jsonの旧採用値を使用し、短柱の近零降水が絶対床を満たすことを全球またはフル条件の合格に使わない。
