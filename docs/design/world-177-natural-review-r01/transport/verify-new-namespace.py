"""Recheck W108 route media and translate sequences to new country-index namespace."""
import sys,pathlib,json,numpy as np
r,s=map(pathlib.Path,sys.argv[1:]);j=json.load(open(r/'transport/routes-all22.json'))
old=np.load(s/'territorial-allocation-candidate.npz');new=np.load(r/'ledger/territorial-allocation-candidate.npz');a=old['territorial_index_candidate'].ravel();b=new['territorial_index_candidate'].ravel();land=new['physical_land_candidate'].ravel();ocean=np.load(s/'combined-land-topology.npz')['largest_ocean_4near'].ravel()
def seq(c):return [int(v) for i,v in enumerate(c) if i==0 or v!=c[i-1]]
alias={264:175,260:176,262:177,261:178,255:179};records=[];count=0;changed=0
def path(role,p,mode,rid):
 global count,changed
 ids=np.asarray(p['cells'],dtype='i8'); assert ids.size and ((ocean if mode=='sea' else land)[ids]).all()
 dr=np.abs(np.diff(ids//3000));dc=np.abs(np.diff(ids%3000));dc=np.minimum(dc,3000-dc);assert np.all(dr+dc==1)
 pre=seq(a[ids]);post=seq(b[ids]);assert post==[alias.get(x,x) for x in pre]
 assert pre==p['territorial_candidate_codes_in_order']
 count+=len(ids)+max(0,len(ids)-1);changed+=int(np.any(a[ids]!=b[ids]))
 records.append({'route_id':rid,'candidate':role,'mode':mode,'cell_visits':len(ids),'old_territory_sequence':pre,'new_territory_sequence':post,'changed_cell_visits':int(np.sum(a[ids]!=b[ids]))})
for row in j['candidate_routes']:
 rid=row['route_id']
 for k,v in row.items():
  if k=='direct_land_candidate' and v:path(k,v,'land',rid)
  if k in ['old_port_reroute','same_owner_shore_replacement','best_shortlisted_shore_replacement'] and v:
   for p in ['from_access','sea','to_access']:path(k+'.'+p,v[p],'sea' if p=='sea' else 'land',rid)
json.dump({'all_pass':True,'checked_cell_and_edge_visits':count,'path_sections':len(records),'sections_with_new_country_codes':changed,'records':records},open(r/'transport/namespace-replay.json','w'),indent=2)
print(count,len(records),changed)
