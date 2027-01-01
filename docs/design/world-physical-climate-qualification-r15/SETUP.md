# 再現
Python 3.12、NumPy 2.3.5、SciPy 1.17.0、Numba 0.68.1、llvmlite 0.50.0、Fortran GCC 14.2、Matplotlib 3.10 系。
```sh
OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python local_controls.py
# reference_transport.py は ../compiler の GCC14 を利用する。通常の環境では compiler 変数をローカルの同版 gfortran に合わせる。
python reference_transport.py
python spectral_control.py
python spectral_control_discrete.py # 結果名は同じなので別ディレクトリへ出力
OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python run_columns.py
python crossing_control.py
python audit.py
python plots.py
```
実行済みの全列の時系列・最終粒径状態は column-profiles.npz に格納。元R14の参照値は R14-column-results.json、元のコードは r14_moving_column.py。第一試行のコンパイル障害のログと差分原本、38条件での第一行列・ログ、追加11条件および相全体処理10条件の最終行列・ログを保存。独立試験の保存結果は local-results.json、reference-results.json、spectral-results.json、spectral-discrete-results.json。
