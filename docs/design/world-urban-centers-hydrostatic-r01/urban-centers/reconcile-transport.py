import json,numpy as np,pathlib,heapq
P=pathlib.Path('../w121-recovered');H,W=1500,3000;R=1250.
L=np.fromfile(P/'terrain-base/D-land.bin','u1').astype(bool);O=np.load(P/'ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();C=np.load(P/'population/catchment-maps.npz')['new_hub_index'].ravel();U=np.load(P/'population/population-candidate.npz')['urban_population'].ravel();hubs=json.load(open(P/'routes-source/hubs.json'));strict={x['hub_id']:x for x in json.load(open('urban-center-ledger.json'))}
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);hor=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));vert=R*np.abs(np.diff(lat))
def walk(Z,source,owner,catch,grade):
 ds={source:0.};q=[(0.,int(source))]
 while q:
  d,i=heapq.heappop(q)
  if d!=ds[i]:continue
  r,c=divmod(i,W);ns=[(r*W+(c+1)%W,hor[r]),(r*W+(c-1)%W,hor[r])]
  if r+1<H:ns.append((i+W,vert[r]))
  if r>0:ns.append((i-W,vert[r-1]))
  for j,l in ns:
   if not L[j] or O[j]!=owner or (C[j]!=0 and C[j]!=catch) or abs(int(Z[i])-int(Z[j]))>grade*l*10+1e-8:continue
   d2=d+l
   if d2<=40+1e-9 and d2<ds.get(j,np.inf):ds[j]=float(d2);heapq.heappush(q,(float(d2),int(j)))
 return ds
modes=[('6',20,'bus_road20_grade6'),('6',40,'road40_grade6'),('12',10,'walk10_grade12'),('12',40,'road40_grade12')]
out={'comparison_contract':'fixed old center only. Transport admits same-owner unassigned transit C=0 but counts only original catchment population; strict model excludes unassigned transit. Geodesic40 from old nonbinding for old path-length40. New-center domains differ, not reconciled as identical.','terrains':{}}
for n in ['K5','Hstrict']:
 Z=np.fromfile(P/f'terrain-base/{n}-z.bin','i2');tr={x['hub_id']:x for x in json.load(open(f'../w122-center-transport/{n}/hub-access-records.json'))};by={m:{'strict':0,'permissive_replay':0,'transport':0,'replay_vs_transport_mismatch_hubs':[],'strict_vs_permissive_changed_hubs':[]} for _,_,m in modes}
 for h in hubs:
  hid=h['hub_id'];i=h['cell_id'];ci=h['map_index'];oi=int(O[i]);ds={g:walk(Z,i,oi,ci,int(g)) for g in ['6','12']}
  for g,rr,m in modes:
   a=np.array([j for j,d in ds[g].items() if d<=rr+1e-9 and C[j]==ci],dtype='i4');p=int(U[a].sum());t=tr[hid]['scenario_modes'][m]['historic_only'];s=strict[hid]['coverage'][n][g]['old_single'][str(rr)]['urban'];q=by[m];q['strict']+=s;q['permissive_replay']+=p;q['transport']+=t
   if p!=t:q['replay_vs_transport_mismatch_hubs'].append({'hub_id':hid,'permissive':p,'transport':t,'delta':p-t})
   if s!=p:q['strict_vs_permissive_changed_hubs'].append({'hub_id':hid,'strict':s,'permissive':p,'delta':p-s})
 for m,q in by.items():q['transport_minus_strict']=q['transport']-q['strict'];q['permissive_minus_transport']=q['permissive_replay']-q['transport']
 out['terrains'][n]=by
pathlib.Path('transport-method-reconciliation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
