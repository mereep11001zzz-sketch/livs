# 再現手順
1. Python 3.12、numpy 2.3.5、scipy 1.17.0、matplotlib 3.10.8。R10固定原本・外部データの参照ハッシュを `python fetch_reference.py` で照合。外部ファイルは元配布元から取得し、LIVSの原本とは分離。
2. `uv pip install --target deps miepython==3.4.0 numpy==2.3.5 scipy==1.17.0`。記録した依存版は pip-install.log。
3. R10と同じ conda-explicit.txt から micromamba/create で rte-env を構築（RTE-RRTMGP 0.2.5）。環境構築ログ参照。
4. `OPENBLAS_NUM_THREADS=1 python particle_column.py`、`python particle_controls.py`、`OPENBLAS_NUM_THREADS=1 python sorting_column.py`。world seconds。
5. `MIEPYTHON_USE_JIT=1 PYTHONPATH=deps OPENBLAS_NUM_THREADS=1 python optical_controls.py`。
6. `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 rte-env/bin/python precipitation_radiation.py`。
7. `python audit.py`、`MPLCONFIGDIR=.mpl python plots.py`。
外部 GRIPS テーブルの著者例と RRTMGP の band 定義の一致を確認して使用。元データの再配布・LIVSへの一体化は未承認。全段階において合格・不合格を別記し、数値を調整して合わせない。
