import json,pathlib,re,numpy as np
p=pathlib.Path('.')
for name,d,log,matrix in [
 ('v1',p/'column-parts-first',p/'columns-first.log',p/'matrix.json'),
 ('v2',p/'column-parts',p/'columns.log',p/'matrix.json'),
 ('v3',p/'v3-run/column-parts',p/'v3-run/columns.log',p/'v3-run/matrix.json'),
 ('v4',p/'v4-run/column-parts',p/'v4-run/columns.log',p/'v4-run/matrix.json')]:
 m=json.load(open(matrix));r=[];arr={}
 for x in sorted(d.glob('*.json')):
  r.append(json.load(open(x)))
  with np.load(x.with_suffix('.npz')) as z:arr.update({k:z[k] for k in z.files})
 exc=re.findall(r'^EXCEPTION (case-\d+) (.*)$',log.read_text(),re.M)
 done={x['key'] for x in r};fail={k for k,_ in exc}
 missing=[x['key'] for x in m if x['key'] not in done|fail]
 res=dict(iteration=name,matrix=m,records=r,exceptions=exc,unfinished_when_superseded=missing,complete_column_count=sum(x['completed'] for x in r))
 (p/'publication'/f'{name}-attempts.json').write_text(json.dumps(res,indent=2)+'\n')
 np.savez_compressed(p/'publication'/f'{name}-attempt-profiles.npz',**arr)
 print(name,len(r),len(exc),len(missing),res['complete_column_count'])
