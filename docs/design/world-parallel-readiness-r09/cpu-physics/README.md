# R09-E3：CPU JoltをW142実行入口に接続できる剛体ブリッジ

R08の隔離試験を変更せず、取得済みJolt CPU固定原本をリンクした C ABI ブリッジ（physics_bridge.h/.cpp）を制作。W142のC++から直接呼び出せる。従来の権限・行為状態・共有時刻・ID・保存の責任はnative側のまま。本ブリッジは物理状態のみ。D担当へリンク済みライブラリとAPIを提供。

## 共通物理条件

- 日用品箱：500×800×500mm、仮質量12kg。初期中心は合成シーン局所(mm) (6000,400,1000)。水平速度400mm/s、重力9.81m/s²、摩擦0.5、反発0、空気抵抗なし。
- 床は実FX01矩形とA/B家具室の共通床面。両家具室全域、扉や人体との直接Jolt衝突はまだ実装していない。物体の固定位置・経路が両配置家具のAABBと扉包絡を避けることを別検査した。
- native 60Hzの1tickで120Hzの物理2ステップ。LIVS世界暦や生体成長速度の変更ではない。Jolt内部はm、接続インターフェースはmm。姿勢はxyzw。rootの独立テストとDの実行試験を分ける。
- 固定形状・同じ初期速度の床接触のみ。箱を人が持つ、押す、家具との実接触、材質実測、汎用物理や製品FPSは未確認。

## 限定結果

19/19。600native tick（1200物理ステップ）を実行し、0〜600の601姿勢・速度が新規場面の逐次再実行と完全一致。7時点のバイナリcheckpointを独立に再構築したJolt世界へ復元して末尾まで比較、全一致。これは信頼済み同一構成データの診断復元APIで、ネットワーク署名・任意バイナリの安全な読込・永続世界全体のセーブを保証しない。D側の実際の状態復帰を別に確認する。

x=6000→6014.662mm停止、摩擦解析停止距離との差1.648mm（固定閾値2mm）、床中心高さ誤差最大0.000620mm。A/Bそれぞれの静的家具AABB最小距離1294.331/2970.823mm。扉包絡1799mm以上。人工的な重複箱を各配置で検出する負対照も通過。点サンプルAABB拒否は真の衝突連成を示すものではない。

9ファイル（601tickのCSV、7checkpoint、判定JSON）の別実行SHA一致。原本はR08のJoltライブラリ（MIT）の固定コミット。SOURCE-LOCK.jsonに原本とライブラリ指紋。実行はCPUだけ、外部計算は無し。既存のW142物理コアを正式に置換しない。

## 再現

`./build.sh`（固定JoltソースとCPU libJolt.aが必要。OSS_ROOTで場所指定、AVX2対応CPU。C ABIの消費側はJoltのヘッダ不要。リンク順ブリッジ→libJolt.a→pthread）
`mkdir -p /tmp/livs-r09-physics; build/probe /tmp/livs-r09-physics > /tmp/livs-r09-physics/pose.csv`
`python verify.py ../../parallel-r08/contract/input /tmp/livs-r09-physics`

TRACK-SUMMARY.json／results/RESULT.json／results/pose.csv／REPLAY.json。正式技能認定・AUTH・全身物理・製品採用なし。
