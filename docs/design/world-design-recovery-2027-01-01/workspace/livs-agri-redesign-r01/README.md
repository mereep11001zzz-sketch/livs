# LIVS 177国農業・食料供給再設計 R01
設計試験。前回の土地・人口・地図・暦・気候感度・物理時間の原本を上書きしない。
再現手順（既存パッケージが同じ親フォルダに必要）:
1. python plan.py
2. python dry_replay.py
3. python dispatch.py
4. python plan.py --seasonal
5. python dispatch_seasonal.py
6. python plan_monthly.py --seasonal
7. python dry_replay_monthly.py
8. python dispatch_monthly.py
9. python dispatch_recovery.py
10. python audit.py
11. python draw.py
全10日別比較の質量収支差0kg。最終候補は月別生鮮計画＋鮮度優先＋余力配送（供給率96.05%）。未成立7,532,032tを残す。気候物理・施設・稼働能力・国別栄養・生態系・実ゲームは未実証。
