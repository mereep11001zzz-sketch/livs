import pathlib,json
p=pathlib.Path('README.md');text=p.read_text().split('\n## 6. 最終監査')[0]
r=json.load(open('all-column-results.json'));a=json.load(open('audit-results.json'));conv=json.load(open('time-convergence.json'))
keys=['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative']
fail=[x for x in r if max(x[k] for k in keys)>=1e-10]
stop=[x for x in r if not x['completed']]
cf=[x for x in conv if x.get('collision')==3]
text+='\n\n## 6. 最終監査\n'
text+=f'全{len(r)}条件取得、{sum(x["completed"] for x in r)}柱完走、{len(stop)}件は元入力の域外停止（成功と数えない）。{a["passed"]+a["failed"]}個別判定中{a["passed"]}限定合格・{a["failed"]}不合格。これは全製品の合格率ではない。\n\n'
text+='保存台帳の最大相対誤差：\n'
labels=['水質量','エンタルピー・位置エネルギー','粒数','着氷質量','着氷体積']
for label,k in zip(labels,keys):text+=f'- {label}: {max(x[k] for x in r):.6g}\n'
text+=f'凍結基準1e−10を超えた保存台帳対照は{len(fail)}条件（'+', '.join(x['key'] for x in fail)+'）。粒数などの累積誤差も正式採用を阻む。最終値の補償和比較は ledger-diagnostics.json に記録し、内部の逐次加算誤差の原因断定や補償和の修正実証は次段階。\n'
text+=f'衝突なしの刻み比較{len(cf)}組、許容内{sum(x["error"]<=x["tolerance"] for x in cf)}組。全柱の時系列・各群状態・端点の原本は checkpoint56 と残り10本の分割アーカイブを結合して再構成する。粒数と水保存だけに依存せず、地表降水、実測物理、粒径分布、時間収束の不合格を残し、範囲外を埋め合わせない。\n'
p.write_text(text)
print('report',len(r),sum(x['completed'] for x in r),a['passed'],a['failed'],'ledger fails',len(fail))
