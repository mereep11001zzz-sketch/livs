import json,pathlib,numpy as np
rows=[];arr={}
for folder in ('column-parts','extra-parts','replay-parts'):
 for f in sorted(pathlib.Path(folder).glob('*.json')):
  rows.append(json.loads(f.read_text()))
  with np.load(f.with_suffix('.npz')) as z:arr.update({k:z[k] for k in z.files})
rows.sort(key=lambda x:x['key'])
assert len({r['key'] for r in rows})==len(rows)
json.dump(rows,open('all-column-results.json','w'),indent=2)
np.savez_compressed('all-column-profiles.npz',**arr)
print('combined',len(rows),'of',len(json.load(open('matrix-complete.json'))))
