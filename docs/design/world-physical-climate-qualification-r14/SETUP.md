# 再現と原本

起点 GitHub d1631d4（R13）、R12 f795244、R10参照固定。Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、Numba 0.68.1、llvmlite 0.50.0、matplotlib 3.10.8、Noto Sans CJK JP。外部参照の元データ・式・出典・SHA256はR13のREFERENCES.jsonを継承。新たな外部参照コードの実行はこのR14の範囲にはない。R10/R11/R12の保存結果と再計算する列を区別する。

```sh
UV_CACHE_DIR=../uv-cache uv pip install --target ../deps numpy==2.3.5 scipy==1.17.0 numba==0.68.1
export PYTHONPATH=../deps OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python run_columns.py  # 57ケース、完了単位にcolumn-partsへcheckpoint。
python controls.py
python cancellation_control.py
python invalid_state_control.py
python audit.py
MPLCONFIGDIR=../mpl python plots.py
```

v1/v2は53ケース、v3/v4は57予定。v1の初回エラー、v2〜v4の停止・終了前の記録も保存。v1〜v4の完全完走とは称さない。v2以降の旧版は問題修正で中断し、実際に保存済みの列の全時系列・高さプロファイル・最終状態と例外、未完了キーを保存。旧版を再計算する場合はコピー上でmoving_column_vN.pyをmoving_column.pyに、v1/v2はrun_columns_53.pyをrun_columns.pyに置き換え、新しい出力先を使用。v1の前のスモーク試行もmoving_column_first.pyとsmoke.logとして保存。

### 配列定義
各caseキーのhist行は [時刻, 水蒸気, 雲水, 雨, 雲氷, 雪 の列積分質量, 地表液水, 地表氷, 地表粒数, 空中着氷質量, 空中着氷体積, 物理上限外質量, 幾何参照外質量, 下限未満質量, 空中氷質量, 17台帳]。
profileは高さ別 [気温, 5水分類/乾燥空気質量, 着氷質量/乾燥空気質量, 着氷体積/乾燥空気質量]。stateは [液/氷, セル, 区分, 4独立モーメント]。overflow v5 は前4列が物理上限外の [個数,質量,着氷質量,着氷体積]、後4列が数値トレース。v1/v2は前4列のみ。R12からの元ゲートは変更しない。
台帳 L: 0活性化個数、1消失個数、2衝突による純個数変化、3衝突数、4着氷質量、5着氷体積、6氷凝集数、7蒸着・蒸発純移行量、8着氷質量除去、9着氷体積除去、10凍結量、11融解量、12制限された衝突傾向、13雨破砕数、14氷破片増加数、15破砕仕事、16対象衝突エネルギー。

監査は保存結果の再評価と数値台帳であり、全球・独立自然観測の資格試験ではない。
