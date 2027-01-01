# R10 再現手順

環境はENVIRONMENT.json。R09のGFortran 14.2.0 local compilerの取得・展開方法は固定373477aのSETUP.mdとREFERENCE-INPUTS.json。R09のcompilerを兄弟フォルダ livs-physical-climate-r09/compiler に置く（build_wsm6.sh内のパス）。外部ソースはfetch_reference.py で指定SHA256と照合する。初回v4.7.1 wrapperはCCPP依存を確認したのみ。WRF v4.5.2実行ソースはタグと固定コミットでバイト一致。

pyRTE: R08と同一conda-explicit.txt。micromambaを公式配布先 https://micro.mamba.pm/api/micromamba/linux-64/latest から取得し環境を復元： HOMEを書き込めるフォルダ、MAMBA_ROOT_PREFIXを作業内にし、`micromamba create -y -p "$PWD/rte-env" --file conda-explicit.txt`。実測バージョンはENVIRONMENT.json。外部データはfetch_reference.pyで取得。全計算はOMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1。numpy/scipy/matplotlibはENVIRONMENT.json記載。

```sh
python fetch_reference.py
bash build_wsm6.sh
# 定速版（出力を別ファイルへ保存してから次版）
python mixed_column_constant.py
mv mixed-results.json mixed-constant-results.json
mv mixed-profiles.npz mixed-constant-profiles.npz
python mixed_column.py
python compare_wsm6.py
python reference_checks.py
python phase_latent_controls.py
rte-env/bin/python run_cloud_radiation.py
rte-env/bin/python adaptive_cloud.py
rte-env/bin/python micro_radiation.py
python audit.py
MPLCONFIGDIR=$PWD/.mpl python figures.py
```

出力の精度・計算時間は環境差がある。保存済み全ファイルはrestore_archive.pyで原本一致を確認できる。配布データの利用許諾は各外部参照の原本に従い、外部コード・係数をLIVS本編に同梱しない。
