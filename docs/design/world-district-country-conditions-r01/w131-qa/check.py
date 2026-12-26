"""Independent WORLD131 check runner, design fixtures only. Run from scratch or pass paths."""
import csv,gzip,json,hashlib,subprocess,collections,math,itertools,argparse
from pathlib import Path
import numpy as np
ap=argparse.ArgumentParser()
ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
ap.add_argument('--repo',type=Path)
ap.add_argument('--baseline-only',action='store_true')
args=ap.parse_args()
root=args.root.resolve()
repo=(args.repo or root/'livs-geo-cache').resolve()
out=Path(__file__).resolve().parent
fixed='ee9915224f9f28dfdd195f54ce4dc89c84675bfe'
results=[]
def verify(name,cond,detail=None):
 results.append(dict(test=name,result='PASS' if bool(cond) else 'FAIL',detail=detail))
def pending(name,detail):
 results.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
def source(path,expected=None):
 local=None
 if path.startswith('docs/design/world-production-inputs-r01/'):
  local=root/path.split('world-production-inputs-r01/',1)[1]
 elif path.endswith('territorial-allocation-candidate.npz'):
  local=root/'w121-transport/inputs/territorial-allocation-candidate.npz'
 else:
  local=root/'w130-country/source'/path.split('docs/design/',1)[1].replace('/','__')
 if local.is_file():
  blob=local.read_bytes()
  tree=subprocess.check_output(['git','-C',str(repo),'ls-tree',fixed,path]).decode().split()
  actual=hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()
  if len(tree)<3 or actual!=tree[2]: raise RuntimeError('source mismatch '+path)
 else: blob=subprocess.check_output(['git','-C',str(repo),'show',fixed+':'+path])
 sha=hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()
 if expected: verify('source '+path,sha==expected,sha)
 return blob
def csvdata(raw):
 return list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
