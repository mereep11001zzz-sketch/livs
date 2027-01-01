Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、Numba 0.68.1、llvmlite 0.50.0。
```sh
export OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python local_controls.py
python preflight.py
python mixed_box.py
python order_controls.py
python run_matrix.py
python audit_r20.py
python summarize.py
python plots_r20.py
```
v1/v2の不成立とコンパイルエラーも原本で保持。矩形格子の60秒前試験は本試験と分ける。全個別JSON/NPZを保存し、全体未達を隠さない。

別候補 R20-B：
```sh
cd batch
python run_batch.py
cd ..
```
