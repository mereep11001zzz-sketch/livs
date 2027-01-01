import pathlib,json
p=pathlib.Path('.');a=json.load(open('audit-results.json'));rows={r['key']:r for r in [json.load(open(f)) for f in p.glob('parts/*.json')]}
f=lambda k:rows[k]['ground_total']
old={r['key']:r['row'] for r in json.load(open('R20-MATCHED-CONTROLS.json'))}
sc=a['scopes'];npass=sum(v[0] for v in sc.values());nfail=sum(v[1] for v in sc.values())
lines=["# LIVS 全球気候物理適格性 R21｜衝突個数制限・剛性・時間積分",
"2027-01-02 JST。R20固定コミット 6a8cab3c2d0afbf256ea5150c1b2344a59d3b1e4。R20-B一括再構成・2代表群・物理入力・合格基準を維持。今回の成果は降水柱の研究/数値限定検証。**本番・全球気候の採用なし。**",
"",
"## 調べた原因",
"旧R20-Bの1800秒完走末状態二つを、同じ0.625秒の凍結率で再評価。氷の総衝突要求が自身の個数を超える群（997/977群）に対し、微小水滴の着氷要求の割合（イベント数重み）は、質量比0.01%以下11.30%/11.24%、0.1%以下76.64%/77.51%、1%以下99.54%/99.67%。氷の個数でなく質量が成長する収集にも、従来の同一粒数制限をかけ続けていた。最終保存状態の局所診断であり、全時刻の原因割合や実測ではない。",
"![剛性の分解](stiffness-review.svg)",
"",
"## 実装比較",
"- 旧20%親個数制限（R20 replay）、旧指数最小比、正逆exact pair、指数ペア生存、正値制約だけのEuler、二群SSPRK2、氷群を保持する連続着氷の3境界。",
"- 指数ペア生存は初期の総親ハザードを凍結し、各ペアの指数生存積分で時間平均する。親数消費は物理的上限以下。ただし新生成物の同一刻み内再収集は未解決。",
"- 連続着氷では通常衝突後に残る液滴を既存氷粒へ収集し、氷数を減らさず水質量・着氷質量・着氷体積を増やす。液滴数は有限、潜熱の制約は通常衝突と共用。氷/液滴の相対サイズ閾値1%,0.1%,0.01%は候補で、凍結幾何・収集後の分散の物理採用ではない。",
"- 独立Radau参照35入力（親だけ、生成物を除外した競合）×5方式×4刻みの700比較＋熱競合20件、連続着氷解析72件の台帳・正値を確認。全ての精度が合格という意味ではない。4分割親数誤差中央値：20% 0.32964%、指数ペア生存0.02440%、正逆exact pair約8.95e−8%。正逆を上回ったと主張しない。",
"",
"## 実行結果",
f"- 計画{a['planned']}、原本{a['available']}、完走{a['complete']}、事前条件の意図した拒否{a['expected_initial_refusals']}（乾雪gamma初期域外、旧有界入力では両方式完走）。未完={a['unavailable']}、想定外停止={a['unexpected_stops']}。RK第1版はNumbaコンパイルエラー、修正版は両条件完走。",
f"- 保存5台帳 {sc['conservation'][0]}/{sum(sc['conservation'])}、有効粒径上限外流出 {sc['overflow'][0]}/{sum(sc['overflow'])}、衝突熱/数制約 {sc['collision_budget'][0]}/{sum(sc['collision_budget'])}。R20-Bの短柱再実行では8配列bit一致、無衝突4方式は状態・履歴配列一致。",
f"- 全監査 {npass} 限定合格 / {nfail} 不合格。実装の完成率ではない。共分散の閾値超過 {sc['closure_moment'][1]}件、代表群fallbackが残るケース {sc['closure_fallback'][1]}件を保持。",
"",
"### 80層・48区分、1800世界秒の地面降水量（kg/m²）",
"| 方法 | 1.25秒 | 0.625秒 | 0.3125秒 |",
"|---|---:|---:|---:|",
f"| R20-B 20%制限 | — | {old['batch-001']['ground_total']:.8f} | {old['batch-002']['ground_total']:.8f} |",
"| R21 指数ペア生存 | "+" | ".join(f"{f(k):.8f}" if k in rows else "未取得" for k in ['full-6-1.25','full-6-0.625','full-6-0.3125'])+" |",
f"| R21 正逆exact pair | — | {f('full-4-0.625'):.8f} | — |" if 'full-4-0.625' in rows else "| R21 正逆exact pair | — | 未取得 | — |",
f"| R21 連続着氷1% | {f('sweepfull-9-1.25'):.8f} | {f('sweepfull-9-0.625'):.8f} | 未実施 |",
"",
"WSM6モデル参照は0.208965743855、観測ではない。時間収束基準は max(0.03 kg/m², 細刻みの量×10%)、モデル差は0.05 kg/m²。いずれも以前の固定基準を変更していない。",
"",
"| 同じ広域柱の時間差 | 絶対差 | 基準 | 数値判定 |",
"|---|---:|---:|---|"]
for pair in a['pairs']:
 if pair['full']:lines.append(f"| {pair['name']} | {pair['abs_diff']:.8f} | {pair['original_threshold']:.8f} | {'限定合格' if pair['pass_original'] else '不合格'} |")
