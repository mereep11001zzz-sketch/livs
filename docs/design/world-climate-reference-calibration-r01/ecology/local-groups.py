#!/usr/bin/env python3
"""Post hoc W62/W64 ecological contrast for fixed W110 local and parity heldout native cells."""
import json,sys,hashlib,pathlib,numpy as np,csv
d=pathlib.Path(__file__).parent;g=pathlib.Path(sys.argv[1]);rows=[]
groups=json.load(open(g))['groups']
for p in sorted(d.glob('*/new-land-codes.npz')):
 q=np.load(p);ids=q['cell_id'];allids=np.arange(len(ids));assert np.all(ids[:-1]<ids[1:]);bio=q['biome_code'];res=q['conditional_resource_bits'];s=q['soil_sensitive']
 for name,x in groups.items():
  for label,k in [('all','cell_ids'),('holdout','holdout_cell_ids'),('even','replicate_even_cell_ids')]:
   y=np.asarray(x[k],dtype=np.int64);n=len(y)
   if n==0:continue
   i=np.searchsorted(ids,y);assert np.array_equal(ids[i],y),name
   counts=np.bincount(bio[i],minlength=12)
   rows.append({'case':p.parent.name,'region':name,'split':label,'cells':n,'dry_7_8_cells':int(counts[7]+counts[8]),'wet_1_4_cells':int(counts[1]+counts[4]),'dry_share':float((counts[7]+counts[8])/n),'wet_share':float((counts[1]+counts[4])/n),'rainfed_proxy_cells':int(np.count_nonzero(res[i]&1)),'additional_water_proxy_cells':int(np.count_nonzero(res[i]&2)),'forest_proxy_cells':int(np.count_nonzero(res[i]&4)),'sensitivity_cells':int(s[i].sum()),**{f'biome_{k}_cells':int(counts[k]) for k in range(1,12)},'adopted':False})
with open(d/'local-group-ecology.csv','w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(d/'local-group-ecology-provenance.json').write_text(json.dumps({'W110_groups_sha256':hashlib.sha256(g.read_bytes()).hexdigest(),'diagnostic_only':True,'same_native_cell_ids_as_predeclared_W110_regional_screen':True,'not_an_independent_acceptance_test':True,'row_count':len(rows)},indent=2)+'\n')
print('rows',len(rows))
