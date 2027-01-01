# 再現手順
Python 3.12、NumPy 2.3.5、SciPy 1.17.0、Numba 0.68.1、llvmlite 0.50.0、Matplotlib 3.10系。全て世界秒（表示時計とは別）。
```sh
export OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python local_spectrum.py
python local_fixed_capacity.py
python local_weighted.py
python cohort_controls.py
python mixed_parcel_control.py
python run_columns.py
python run_joint.py
python run_collision_free.py
python finalize.py
python audit.py
python plots.py
```
元R15に対し最初の51条件は moving_column_v1.py (最終版の temporal=0/1 は同じ数値処理、jointstatsが追加されただけ)。追加同時解法の10条件と衝突切り分け5条件は moving_column.py + joint_vapor.py。matrices 3段階、各ケースの JSON、時系列・最終状態・端点を統合 NPZ で保存。最初の行列の出力は統合原本から同じキーで再取得可能（別ファイルの重複は不要）。local-weighted は別の局所診断専用であり、全柱未採用。実行ログと各失敗記録も保存。