lines+=["","![フル柱](column-full-review.svg)",
f"連続着氷1%は1.25→0.625秒の差 {abs(f('sweepfull-9-1.25')-f('sweepfull-9-0.625')):.8f} kg/m²（{abs(f('sweepfull-9-1.25')-f('sweepfull-9-0.625'))/f('sweepfull-9-0.625')*100:.2f}%）に縮小し、この比較は限定基準内。しかし0.625秒出力はWSM6より {f('sweepfull-9-0.625')-.208965743855:.8f} kg/m²大きく不合格。0.3125秒フルは未実施であり、旧R20の0.625→0.3125と同じ刻み比較を合格とは言わない。物理差・閾値依存が大きいので次段の前に無制限の刻み細分を続けない。",
"",
"### 40層・32区分、600世界秒の境界感度",
f"同一0.625秒で旧20%={f('short-2-0.625'):.8g}、連続着氷1%={f('sweep-9-0.625'):.8g}、0.1%={f('ratio-10-0.625'):.8g}、0.01%={f('ratio-11-0.625'):.8g} kg/m²。この差は候補方式の遷移を滑らかにする・着氷による分散まで評価する必要性を示す。近零降水の旧方式は絶対床だけで合格とみなさない。",
"![短柱・境界感度](column-short-review.svg)",
"",
"## 採否と次工程",
"- 粒数上限/剛性の原因は限定された保存状態で切り分けられた。連続着氷を独立研究候補として保持。正式方式の選定、降水量の物理検証、全球連成は未合格。",
"- 1%境界を合わせ込んでWSM6に近づけることはしない。今後必要な物理研究は粒径・着氷分散を保つ連続収集、少量収集と離散衝突の滑らかな接続、更新率/収集後幾何の独立検証。",
"- 本人の全体見直し要望に対し [全体工程の再点検](ROADMAP-REVIEW.md) を用意。採用済みEX01→D200→L01–L07、99不足束の12パックを維持。候補R21を固定し、世界として必要な自然データ契約・全球再統合の入口と代表実証の参照/制作入力を並行して進めることを提案。本制作AUTHとは区別。",
"",
"## 再現と保存",
"- [固定入力](GATES-FROZEN.json)、[実行条件](matrix.json)、[実行版](RUN-PROVENANCE.md)、[一次資料と限界](REFERENCES.md)、[監査](audit-summary.json)、[公開原本の復元台帳](PUBLICATION-MANIFEST.json)。全NPZと全条件JSON、失敗ログ、図の原本、監査スクリプトは段階アーカイブに保持。",
"- Python3.12 / Numpy2.3.5 / SciPy1.17.0 / Numba0.68.1 / llvmlite0.50.0。OPENBLAS_NUM_THREADS=1、NUMBA_NUM_THREADS=1。run_r21.py の引数 group + workers で条件別に再実行、既存結果は消さない。budget_controls.py, sweep_controls.py, audit_r21.py, plots_r21.py を使用。再取得時は全3アーカイブを復元し、監査の再実行結果を同一バイトで照合する。",
"- 旧原本と全32章/18基盤/世界/スキルの統合入口は [世界設計復旧統合](../world-design-recovery-2027-01-01/README.md) を維持。",
]
(p/'README.md').write_text('\n'.join(lines)+'\n')
summary={k:v for k,v in a.items() if k!='checks'};summary['total_limited_pass']=npass;summary['total_fail']=nfail
summary['max_completed_conservation_error']=max(r[k] for r in rows.values() if r['completed'] for k in ['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative'])
(p/'audit-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
