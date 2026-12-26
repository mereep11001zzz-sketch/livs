import pathlib,json,numpy as np,hashlib
from scipy.ndimage import maximum_filter,minimum_filter
b=pathlib.Path('w121-recovered');o=pathlib.Path('w122-center-ecology');P=b/'terrain-base'; shape=(1500,3000);H,W=shape
f=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
h={q['hub_id']:q for q in json.load(open(b/'routes-source/hubs.json'))};assert len(h)==397
c=np.load(b/'population/catchment-maps.npz')['new_hub_index'].ravel();p=np.load(b/'population/population-candidate.npz');u=p['urban_population'].ravel();r=p['rural_population'].ravel();t=np.load(b/'ecology-source/territorial-allocation-candidate.npz');L=t['physical_land_candidate'].ravel();T=t['territorial_index_candidate'].ravel();sea=np.fromfile(P/'D-sea.bin','u1').astype(bool)
assert int(u.sum())==350000000 and int(r.sum())==150000000 and not np.any((u+r)[~L])
m=json.load(open('w121-sites/selected-site-mapping.json'));sel={x['hub_id']:x['site_cell_id'] for x in m}
site=json.load(open('w121-sites/site-candidate-ledger.json'));scope={q['hub_id']:q for q in site};assert len(scope)==53 and len(sel)==50 and set(sel)<=set(scope)
pool=json.load(open('w121-ecology/pool-replay.json'));alt={x['hub_id']:x['first_alternate']['cell_id'] for x in pool['separate_water_proxy_sensitivity']};assert len(alt)==6 and set(alt)<=set(sel)
A={n:{k:np.fromfile(P/f'{n}-{k}.bin',d) for k,d in [('z','i2'),('acc','i4'),('spill','i4'),('next','i4'),('out','i4')]} for n in ['K5','Hstrict']}
def dist(a,b):
 rr,cc=np.divmod(a,W);r,c=np.divmod(b,W);phi=np.arcsin(1-2*(rr+.5)/H);q=np.arcsin(1-2*(r+.5)/H)
 return 2500*np.arcsin(np.sqrt(np.clip(np.sin((phi-q)/2)**2+np.cos(phi)*np.cos(q)*np.sin((cc-c)*np.pi/W)**2,0,1)))
for n,d in A.items():
 z=d['z'].reshape(shape);l=L.reshape(shape)
 d['relief']=(maximum_filter(np.where(l,z,-32768),size=3,mode=('nearest','wrap')).astype('i4')-minimum_filter(np.where(l,z,32767),size=3,mode=('nearest','wrap'))).ravel()
 d['near']=maximum_filter(d['acc'].reshape(shape),size=7,mode=('nearest','wrap')).ravel()
 d['terminal_count']=int(d['acc'][L&(d['next']<0)].sum());assert d['terminal_count']==int(L.sum())
def neighbors(i):
 rr,cc=divmod(i,W);return [r0*W+c0%W for r0,c0 in [(rr+1,cc),(rr-1,cc),(rr,cc+1),(rr,cc-1)] if 0<=r0<H]
def point(i,d,cm):
 assert L[i]
 q=[x for x in neighbors(i) if L[x] and T[x]==T[i]]
 mi=min([100*abs(int(d['z'][i])-int(d['z'][x]))/(1000*dist(i,x)) for x in q],default=None)
 out=int(d['out'][i]);same=cm&(d['out']==out);outlet_kind='ocean_adjacent_land_terminal' if 1<=out<=sea.size else 'inland_water_component_terminal'
 return {'cell_id':i,'urban_existing':int(u[i]),'rural_existing':int(r[i]),'height_m':int(d['z'][i]),'local_3x3_relief_m':int(d['relief'][i]),'same_owner_min_exit_pct':None if mi is None else float(mi),'accum_cells':int(d['acc'][i]),'positive_spill_m':int(d['spill'][i]-d['z'][i]),'near_7x7_major_accum_max':int(d['near'][i]),'outlet_id':out,'outlet_kind':outlet_kind,'same_outlet_catchment_cells':int(same.sum()),'same_outlet_catchment_urban':int(u[same].sum()),'same_outlet_catchment_rural':int(r[same].sum())}
def flowline(i,d):
 path=[];seen=set()
 while i>=0:
  assert L[i] and i not in seen,('loop',i)
  seen.add(i);path.append(i);i=int(d['next'][i])
 return np.array(path)
def pair(a,b,d,cm):
 p0=flowline(a,d);p1=flowline(b,d);both=np.intersect1d(p0,p1);shared=None
 if len(both):
  # first shared node along old flow path; diagnostic geometry not actual water transport.
  shared=int(p0[np.flatnonzero(np.isin(p0,both))[0]])
 overlap=cm&np.isin(d['out'],[d['out'][a],d['out'][b]])
 return {'distance_km':float(dist(a,b)),'same_outlet':bool(d['out'][a]==d['out'][b]),'old_flow_path_land_cells':len(p0),'new_flow_path_land_cells':len(p1),'shared_land_flow_cells':len(both),'first_shared_land_cell':shared,'old_on_new_downstream':bool(a in p1),'new_on_old_downstream':bool(b in p0),'catchment_urban_in_either_outlet':int(u[overlap].sum()),'catchment_rural_in_either_outlet':int(r[overlap].sum()),'role_point_positions_only_not_water_supply':True}