def rows(f):
 op=gzip.open if str(f).endswith('.gz') else open
 with op(f,'rt',encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
def filemap(rows_,key):
 m={r[key]:r for r in rows_};verify('unique '+key,len(m)==len(rows_));return m
def rect_intersect(a,b):
 return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
def contains(a,b):
 return a[0]<=b[0]<=b[2]<=a[2] and a[1]<=b[1]<=b[3]<=a[3]
import io
prefix='docs/design/world-177-natural-review-r01/ledger/'
w130='docs/design/world-production-inputs-r01/'
ref=filemap(csvdata(source(prefix+'country-ledger-177.csv','0e91a1fc14c141340d842ae72e5e0a3b9b1e7b1d')),'country_id')
ns=json.loads(source(prefix+'numeric-namespace-contract.json','6587d21bda3153c55e9de9a631e90ffbffe6c78e'))
data=np.load(io.BytesIO(source(prefix+'territorial-allocation-candidate.npz','63bdacfc922c8874a2b66611db42a8afd76ea74c')))
raster=data['territorial_index_candidate'];land=data['physical_land_candidate'];status=data['allocation_status']
old=filemap(csvdata(source(w130+'w130-country/country-177.csv')),'country_id')
refcodes={k:int(r['stable_grid_index']) for k,r in ref.items()}
new=set('P'+str(i) for i in range(143,148))
detached={int(x['W108_current_detached_numeric_code']):int(x['cells']) for x in ns['W108_active_detached_preserved']}
verify('177 countries stable exact',len(ref)==len(old)==177 and set(old)==set(ref) and all(int(old[k]['stable_grid_index'])==v for k,v in refcodes.items()))
verify('reserved not countries',set(refcodes.values()).isdisjoint({0,173,174,*detached}))
verify('P143 code 175',refcodes['P143']==175)
verify('209 detached',detached[209]==545)
verify('exact detached population of raster cells and status',sum(detached.values())==697 and all(int(np.sum((raster==k)&(status==6)&land))==v for k,v in detached.items()) and int(np.sum(status==6))==697)
verify('exact 4043 assigned cells',int(np.sum(np.isin(raster,[refcodes[k] for k in new])&(status==3)&land))==4043)
verify('legacy no unsupported population',all(not r['actual_population'] and not r['actual_capacity'] for r in old.values()))
verify('old 100% reserve worldwide totals',[sum(int(r['migration_candidate_'+f]) for r in old.values()) for f in ('total','urban','rural')]==[500000000,350000000,150000000])
d=json.loads(source(w130+'w130-root/district-fixture.json'))
bounds={b['id']:(b['xmin'],b['zmin'],b['xmax'],b['zmax']) for b in d['buildings']}
verify('200x160 base and 8 places',d['extent_m']==[200,160] and len(bounds)==8)
verify('no footprint overlap',not any(rect_intersect(a,b) for a,b in itertools.combinations(bounds.values(),2)))
verify('all footprints within base',all(contains((0,0,200,160),b) for b in bounds.values()))
ex=d['EX01_room_bound_height_m']
verify('EX01 room dimensions retained',contains(bounds['D-HOME'],ex[:4]) and [ex[2]-ex[0],ex[3]-ex[1],ex[4]]==[6,5,2.7])
verify('base paths numeric lengths',all(abs(math.dist(d['nodes'][e['from']],d['nodes'][e['to']])-e['length_m'])<1e-9 for e in d['paths']) and abs(sum(e['length_m'] for e in d['paths'])-473)<1e-9)
hg=csvdata(source(w130+'w130-human/acceptance-r02.csv'))
g=csvdata(source(w130+'w130-chapters/chapter-acceptance.csv'))
verify('115 human and 202 chapters still untested',len(hg)==115 and all(x['game_pass']=='False' for x in hg) and len(g)==202 and all(x['game_status']=='UNTESTED' for x in g))
# Peer artifacts, schema-specific external check functions appended separately below.
def district():
 p=root/'w131-district/district-input.json'
 if not p.exists():pending('district output','missing');return
 x=json.loads(p.read_text())
 bb={b['id']:tuple(b['bbox']) for b in x['buildings']}
 verify('district exact W130 footprints',bb==bounds)
 verify('district extent',x['extent']==d['extent_m'],x['extent'])
 ids=[]
 for b in x['buildings']:
  for floor in b.get('floorplans',[]):
   rooms=floor['rooms']; box=b['bbox']; hall=floor['hall']
   verify(b['id']+':'+str(floor['floor'])+' hall contained',contains(box,hall))
   verify(b['id']+':'+str(floor['floor'])+' rooms disjoint',not any(rect_intersect(a['bbox'],z['bbox']) for a,z in itertools.combinations(rooms,2)))
   for r in rooms:
    ids.append(r['id'])
    verify(r['id']+' room contained/no hall overlap',contains(box,r['bbox']) and not rect_intersect(r['bbox'],hall))
    if 'turn_zone' in r:
     verify(r['id']+' clear turn',contains(r['bbox'],r['turn_zone']) and not any(rect_intersect(r['turn_zone'],i['bbox']) for i in r['items']))
    for j,i in enumerate(r['items']):
     verify(r['id']+' item '+str(j)+' containment',contains(r['bbox'],i['bbox']) and contains(r['bbox'],i['service_clear']))
     verify(r['id']+' item '+str(j)+' no footprint collisions',not any(rect_intersect(i['bbox'],z['bbox']) for z in r['items'][j+1:]))
    if 'EX01' in r:
     verify('exact EX01 source geometry',r['EX01']['bbox']==ex[:4] and r['EX01']['height']==ex[4])
 verify('room unique IDs',len(set(ids))==len(ids))
 return x
def country():
 p=root/'w131-country/country-177-conditions.csv'
 q=root/'w131-country/new-five-cell-allocation.csv.gz'
 if not p.exists() or not q.exists():pending('country output','missing');return
 m=filemap(rows(p),'country_id')
 verify('country 177 exact key set',set(m)==set(ref))
 verify('country 177 exact codes',all(int(r['stable_grid_index'])==refcodes[k] for k,r in m.items()))
 verify('country actual population/capacity blank',all(not r['actual_population'] and not r['actual_capacity'] for r in m.values()))
 rr=rows(q)
 codes=set(refcodes[k] for k in new)
 verify('country five assigned cell list length',len(rr)==4043)
 seen=set()
 for r in rr:
  y=int(r['row']);x=int(r['col']);code=int(r['stable_grid_index'])
  k=r['country_id'];id0=int(r['cell_id'])
  verify('cell '+str(id0),k in new and code==refcodes[k] and code==raster[y,x] and status[y,x]==3 and land[y,x] and (y,x) not in seen and id0==y*raster.shape[1]+x)
  seen.add((y,x))
 # A detached cell cannot be mistaken as assigned P143 despite old numeric namespace.
 y,x=np.argwhere(raster==209)[0]
 verify('negative detached claim independently rejected',not (int(raster[y,x])==refcodes['P143'] and int(status[y,x])==3 and land[y,x]))
 verify('exact assigned cell coverage',seen==set(zip(*np.where(np.isin(raster,list(codes))&(status==3)&land))))
 for k,r in m.items():
  verify(k+' migration counts equal W130',all(r['migration_candidate_'+f]==old[k]['migration_candidate_'+f] for f in ('total','urban','rural')))
  verify(k+' coarse conditions count bounded',0<=int(r['Hstrict_screen2_cells'])<=int(r['Hstrict_screen6_cells'])<=int(r['Hstrict_screen12_cells'])<=int(r['total_design_land_cells']) and int(r['total_design_land_cells'])==np.count_nonzero((raster==refcodes[k])&land))
  verify(k+' actual supply/road capacity unknown',not r['actual_water_supply'] and not r['actual_road_capacity'])
 sensitivity={r['country_id']:r for r in rows(root/'w131-country/new-five-footprint-sensitivity.csv') if float(r['available_fraction'])==0.1}
 for k in new:
  selected=[r for r in rr if r['country_id']==k]
  verify(k+' exact budget split, eligible only; actual unknown',all(not r['actual_population'] and not r['actual_capacity'] and (int(r['eligible6'])==1 or (int(r['urban_candidate'])==0 and int(r['rural_candidate'])==0)) for r in selected) and sum(int(r['urban_candidate']) for r in selected)==int(sensitivity[k]['allocated_urban']) and sum(int(r['rural_candidate']) for r in selected)==int(sensitivity[k]['allocated_rural']) and all(int(sensitivity[k]['allocated_'+f])+int(sensitivity[k]['unallocated_'+f])==int(old[k]['W107_reference_budget_'+f]) for f in ('urban','rural')))
 verify('P147 conditional unresolved budget not hidden',sum(int(sensitivity['P147']['unallocated_'+f]) for f in ('urban','rural'))==94346)
 return m,rr
def assets_and_life(district_data):
 a=root/'w131-assets/fixtures.json'; l=root/'w131-life/fixture.json'
 if not a.exists() or not l.exists():pending('assets/life output','missing');return
 af=json.loads(a.read_text()); lf=json.loads(l.read_text()); am={f['id']:f for f in af['fixtures']}
 verify('asset IDs unique/positive dimensions',len(am)==len(af['fixtures']) and all(len(f['dimensions_m'])==3 and min(f['dimensions_m'])>0 for f in am.values()))
 verify('asset places exist',all(set(f['places'])<=set(bounds) for f in am.values()))
 verify('asset bases match',af['base']==fixed)
 if district_data:
  for b in district_data['buildings']:
   for f in b.get('floorplans',[]):
    for rom in f['rooms']:
     for i,item in enumerate(rom['items']):
      k=item.get('fixture_type_id')
      if k:
       v=item['bbox']; dim=[v[2]-v[0],v[3]-v[1],item['height']]
       verify(rom['id']+'/'+str(i)+' asset placement '+k,k in am and np.allclose(sorted(dim[:2]),sorted(am[k]['dimensions_m'][:2]),atol=0.00011) and abs(dim[2]-am[k]['dimensions_m'][2])<0.00011 and b['id'] in am[k]['places'])
      else:pending(rom['id']+'/'+str(i)+' asset not linked',item['type']+' generic placeholder; model design not verified')

 verify('life links exact asset IDs',set(lf['asset_links'].values())<=set(am))
 verify('life places exact entry mappings',lf['places']=={b['id']:b['entry'] for b in d['buildings']})
 verify('calendar',lf['clock']['day_minutes']==1440 and lf['clock']['real_seconds_per_game_day']==7200 and lf['clock']['days_per_month']*lf['clock']['months_per_year']==56)
 ids={p['id'] for p in lf['people']}
 verify('life unique ID and places',len(ids)==len(lf['people']) and all(p['start_place'] in bounds for p in lf['people']))
 events=rows(root/'w131-life/event-log.csv')
 schedules=rows(root/'w131-life/schedule.csv')
 groups=collections.defaultdict(list)
 edges={frozenset((e['from'],e['to'])):e['length_m'] for e in d['paths']}
 for i,r in enumerate(events):
  rlabel='life event '+str(i)
  groups[r['scenario']].append(r)
  start,end,req=map(int,(r['start_min'],r['end_min'],r['requested_min']))
  verify(rlabel+' time/identity',r['actor_id'] in ids and r['place_id'] in bounds and 0<=req<=start<=end<=1440 and r['world_time_us']==str(start*60000000) and r['end_world_time_us']==str(end*60000000) and int(r['real_elapsed_seconds'])==end*5)
  if r['route']:
   rt=r['route'].split('>')
   verify(rlabel+' route',all(z in d['nodes'] for z in rt) and all(frozenset(e) in edges for e in zip(rt,rt[1:])) and abs(sum(edges.get(frozenset(e),-999) for e in zip(rt,rt[1:]))-float(r['travel_m']))<1e-6 and [float(r['position_x_m']),float(r['position_z_m'])]==d['nodes'][rt[-1]])
  if r['action']=='rest_minigame' and r['status']=='ok':
   verify(rlabel+' rest elapsed, not skip',end-start==10)
 finals=json.loads((root/'w131-life/final-states.json').read_text())
 verify('all scheduled slots per scenario',len(groups)==len(finals) and all(len(v)==len(schedules) for v in groups.values()))
 balances=[]
 for sc,f in finals.items():
  verify(sc+' same persistent Liv IDs, common day clock',set(f['state'])==ids and f['clock']['world_min']==1440 and f['clock']['world_time_us']=='86400000000' and f['clock']['real_elapsed_seconds']==7200)
  verify(sc+' inventories and balances nonnegative',min(f['inventory'].values())>=0 and min(f['balances'].values())>=0)
  tx=f['transactions'];verify(sc+' transaction IDs unique',len({t['id'] for t in tx})==len(tx))
  balances.append(sum(f['balances'].values()))
 verify('money totals conserved',len(set(balances))==1,balances)
 snap=json.loads((root/'w131-life/snapshot-normal.json').read_text())
 verify('snapshot scope and IDs',snap['world_id']==lf['world_id'] and snap['branch_id']==lf['branch_id'] and set(snap['state'])==ids)
 if district_data:
  rm={r['id']:(b,r) for b in district_data['buildings'] for f in b.get('floorplans',[]) for r in f['rooms']}
  rb=root/'w131-life/room-action-bridge.csv'
  if rb.exists():
   rbrows=rows(rb);verify('room-action bridge row alignment',len(rbrows)==len(events))
   for i,(r,e) in enumerate(zip(rbrows,events)):
    verify('room action '+str(i)+' matches event',all(r[k]==e[k] for k in ('scenario','actor_id','action','requested_min','start_min','end_min','status','place_id')))
    if r['room_id'] in rm:
     bb,rom=rm[r['room_id']];verify('room action '+str(i)+' room belongs to place',bb['id']==r['place_id'])
    elif r['room_id']=='D-NATURE:garden':
     g=next(b['garden'] for b in district_data['buildings'] if b['id']=='D-NATURE')
     verify('room action '+str(i)+' garden exists as separate outdoor place',r['place_id']=='D-NATURE' and contains(bounds['D-NATURE'],g['bench']['bbox']))
    elif r['room_id']:pending('room action '+str(i)+' non-interior room',r['room_id'])

   br=json.loads((root/'w131-life/room-bridge-results.json').read_text())
   for f,h in br['source_sha256'].items():verify('room bridge exact source '+f,hashlib.sha256((root/f).read_bytes()).hexdigest()==h)
   pending('garden physical usage','garden reference exists, path/contact and separate ramp connection not verified')
   pending('dining placement and occupancy','one chair; three diners; generic table differs from FX03 by 0.2m; consumption only')
 pending('life/bridge actual namespace sharing','both fixtures synthetic; life world and bridge world different IDs; same values of clock semantics only, no common save or actual game')
def bridge():
 p=root/'w131-bridge/bridge-fixture.json'
 if not p.exists():pending('bridge output','missing');return
 b=json.loads(p.read_text())
 verify('bridge correct version and origin',b['base']==fixed and b['origin_ex01_m']==[100,0,80] and b['raster_namespace']=='W108')
 for k in ['marker','door','inward','outside']:
  m=b[k];x,y,z=np.array(m['ex01_m'])-np.array(b['origin_ex01_m'])
  verify('bridge '+k,np.allclose(m['enu_m'],[x,z,y]) and np.allclose(m['native_m'],[x,y,-z]) and np.allclose(m['native_horizontal_mm'],[1000*x,-1000*z]))
 # Cross-check explicit wrong sign and scaled units on same anchor.
 def correct_native(m):
  x,y,z=np.array(m['ex01_m'])-np.array(b['origin_ex01_m'])
  return np.allclose(m['native_m'],[x,y,-z]) and np.allclose(m['native_horizontal_mm'],[1000*x,-1000*z])
 import copy
 bad=copy.deepcopy(b['marker']);bad['native_m'][2]*=-1
 verify('negative wrong north marker independently rejected',not correct_native(bad))
 bad=copy.deepcopy(b['marker']);bad['native_horizontal_mm']=bad['native_m'][:2]
 verify('negative mm/metre confusion independently rejected',not correct_native(bad))
 verify('bridge asymmetric marker',b['marker']['enu_m']==[1,2,3] and b['marker']['native_m']==[1,3,-2])
 verify('bridge door exact district entry',[b['door']['ex01_m'][0],b['door']['ex01_m'][2]]==d['nodes']['H'] and b['inward']['native_m'][2]<b['door']['native_m'][2]<b['outside']['native_m'][2])
 inv={v:k for k,v in refcodes.items()}
 for k,s in b['raster_samples'].items():
  y,x=s['row_col'];code=int(k);verify('bridge sample '+k,int(raster[y,x])==code and s['country_id']==inv.get(code))
 rr=rows(root/'w131-bridge/raster-summary.csv')
 for r in rr:
  code=int(r['code']);mask=raster==code
  verify('bridge full raster count code '+str(code),r['country_id']==(inv.get(code) or '') and int(r['cells'])==np.count_nonzero(mask) and int(r['land_cells'])==np.count_nonzero(mask&land) and int(r['new_candidate_cells'])==np.count_nonzero(mask&(status==3)) and int(r['detached_cells'])==np.count_nonzero(mask&(status==6)))
 def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
 s=json.loads((root/'w131-bridge/save-fixture.json').read_text());verify('bridge save sha',hashlib.sha256(canonical(s['state'])).hexdigest()==s['sha256'])
 verify('bridge tick exact decimal beyond JS safe integer',s['state']['tick_id']=='9007199254740993')
 c=b['clock']; before,after=c['before'],c['after_rest']
 verify('bridge rest elapsed not skip, identities and location retained',int(after['world_time_us'])-int(before['world_time_us'])==60*12*1000000 and int(after['tick_id'])-int(before['tick_id'])==1 and after['entities']==before['entities'] and c['world_year_days']==56)

 cp=root/'w131-bridge/cross-lane-results.json'
 if cp.exists():
  cr=json.loads(cp.read_text())
  paths={'district':'w131-district/district-input.json','life':'w131-life/fixture.json','save':'w131-life/snapshot-normal.json','assets':'w131-assets/fixtures.json','country':'w131-country/country-177-conditions.csv'}
  for k,f in paths.items():verify('bridge cross-lane file hash '+k,hashlib.sha256((root/f).read_bytes()).hexdigest()==cr['file_sha256'][k])
  for v in cr['entry_anchors']:
   o=v['entry_anchor'];n=v['entry_id'];verify('bridge life anchor '+v['place_id'],[o['ex01_m'][0],o['ex01_m'][2]]==d['nodes'][n] and np.allclose(o['native_m'],[o['ex01_m'][0]-100,o['ex01_m'][1],80-o['ex01_m'][2]]))
def root_sites():
 p=root/'w131-root/site-bindings.csv';q=root/'w131-root/site-markers.csv'
 if not p.exists() or not q.exists():pending('site input','missing');return
 ss=filemap(rows(p),'hub_id');hubs=filemap(csvdata(source(w130+'w130-urban/hub-crosswalk.csv')),'hub_id')
 for k,v in ss.items():
  verify(k+' site preserved W130 id/coords/code',k in hubs and v['country_id']==hubs[k]['country_id'] and v['W105_cell_id']==hubs[k]['W105_cell_id'] and float(v['lon'])==float(hubs[k]['longitude']) and float(v['lat'])==float(hubs[k]['latitude']) and int(v['W108_grid_index'])==refcodes[v['country_id']])
  verify(k+' actual site unknown',not v['actual_site_location'] and not v['actual_support_and_footprint'] and v['fixture_site_adopted']=='False')
 mm=collections.defaultdict(dict)
 for r in rows(q):mm[r['hub_id']][r['marker']]=r
 for hub,m in mm.items():
  verify(hub+' marker coverage',len(m)==27)
  c,e,n,u=[m[k] for k in ['center','east','north','up']]
  verify(hub+' geographic actual directions',float(e['longitude_deg'])>float(c['longitude_deg']) and float(n['latitude_deg'])>float(c['latitude_deg']) and abs(float(u['radial_height_m'])-float(c['radial_height_m'])-3)<1e-7)
  for name,v in m.items():
   verify(hub+'/'+name+' local axes',abs(float(v['EX01_x_m'])-100-float(v['E_m']))<1e-7 and abs(float(v['EX01_z_m'])-80-float(v['N_m']))<1e-7 and abs(float(v['EX01_y_m'])-float(v['U_m']))<1e-7)
 metadata=json.loads((root/'w131-root/site-binding-results.json').read_text())
 srcs={'hub':'w130-urban/hub-crosswalk.csv','pilot':'w130-urban/W129-pilot-results.csv','country':'w130-assets/country-content-177.csv','district':'w130-root/district-fixture.json'}
 for label,path in srcs.items():verify('site input exact source '+label,hashlib.sha256(source(w130+path)).hexdigest()==metadata['source_sha256'][label])
 x=json.loads((root/'w131-root/next-evidence.json').read_text())

 verify('root no production/adoption',x['scope']['no_runtime'] and not x['scope']['formal_adoption'] and not x['scope']['production_authorized'])
 gaps={r['gap_id'] for r in csvdata(source(w130+'w130-root/gap-routing.csv'))}
 listed={z for y in x['stages'] for z in y['gap']}
 verify('candidate evidence 43 existing gaps, not closures',len(listed)==43 and listed<=gaps)

if not args.baseline_only:
 dd=district()
 country()
 assets_and_life(dd)
 bridge()
 root_sites()
# Results finalized after schema-specific functions become available.
summary={s:sum(x['result']==s for x in results) for s in ('PASS','FAIL','NOT_VERIFIED')}
(out/'crosscheck.json').write_text(json.dumps({'snapshot':fixed,'scope':'Independent W131 design-input QA only; not runtime, construction, actual capacity, adoption, or G2a visual pass','summary':summary,'results':results},ensure_ascii=False,indent=2)+'\n')
print(summary)
if summary['FAIL']:print([x for x in results if x['result']=='FAIL'][:15]);raise SystemExit(1)
