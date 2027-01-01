同梱した入力とモデルを同一ディレクトリへ復元後、Python 3.12、NumPy 2.3.5、SciPy 1.17.0、Numba 0.68.1、llvmlite 0.50.0、Matplotlibで実行。
```sh
export OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python rollback_test.py
python run_matrix.py
python audit_r18.py
```
個別JSON/NPZが存在する条件はスキップする。失敗も削除しない。preflight原本は全体コミットの原子性追加前の結果である。
