# 再現手順
Python 3.12.16。 `uv pip install --target deps -r requirements-lock.txt` で PySDM 3.2.0 と numba、numpy、scipy の厳密版を用意。Matplotlibは環境本体3.10.8。CUDA探索のログはCPU実行の起動時に出るが、CPUバックエンドを明示して実際に計算した。
`python fetch_reference.py` でR11固定原本・外部配布元・インストール済みPySDMのソースハッシュを照合。
`export PYTHONPATH=deps OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1`。
- `python run_sectional_v0.py` は最初の逐次版。時間離散と蒸発根の変更前の原本。保存点7件で中断した実行記録。
- `python run_sectional.py` で64条件、または途中保存から `python resume_sectional.py` で残りのみ。追加引数のデフォルトは変更なし。
- `python box_controls.py`、`python pysdm_box.py`、`python rain_breakup_reference.py`、`python sorting_controls.py`、`python ice_fragment_controls.py`。
- `python bounded_initial.py` は初期指数分布の有限範囲候補9条件と初期化対照12条件。R11由来の元入力を上書きしない。
- `python audit.py`、`MPLCONFIGDIR=.mpl python plots.py`。
時間は世界秒。外部コード・依存パッケージの再配布はしていない。実行ログ、全記録の時系列、指定スナップショット、地上粒子数分布・未解決領域は原本台帳から復元できる。
