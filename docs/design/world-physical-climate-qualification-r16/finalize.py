import json,pathlib,numpy as np
p=pathlib.Path('.')
rows=[];arrays={}
for d in ('column-parts','joint-parts','collision-free-parts'):
 for f in sorted((p/d).glob('*.json')):
  rows.append(json.loads(f.read_text()))
  with np.load(f.with_suffix('.npz')) as z:arrays.update({k:z[k] for k in z.files})
rows.sort(key=lambda a:a['key'])
assert len({r['key'] for r in rows})==len(rows)
json.dump(rows,open('all-column-results.json','w'),indent=2)
np.savez_compressed('all-column-profiles.npz',**arrays)
print('combined',len(rows),'of',len(json.load(open('matrix-complete.json'))),'keys')
