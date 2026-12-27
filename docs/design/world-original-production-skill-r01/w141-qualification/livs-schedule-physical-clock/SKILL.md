---
name: livs-schedule-physical-clock
description: LIVSの56暦日年を56または365物理日年へ整数・有理数で対応させ、1800/3600秒積分の未処理量を保存・再読込する限定スケジューラ。実気候の品質、ゲームサーバーの永続化や性能は対象外。
---
# 暦・物理の分離スケジューラ（限定認定）
固定した `scripts/clock.py` の `Clock` をAPIとして使用する。SHA256 a527698c926c9e44fc5d8c5ac6ad75c949f1249de19349aaa74ae7f1e97adac2。Python 3.12.16で確認。標準ライブラリのみ。元のLIVS原作コードをそのまま同梱した。
- 暦1年56日、1日86400暦秒。物理年56/365日、刻み1800/3600物理秒以外は対象外。表示昼夜は暦時計から取得し、物理時計の剰余から取得しない。比較用物理年を本編値として勝手に採用しない。
- `Clock(0,0,mode,dt)`, `advance(nonnegative_integer_calendar_delta)` で予定量を設定。返値・`pending()` は実行可能数であり実行済み数ではない。モデルの一歩が実際に成功し、その状態との整合が確認された後だけ `commit(n)`。例外時には未処理数を消さない。
- `state()` で有理秒・季節位相とコミット済み位相を別々に記録する。`save()` と `Clock.load(serialized, expected_mode, expected_dt)` は明示した整数構成で行う。永続化時はモデル側のコミット済み物理秒・stepと照合すること。複数プロセスの原子的保存はこのクラスの機能ではない。
- 前提：公開フィールドを直書きせず上記APIだけを使用。別の暦や刻み、移行、分散・実時間進行は新しい契約と検証が必要。
- 回帰：プロジェクト固定成果の `w141-hydro/clock-validation.json`, `clock-coupled-entry-test.json`、独立QA `w141-qa/lane-hydro.json`、別実課題 `w141-root/clock-coast-reuse-results.json`。コードまたは契約変化時は再試験し、いずれか欠落・不合格なら認定を解除する。
