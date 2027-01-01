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

## 中断復旧と再取得
接続中断前56条件は checkpoint56 固定コミット 99d24a8 に生の各JSON/NPZを保存し、別取得先で125原本を照合。残10条件は resume_after_disconnect.py で再開。最終アーカイブには残10条件の個別原本と設計・実験・監査を保存し、検証時にcheckpoint56の個別原本を結合して finalize.py と audit.py を再実行する。全時系列と状態は再構成された all-column-profiles.npz のSHA256で照合する。途中保存は正式採用・全試験合格ではない。
最終処理は残10条件が完了後に finalize.py、limiter_diagnostics.py、ledger_diagnostics.py、audit.py、plots.py、final_report.py、pack_archive.py を順に実行する。collision_limit_witness.py は実衝突ルーチンの局所反例、performance_control.py は短時間の稼働比較（moving_column_fast.py は全柱には使用していない）。
