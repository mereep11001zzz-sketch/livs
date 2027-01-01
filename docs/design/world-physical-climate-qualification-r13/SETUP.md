# 再現手順

R12からコピーした sectional.py, mixed_column.py, r08_hydrostatic.py, GATES-FROZEN.json, MIXED-INPUTS.json はR12アーカイブ同一。Python 3.12.16, numpy 2.3.5, scipy 1.17.0, numba 0.68.1, llvmlite 0.50.0, node 24.24.0, gfortran 14.2.0, matplotlib 3.10.8, Noto Sans CJK JP。外部資料は REFERENCES.json のURLとハッシュを利用。取得はこの成果フォルダと同じ階層の refs/ に再配置。GRIPS tarを展開対象 */data/MIR/*/Rough050/isca.dat に限定。環境の差で寸法・浮動小数計算が違う場合は結果の差を報告。

```sh
# dependencies (unprivileged local install)
UV_CACHE_DIR=../uv-cache uv pip install --target ../deps numpy==2.3.5 scipy==1.17.0 numba==0.68.1
export PYTHONPATH=../deps OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
# exact reference extraction from pinned originals
python prepare_references.py
gfortran -ffree-form -ffree-line-length-none -O2 -fdefault-real-8 -fdefault-double-8 p3_extracted.f90 -o p3_reference
# original trace outputs: these two scripts append JSONL, run in fresh output copy
rm -f trace-results.jsonl parent-trace-results.jsonl
python trace_r12.py
python trace_parents.py
python run_ice.py
python measured_breakup.py
python additional_controls.py
python plots.py
python audit.py
```

R13 geometry candidate loglinear selected after withheld tabulation comparison; ice_model_pchip.py and corresponding outputs retained. To reproduce prior PCHIP results use separate output copy with ice_model_pchip.py as ice_model.py. Actual standalone P3 extraction and calculator only, not full WRF or measured fall speeds. WRF license notice included. GRIPS tables not republished in full; selected 0.55µm numerical geometry and optical data. HW10 calculator independently executed using exact displayed JS function, wrapper only. Laboratory CC BY 4.0 numeric subset with attribution, no claim original file SHA. `audit.py` also runs without numerical packages over archived outputs.
