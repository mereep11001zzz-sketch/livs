import pathlib,json,hashlib,numpy as np
from scipy.ndimage import maximum_filter,minimum_filter
from scipy.spatial import cKDTree
b=pathlib.Path('w121-recovered');o=pathlib.Path('w121-ecology');src=pathlib.Path('w121-sites');H,W=1500,3000;R=1250.
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=b/'terrain-base';L=np.fromfile(p/'D-land.bin','u1').astype(bool);S=np.fromfile(p/'D-sea.bin','u1').astype(bool);T=np.load(b/'ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();C=np.load(b/'population/catchment-maps.npz')['new_hub_index'].ravel();q=np.load(b/'population/population-candidate.npz');U=q['urban_population'].ravel();V=q['rural_population'].ravel()
A={n:{k:np.fromfile(p/f'{n}-{k}.bin',d) for k,d in [('z','i2'),('acc','i4'),('spill','i4'),('next','i4'),('out','i4')]} for n in ['K5','Hstrict']}
hub={q['hub_id']:q for q in json.load(open(b/'routes-source/hubs.json'))};oldhubids=set(q['cell_id'] for q in hub.values());oldreview={q['hub_id']:q for q in json.load(open(src/'hub-candidate-ledger.json'))};assert len(hub)==397
ports={q['hub_id']:q for q in json.load(open(b/'routes-source/transport-terminals.json'))}
def coords(p):
 r,c=np.divmod(p, W);return np.arcsin(1-2*(r+.5)/H),(c+.5)*2*np.pi/W-np.pi
def km(x,y):
 a,b=coords(x);c,d=coords(y);return 2*R*np.arcsin(np.sqrt(np.clip(np.sin((a-c)/2)**2+np.cos(a)*np.cos(c)*np.sin((b-d)/2)**2,0,1)))
def xyz(p):
 a,b=coords(p);return np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)],axis=-1)
def neigh(p):
 r,c=divmod(int(p),W);return [rr*W+cc%W for rr,cc in [(r+1,c),(r-1,c),(r,c+1),(r,c-1)] if 0<=rr<H]
# Independent true shoreline land from 4 cardinal ocean adjacency.
shore=np.zeros(H*W,bool)
for i in np.flatnonzero(L):
 # vectorized below
 break
l=L.reshape(H,W);sea=S.reshape(H,W)
sh=(l&(np.roll(sea,1,1)|np.roll(sea,-1,1)));sh[1:]|=l[1:]&sea[:-1];sh[:-1]|=l[:-1]&sea[1:];shore=sh.ravel();tree=cKDTree(xyz(np.flatnonzero(shore)))
# Native relief and D8 contact, same 7x7 fixed proxy definitions.
for n,d in A.items():
 z=d['z'].reshape(H,W);d['relief']=(maximum_filter(np.where(l,z,-32768),size=3,mode=('nearest','wrap')).astype('i4')-minimum_filter(np.where(l,z,32767),size=3,mode=('nearest','wrap'))).ravel();d['nearacc']=maximum_filter(d['acc'].reshape(H,W),size=7,mode=('nearest','wrap')).ravel()
def near_land_cells(i,rad=3):
 r,c=divmod(i,W);return np.array([rr*W+cc%W for rr in range(max(0,r-rad),min(H,r+rad+1)) for cc in range(c-rad,c+rad+1) if L[rr*W+cc%W]])
def rawpoint(i,n):
 d=A[n];nn=[j for j in neigh(i) if L[j] and T[j]==T[i]];g=min([100*abs(int(d['z'][i])-int(d['z'][j]))/(1000*km(i,j)) for j in nn],default=None);cells=near_land_cells(i)
 return {'height_m':int(d['z'][i]),'min_owner_exit_pct':None if g is None else float(g),'relief_3x3_m':int(d['relief'][i]),'accum_cells':int(d['acc'][i]),'near7x7_accum_max':int(d['nearacc'][i]),'positive_spill_m':int(d['spill'][i]-d['z'][i]),'near7x7_positive_spill_count':int((d['spill'][cells]>d['z'][cells]).sum()),'near7x7_positive_spill_max_m':int(np.maximum(0,d['spill'][cells]-d['z'][cells]).max()),'outlet_id':int(d['out'][i]),'next_cell':int(d['next'][i])}
