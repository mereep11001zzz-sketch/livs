# Uses only verified state and independently expands old cardinal road segments.
import pathlib,json,numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter,minimum_filter
b=pathlib.Path('w121-recovered');o=pathlib.Path('w121-ecology');s=pathlib.Path('w121-sites');p=b/'terrain-base';shape=(1500,3000);H,W=shape;N=H*W
L=np.fromfile(p/'D-land.bin','u1').reshape(shape).astype(bool);T=np.load(b/'ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'];C=np.load(b/'population/catchment-maps.npz')['new_hub_index'];U=np.load(b/'population/population-candidate.npz')['urban_population'];K=np.fromfile(p/'K5-z.bin','i2').reshape(shape);F=np.fromfile(p/'F-z.bin','i2').reshape(shape);Hubs=json.load(open(b/'routes-source/hubs.json'));h={q['hub_id']:q for q in Hubs};old=set(q['cell_id'] for q in Hubs)
def lat(r):return np.arcsin(1-2*(r+.5)/H)
def xyz(ids):
 r,c=np.divmod(ids,W);a=lat(r);b=(c+.5)*2*np.pi/W-np.pi;return np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)],axis=-1)
def km(a,b):
 rr,cc=np.divmod(a,W);r,c=np.divmod(b,W);phi=lat(rr);q=lat(r);return 2500*np.arcsin(np.sqrt(np.clip(np.sin((phi-q)/2)**2+np.cos(phi)*np.cos(q)*np.sin((cc-c)*np.pi/W)**2,0,1)))
R=np.full(shape,np.inf)
for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)]:
 mask=L&np.roll(L,(-dr,-dc),(0,1))&(T==np.roll(T,(-dr,-dc),(0,1)))
 if dr==1:mask[-1]=False
 if dr==-1:mask[0]=False
 rr,cc=np.where(mask);r=rr+dr;c=(cc+dc)%W
 ids=rr*W+cc;other=r*W+c;g=100*abs(K[rr,cc].astype('i4')-K[r,c])/(1000*km(ids,other));R[rr,cc]=np.minimum(R[rr,cc],g)
