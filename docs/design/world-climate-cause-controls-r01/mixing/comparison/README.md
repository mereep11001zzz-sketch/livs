# WORLD110｜大気の対称混合・G01季節風の独立比較

W109固定 aa8ecba2129afb25c3882a1d97a33017a1e7f6af のL地形・W54海洋補正・W57の地理経路・W58の全規則を保持した3モデル年×4季×128ステップの全球再計算。W109コードblob f64c8c928bf1782b745256e750aaab89a2d49837 をパラメータ化し、基準再走、4近傍の対称混合のみ0、G01季節風加算のみ0、両方0を比較。東方季節風・一般風・極域対称混合・2回の移流は維持する。国別降雨目標を計算式に注入しない。L再走21配列の完全一致: True。

|条件|旧17地点|旧5対比|ARE年雨量|QAT|KWT|OMN|PSX|
|---|---:|---:|---:|---:|---:|---:|---:|
|baseline-replay|17/17|5/5|1268.2|333.8|156.1|1464.9|429.6|
|diffusion-zero|16/17|5/5|1290.8|309.3|144.1|1448.9|407.8|
|monsoon-zero|14/17|4/5|704.5|318.5|150.1|494.7|376.4|
|both-zero|14/17|4/5|725.0|313.0|148.3|484.1|364.5|

降水単位mm/model year。地形/海流の再比較なし、実際の降水観測値・ゲーム日換算・資源供給・正式自然採用の証拠ではない。単独の感度と交互作用の測定値はreview.jsonに保存。旧判定を破る条件は修正候補とせず、原因感度としてのみ比較する。

再現: W110_DIFFUSION=.035 W110_MONSOON_SCALE=1 W110_ORO_SCALE=1 W110_OCEAN_EVAP_SCALE=1 python build-controlled-climate.py W58 SHARED OUT L_OCEAN_NPZ OLD_W58_NPZ SHARED/L-from-C-height-patch.npz。対象の環境変数だけ変える。次にpython compare-controls.py RUN_FOLDER SHARED W109_L_CLIMATE_NPZ。各runのレビューと5新国・低地高地の値を保存。
compact NPZには4ケースの新陸31755セルに対応する季節降水（元は300×600粗格子値、float64）及び全世界年降水（可視化float32）を保存。完全気候配列は再現用ローカル成果で、未採用案の巨大重複ファイルをGitに保存しない。