record=[]
for id,q in scope.items():
 old=h[id]['cell_id'];idx=h[id]['map_index'];cm=(c==idx)&L&(T==T[old]);assert c[old]==idx
 candidates={'old':old}
 if id in sel:candidates['service']=sel[id]
 if id in alt:candidates['low_spill_service_alt']=alt[id]
 for j in candidates.values():assert cm[j]
 row={'hub_id':id,'country_id':h[id]['country_id'],'frozen_catchment_cells':int((c==idx).sum()),'same_owner_catchment_cells':int(cm.sum()),'same_owner_catchment_urban':int(u[cm].sum()),'same_owner_catchment_rural':int(r[cm].sum()),'source_points':candidates,'terrain':{}}
 for n,d in A.items():
  t0={'points':{k:point(j,d,cm) for k,j in candidates.items()},'old_vs_service':None,'old_vs_alt':None}
  if id in sel:t0['old_vs_service']=pair(old,sel[id],d,cm)
  if id in alt:t0['old_vs_alt']=pair(old,alt[id],d,cm);t0['service_vs_alt']=pair(sel[id],alt[id],d,cm)
  # Union of basin populations does not sum the same people twice.
  if id in sel:
   a=t0['points']['old'];z=t0['points']['service'];v=t0['old_vs_service'];assert v['catchment_urban_in_either_outlet']==a['same_outlet_catchment_urban']+(0 if v['same_outlet'] else z['same_outlet_catchment_urban'])
  row['terrain'][n]=t0
 if id not in sel:
  cells=np.flatnonzero(cm);rr,cc=np.divmod(cells,W);r0,c0=divmod(old,W);assert np.max(np.maximum(abs(rr-r0),abs((cc-c0+W//2)%W-W//2)))<=2
  row['no_candidate_reason']='every same-territory catchment cell inside frozen old center 2-cell exclusion, no relocation permitted';row['same_owner_cells']=cells.tolist()
 record.append(row)
summary={}
for n in A:
 rows=[q['terrain'][n] for q in record if q['source_points'].get('service') is not None]
 ss={}
 for role in ['old','service']:
  vv=[q['points'][role] for q in rows];ss[role]={'positive_spill_centers':sum(v['positive_spill_m']>0 for v in vv),'max_positive_spill_m':max(v['positive_spill_m'] for v in vv),'major_accum_near_centers':sum(v['near_7x7_major_accum_max']>=1000 for v in vv),'direct_accum_ge1000':sum(v['accum_cells']>=1000 for v in vv),'median_relief_3x3_m':float(np.median([v['local_3x3_relief_m'] for v in vv])),'same_owner_exit_le6':sum(v['same_owner_min_exit_pct'] is not None and v['same_owner_min_exit_pct']<=6 for v in vv)}
 pp=[q['old_vs_service'] for q in rows];ss['pairs']={'same_outlet':sum(p['same_outlet'] for p in pp),'shared_downstream_land_path':sum(p['shared_land_flow_cells']>0 for p in pp),'old_is_downstream_of_service':sum(p['old_on_new_downstream'] for p in pp),'service_is_downstream_of_old':sum(p['new_on_old_downstream'] for p in pp),'dual_role_unique_urban_population_in_either_outlet':sum(p['catchment_urban_in_either_outlet'] for p in pp),'dual_role_unique_rural_population_in_either_outlet':sum(p['catchment_rural_in_either_outlet'] for p in pp)}
 for key in ['old','service','low_spill_service_alt']:
  vv=[q['terrain'][n]['points'][key] for q in record if q['hub_id'] in alt]
  ss['six_'+key]={'positive_spill_centers':sum(v['positive_spill_m']>0 for v in vv),'major_accum_near_centers':sum(v['near_7x7_major_accum_max']>=1000 for v in vv),'max_spill_m':max(v['positive_spill_m'] for v in vv)}
 summary[n]=ss
report={'scope_hubs':53,'mapped':50,'unchanged_outside_scope':344,'low_spill_alt_separate_count':6,'unresolved_ids':sorted(set(scope)-set(sel)),'global_population_urban_rural':[int(u.sum()),int(r.sum())],'identities_unchanged':397,'input_sha256':{'hubs':f(b/'routes-source/hubs.json'),'catchment':f(b/'population/catchment-maps.npz'),'population':f(b/'population/population-candidate.npz'),'territory':f(b/'ecology-source/territorial-allocation-candidate.npz'),'selected':f(pathlib.Path('w121-sites/selected-site-mapping.json')),'six_alt':f(pathlib.Path('w121-ecology/pool-replay.json')),'K5_height':f(P/'K5-z.bin'),'Hstrict_height':f(P/'Hstrict-z.bin')},'summary':summary,'records':record,'limits':'Same drainage outlet and shared D8 land path are topology only: no hydrologic volume, flood depth, water accessibility or transport flow proven. Same-outlet resident totals conserve people but not demand served; dual centers are roles, not population moves.'}
(o/'center-basin-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(summary,indent=2))
