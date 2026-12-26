"""Independent patch replay against the routing work arrays and new territory namespace.
Run after rebuild.py generated old/C/M raw arrays."""
import sys,pathlib,json,hashlib,numpy as np
r,w=map(pathlib.Path,sys.argv[1:]);j=json.load(open(r/'hydro/review.json'));checks={}
def ck(k,v): checks[k]=bool(v);assert v,k
for name,field in [('acc','accum_cells'),('spill','diagnostic_spill_m'),('next','next_cell'),('out','outlet_id')]:
 for prev,cur in [('old','C'),('C','M')]:
  a=np.fromfile(w/f'{prev}-{name}.bin',dtype='<i4').reshape(1500,3000);b=np.fromfile(w/f'{cur}-{name}.bin',dtype='<i4').reshape(1500,3000)
  q=np.load(r/f'hydro/{cur}-from-{prev}-{field}-patch.npz')
  print(cur,field,q.files)
  y,x=q['cell_id']//3000,q['cell_id']%3000;v=q['values'] if 'values' in q else q['value'] if 'value' in q else q[field]
  ck(cur+'_'+field+'_sparse_mask',len(y)==np.count_nonzero(a!=b) and len(np.unique(y.astype(np.int64)*3000+x))==len(y))
  a[y,x]=v;ck(cur+'_'+field+'_match',np.array_equal(a,b))
  ck(cur+'_'+field+'_sha',hashlib.sha256(b.tobytes()).hexdigest()==j['results'][cur]['arrays_sha256'][field])
a=np.load(r/'ledger/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel()
h=json.load(open(r/'hydro/five-country-water-review.json'))['records'];codes={264:175,260:176,262:177,261:178,255:179}
n=np.fromfile(w/'C-next.bin',dtype='<i4');o=np.fromfile(w/'C-out.bin',dtype='<i4');new=[]
for ref,x in h.items():
 nc=codes[x['code']];m=a==nc;ix=np.flatnonzero(m);ck(ref+'_cells',int(m.sum())==x['land_cells'])
 to=n[ix];valid=to>=0;export=valid.copy();export[valid]=~m[to[valid]]
 ck(ref+'_cross_boundary_outgoing_count',int(export.sum())==x['topology_edges_export_to_other_territories'])
 new.append({'reference':ref,'country_id':f'P{nc-32:03}','new_grid_index':nc,'outgoing_country_codes':[codes.get(k,k) for k in x['outgoing_other_territory_numeric_codes']],'incoming_country_codes':[codes.get(k,k) for k in x['incoming_other_territory_numeric_codes']],'to_sea_terminal_cells':x['to_sea_terminal_cells'],'to_unassigned_inland_water_cells':x['to_unassigned_inland_water_cells'],'water_supply':None})
json.dump({'checks':checks,'count':len(checks),'all_pass':all(checks.values()),'new_namespace_water_records':new},open(r/'hydro/independent-patch-replay.json','w'),indent=2)
print(len(checks),'check pass')