def verify_point(q,i,h,term=False):
 j=q['cell_id'];assert j not in oldhubids and L[j] and C[j]==h['map_index'] and T[j]==T[i]
 r,c=divmod(i,W);rr,cc=divmod(j,W);assert max(abs(rr-r),abs((cc-c+W//2)%W-W//2))>2
 dx=float(km(i,j));assert abs(dx-q['distance_km'])<1e-6
 a=rawpoint(j,'K5');z=rawpoint(j,'Hstrict')
 assert q['urban_at_cell']==int(U[j]) and q['rural_at_cell']==int(V[j])
 for n,v in [('K5',a),('Hstrict',z)]:
  assert q[n+'_height_m']==v['height_m'];assert q[n+'_3x3_relief_m']==v['relief_3x3_m']
  assert (q[n+'_min_same_owner_exit_pct'] is None)==(v['min_owner_exit_pct'] is None)
  if v['min_owner_exit_pct'] is not None:assert abs(q[n+'_min_same_owner_exit_pct']-v['min_owner_exit_pct'])<1e-4
 assert a['min_owner_exit_pct']<=12+1e-7
 kd=float(2*R*np.arcsin(min(1,tree.query(xyz(j))[0]/2)));assert abs(kd-q['distance_true_shore_km'])<1e-6 and q['true_shore_adjacent']==bool(shore[j])
 if term:assert shore[j] and a['height_m']<=300
 else:assert U[j]>0 and a['relief_3x3_m']<=300
 return {'cell_id':j,'distance_km':dx,'territorial_code':int(T[j]),'catchment_index':int(C[j]),'urban_existing_cell':int(U[j]),'rural_existing_cell':int(V[j]),'true_shore_km':kd,'K5':a,'Hstrict':z}
ledger=json.load(open(src/'site-candidate-ledger.json'));allchosen=[];records=[];verified=0;terms=0
for x in ledger:
 h=hub[x['hub_id']];i=h['cell_id'];assert x['country_id']==h['country_id'] and x['old_point']['cell_id']==i
 mask=L&(T==T[i])&(C==h['map_index']);assert int(U[mask].sum())==x['existing_urban_population_same_territory_catchment'] and int(V[mask].sum())==x['existing_rural_population_same_territory_catchment']
 old=oldreview[x['hub_id']];record={'hub_id':x['hub_id'],'country_id':x['country_id'],'high_delta':abs(old['Hstrict']['delta_K5_m'])>=500,'old_cell_id':i,'old_K5':rawpoint(i,'K5'),'old_Hstrict':rawpoint(i,'Hstrict'),'old_urban_at_cell':int(U[i]),'same_current_owner_catchment_urban':int(U[mask].sum()),'same_current_owner_catchment_rural':int(V[mask].sum()),'old_record_candidate_port':ports.get(x['hub_id'],{}).get('port_land_cell'),'old_record_candidate_airport':ports.get(x['hub_id'],{}).get('airport_cell'),'preferred':None,'radii':[]}
 for r in x['radii']:
  rv={'radius_km':r['radius_km'],'centers':[],'terminal':None}
  for q in r['candidate_centers']:
   v=verify_point(q,i,h);assert v['distance_km']<=r['radius_km']+1e-7;rv['centers'].append(v);verified+=1
  if r['shore_terminal_candidate']:
   v=verify_point(r['shore_terminal_candidate'],i,h,True);assert v['distance_km']<=r['radius_km']+1e-7
   if rv['centers']:assert v['cell_id']!=rv['centers'][0]['cell_id']
   rv['terminal']=v;terms+=1
  record['radii'].append(rv)
 pc=x['preferred_min_radius_candidate']
 if pc is not None:
  first=next(r for r in record['radii'] if r['centers']);assert first['radius_km']==pc['radius_km'] and first['centers'][0]['cell_id']==pc['center']['cell_id']
  record['preferred']={'radius_km':first['radius_km'],'point':first['centers'][0],'shore_terminal':first['terminal']};allchosen.append(first['centers'][0]['cell_id'])
 records.append(record)
assert len(allchosen)==len(set(allchosen));assert sum(r['high_delta'] for r in records)==47
mapped=json.load(open(src/'selected-site-mapping.json'));assert {r['hub_id']:r['site_cell_id'] for r in mapped}=={r['hub_id']:r['preferred']['point']['cell_id'] for r in records if r['preferred']}
results={}
for sel,rows in [('all_focus',records),('high_delta47',[r for r in records if r['high_delta']])]:
 found=[r for r in rows if r['preferred']];d={'count':len(rows),'mapped':len(found),'no_candidate_ids':[r['hub_id'] for r in rows if not r['preferred']]}
 d['distance_km_min_med_max']=[float(v) for v in np.percentile([r['preferred']['point']['distance_km'] for r in found],[0,50,100])]
 for label,get in [('old_K5',lambda r:r['old_K5']),('old_Hstrict',lambda r:r['old_Hstrict']),('relocated_K5',lambda r:r['preferred']['point']['K5'])]:
  vv=[get(r) for r in found];d[label]={'same_owner_exit_le6':sum(v['min_owner_exit_pct'] is not None and v['min_owner_exit_pct']<=6 for v in vv),'positive_spill_centers':sum(v['positive_spill_m']>0 for v in vv),'direct_acc1000':sum(v['accum_cells']>=1000 for v in vv),'near7x7_major_acc1000':sum(v['near7x7_accum_max']>=1000 for v in vv),'near7x7_positive_spill_point_count_sum':sum(v['near7x7_positive_spill_count'] for v in vv),'max_spill_center_m':max(v['positive_spill_m'] for v in vv),'median_relief_3x3_m':float(np.median([v['relief_3x3_m'] for v in vv]))}
 d['changed_outlet_vs_old_K5']=sum(r['old_K5']['outlet_id']!=r['preferred']['point']['K5']['outlet_id'] for r in found)
 d['selected_urban_centers_existing_population']=sum(r['preferred']['point']['urban_existing_cell'] for r in found)
 d['shore_separate_at_selected_radius']=sum(r['preferred']['shore_terminal'] is not None for r in found)
 results[sel]=d
out={'source_ledger_sha256':hashfile(src/'site-candidate-ledger.json'),'actual_center_records_verified':verified,'actual_shore_records_verified':terms,'397_original_ids_and_population_still_frozen':True,'new_candidate_centers_unique_same_owner_catchment':True,'summaries':results,'records':records,'limits':'Geometry+K5/Hstrict exact D8 contacts only. No actual flood depth/river crossing/supply or land-use permit. New center site is an alternate representative point within existing catchment; no population transfer, and actual port, airport and rail/road accessibility remain distinct.'}
(o/'site-d8-qa.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(results,indent=2))
