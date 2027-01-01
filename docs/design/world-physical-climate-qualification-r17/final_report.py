import json,pathlib
p=pathlib.Path('README.md');s=p.read_text().split('\n## 5. 最終')[0]
rows=json.load(open('all-column-results.json'));a=json.load(open('audit-results.json'));lim=json.load(open('limiter-summary.json'));conv=json.load(open('outer-convergence.json'));inner=json.load(open('inner-convergence.json'))
keys=['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative']
s+='\n\n## 5. 最終比較と判定\n'
s+='指数型の内側0.3125秒でさらに試験。\n\n|外側刻み|指数型・内側0.625|指数型・内側0.3125|\n|---:|---:|---:|\n'
for dt in (2.5,1.25):
 v=[next(x for x in rows if x['case']=='mixed_seeded' and x['collision_scheme']==3 and x['collision_dt']==e and x['dtcap']==dt)['ground_total'] for e in (.625,.3125)]
 s+=f'|{dt}|{v[0]:.9f}|{v[1]:.9f}|\n'
s+='固定内部刻みで外側時間刻み差は縮小したが、内部刻み自体を半分にすると約0.095kg/m²増加し、凍結された許容0.03kg/m²を大幅に超過。地表降水はWSM6参照をまたいで変動し、これを合わせるための値選択をしない。適応制御と衝突生成物の時間再計算を次の研究対象とする。\n\n'
s+=f'全{len(rows)}条件取得、{sum(x["completed"] for x in rows)}完走。{a["passed"]+a["failed"]}判定中{a["passed"]}限定合格・{a["failed"]}不合格。これは全製品の合格率ではない。\n'
fail=[x for x in rows if max(x[k] for k in keys)>=1e-10]
s+='保存台帳の最大相対誤差：\n'
for k,lab in zip(keys,['水質量','熱・位置エネルギー','粒数','着氷質量','着氷体積']):s+=f'- {lab}: {max(x[k] for x in rows):.9g}\n'
s+=f'凍結1e−10基準不合格は{len(fail)}条件。'
q=next(r for r in rows if r['key']=='case-029');prior=next(r for r in json.load(open('R16-column-results.json')) if r['key']=='case-056')
s+=f' R16の2群・0.625秒対照（{prior["ground_total"]:.9f}kg/m²、粒数誤差{prior["number_relative"]:.6g}）に対して、同じ条件の順序修正・補償加算後は {q["ground_total"]:.9f}kg/m²、粒数誤差{q["number_relative"]:.6g}。\n'
s+=f'外側刻み対照 {len(conv)}組中{sum(x["error"]<=x["tolerance"] for x in conv)}許容内；衝突内部刻み対照{len(inner)}組中{sum(x["error"]<=x["tolerance"] for x in inner)}許容内。収集核と着氷・氷形態物理、水蒸気核生成の観測照合、全柱で適応受理・拒否の安定実装、全球連成は未達のまま正式採用しない。\n'
p.write_text(s)
print('report',len(rows),a['passed'],a['failed'],len(fail))