relief=maximum_filter(np.where(L,K,-32768),size=3,mode=('nearest','wrap')).astype('i4')-minimum_filter(np.where(L,K,32767),size=3,mode=('nearest','wrap'))
roads=json.load(open('w121-transport/inputs/road-corridors.json'));nodes=set()
for q in roads:
 path=q['path_turn_cells']
 for a,b0 in zip(path,path[1:]):
  r,c=divmod(a,W);rr,cc=divmod(b0,W)
  if r==rr:
   d=(cc-c+W//2)%W-W//2;nodes.update(r*W+(c+i*np.sign(d))%W for i in range(abs(d)+1))
  else:
   assert c==cc;nodes.update(i*W+c for i in range(min(r,rr),max(r,rr)+1))
nodes=np.array(sorted(nodes));nodes=nodes[L.ravel()[nodes]]
trees={}
for code in np.unique(T.ravel()[nodes]):
 sel=nodes[T.ravel()[nodes]==code];trees[int(code)]=cKDTree(xyz(sel))
acc=np.fromfile(p/'K5-acc.bin','i4');spill=np.fromfile(p/'K5-spill.bin','i4');nearacc=maximum_filter(acc.reshape(shape),size=7,mode=('nearest','wrap')).ravel();rows=[];ties=[];water=[];allq=json.load(open(s/'site-candidate-ledger.json'));count=0
for rec in allq:
 q=h[rec['hub_id']];i=q['cell_id'];r,c=divmod(i,W);code=int(T.ravel()[i]);ids=np.flatnonzero((L&(T==code)&(C==q['map_index'])).ravel());rr,cc=np.divmod(ids,W);D=km(i,ids);pool=(D<=40)&(np.maximum(abs(rr-r),abs((cc-c+W//2)%W-W//2))>2)&~np.isin(ids,list(old));ids=ids[pool];D=D[pool];rr,cc=np.divmod(ids,W)
 rd=2500*np.arcsin(np.minimum(1,trees[code].query(xyz(ids))[0]/2)) if code in trees else np.full(len(ids),np.inf)
 # Terrain script's gradient was float32; replay threshold and selected ordering in that precision.
 v=(U.ravel()[ids]>0)&(R.ravel()[ids].astype('f4')<=12)&(relief.ravel()[ids]<=300)&((rd<=10) if code in trees else True)
 for rad in rec['radii']:
  lim=D<=rad['radius_km'];jj=np.flatnonzero(lim&v)
  assert int(lim.sum())==rad['land_same_territory_catchment_nonhub_pool'] and int((lim&(U.ravel()[ids]>0)).sum())==rad['urban_occupied_pool'] and len(jj)==rad['eligible_centers'],(rec['hub_id'],rad)
  # nearest sorting under >6 priority. Relative distance ties can differ ~1e-12, use explicit provided native tie reporting.
  best=sorted(jj,key=lambda j:(R.ravel()[ids[j]].astype('f4')>6,float(D[j]),float(rd[j]),abs(int(F.ravel()[ids[j]])-int(K.ravel()[ids[j]])),int(ids[j])))[:3]
  given=[x['cell_id'] for x in rad['candidate_centers']]
  if set(ids[best])!=set(given):
   supplied=[int(np.flatnonzero(ids==j)[0]) for j in given]; assert all(v[j] and lim[j] for j in supplied)
   assert sorted(R.ravel()[ids[j]].astype('f4')>6 for j in supplied)==sorted(R.ravel()[ids[j]].astype('f4')>6 for j in best)
   assert np.allclose(sorted(D[supplied]),sorted(D[best]),rtol=0,atol=1e-8)
   ties.append({'hub_id':rec['hub_id'],'radius_km':rad['radius_km'],'kind':'mathematically tied distance; floating arithmetic ordering','given':given,'independent':ids[best].tolist()})
  if given:
   if given[0]!=ids[best[0]]:
    j=int(np.flatnonzero(ids==given[0])[0]);assert abs(D[j]-D[best[0]])<1e-8 and (R.ravel()[ids[j]]>6)==(R.ravel()[ids[best[0]]]>6),(rec['hub_id'],given,ids[best])
   for x in rad['candidate_centers']:
    idx=int(np.flatnonzero(ids==x['cell_id'])[0]);dist=x['road_node_distance_km'];assert (dist is None and not np.isfinite(rd[idx])) or abs(dist-rd[idx])<1e-6
  count+=1
 pc=rec['preferred_min_radius_candidate']
 if pc:
  j=pc['center']['cell_id']
  if spill[j]>K.ravel()[j] or nearacc[j]>=1000:
   # A separate sensitivity screen, not a new adopted design threshold.
   w0=v&(spill[ids]<=K.ravel()[ids])&(nearacc[ids]<1000)
   wr={'hub_id':rec['hub_id'],'old_suggested_cell_id':j,'flag_spill_m':int(spill[j]-K.ravel()[j]),'flag_near_acc':int(nearacc[j]),'candidate_counts':{}}
   for rad in (10,20,40):
    js=np.flatnonzero(w0&(D<=rad));wr['candidate_counts'][str(rad)]=len(js)
    if len(js) and 'first_alternate' not in wr:
     jj=min(js,key=lambda k:(R.ravel()[ids[k]]>6,float(D[k]),float(rd[k]),int(ids[k])));a=ids[jj];wr['first_alternate']={'radius_km':rad,'cell_id':int(a),'distance_km':float(D[jj]),'grade_pct':float(R.ravel()[a]),'height_m':int(K.ravel()[a]),'urban_population':int(U.ravel()[a]),'positive_spill_m':int(spill[a]-K.ravel()[a]),'near_accum_max':int(nearacc[a])}
   water.append(wr)
 rows.append(rec['hub_id'])
(o/'pool-replay.json').write_text(json.dumps({'actual_all_53_hub_pool_replays':len(rows),'actual_radius_replays':count,'frozen_road_nodes':len(nodes),'same_owner_catchment_population_constraints':True,'eligible_count_exact':True,'top3_mathematical_distance_sets_exact_with_ties':True,'nearest_first_matches_modulo_float_ties':True,'tie_records':ties,'separate_water_proxy_sensitivity':water,'water_sensitivity_not_adopted':True},indent=2)+'\n')
print('verified',count,'radius records; road nodes',len(nodes))
