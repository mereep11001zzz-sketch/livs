# 再現
Python 3.12、NumPy 2.3.5、SciPy 1.17.0、Numba 0.68.1、llvmlite 0.50.0、Matplotlib 3.10系。全て世界秒。
```sh
export OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python local_controls.py
python adaptive_box.py
python adaptive_box_wide.py
python run_columns.py
python run_extra.py
python run_ledger_replay.py
python finalize.py
python audit.py
python plots.py
```
最初23条件、指数型の内部刻み・追加物理ケース6条件、R16保存基準不合格の2群0.625秒再実行1条件。保存済み個別チェックポイントが存在するときは初めからやり直さない。全ての状態と60秒間隔の相別・高さ別衝突予算は統合NPZに保存。初回局所の変数未定義失敗も別原本・ログに保存。
```sh
python pack_archive.py
python verify_remote.py <fixed_commit>
```

クラウド接続への備えとして29本の個別生データを固定途中保存 f1e36cc に記録、別取得で49パス・65原本完全一致。最終アーカイブは残るcase-029の個別原本と全設計・分析を収録し、verify_remote.py は checkpoint29 の原本と結合し、全30条件の統合NPZ SHA256と監査JSON一致を検証する。途中保存は完了・採用ではない。
