Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、Numba 0.68.1、llvmlite 0.50.0、Matplotlib。
```sh
export OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python box_factorial.py
python pivot_box.py
python compare_projection.py
python moment2_box.py
python rk_controls.py
python run_matrix.py
python run_cohort.py
python audit_r19.py
python summarize.py
python plots_r19.py
```
降水柱の個別JSON/NPZは完走・停止を問わず保存。R18コードを原本として同梱。R19の変更箇所は比較可能。各時間刻みは世界秒。
