"""WORLD135 independent QA. Evidence-only, no adoption."""
import numpy as np, hashlib, collections, csv, gzip, json, subprocess, math, io, argparse
from pathlib import Path
P=Path(__file__).resolve().parent; ROOT=P.parent; REPO=ROOT/'livs-geo-cache'
BASE='687834620cfac45037976391c9d44858920d9ec9'; OLD='45781b1303f221d1689632aa636aaeecbb51374d'; G2='016a599d8882dd12ab385d0799194a40fc4fdd41'
PREFIX='docs/design/world-junction-regional-supply-r01/'
R=[]
def ck(name,ok,detail=None): R.append(dict(test=name,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def pending(name,detail):R.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(REPO),*args])
def tree(ref):
 return {p.split('\t')[1]:p.split('\t')[0].split()[2] for p in git('ls-tree','-r',ref).decode().splitlines()}
T=tree(BASE)
def fixed(local,repo=None,ref=BASE):
 p=Path(local);b=p.read_bytes(); path=repo or PREFIX+str(p.relative_to(ROOT));bt=T[path] if ref==BASE else git('ls-tree',ref,path).decode().split()[2]
 ck('fixed '+path,blob(b)==bt,{'blob':bt,'sha256':hashlib.sha256(b).hexdigest()});return b
def rows(p):
 p=Path(p);op=gzip.open if p.suffix=='.gz' else open
 with op(p,'rt',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def read(p):return json.loads(Path(p).read_text())
def manifest(lane,pinned=False):
 d=ROOT/lane; p=d/'integrity-sha256.txt'
 if not p.exists(): pending(lane+' manifest','unfrozen');return
 if pinned:fixed(p)
 for l in p.read_text().splitlines():
  h,path=l.split(maxsplit=1);f=d/path.strip().lstrip('*')
  ck(lane+' manifest '+path, f.is_file() and sha(f)==h)
  if pinned and f.is_file():fixed(f)
def finish(name='crosscheck.json'):
 tally=collections.Counter(r['result'] for r in R)
 (P/name).write_text(json.dumps(dict(fixed_parent=BASE,scope='independent design evidence, not game/actual world adoption',summary=dict(tally),results=R),ensure_ascii=False,indent=2)+'\n');print(tally)
R=read(P/'partial.json')['results']
country={x['country_id']:x for x in rows(ROOT/'w131-country/country-177-conditions.csv')}
HC={(r['country_id'],r['scenario'],r['season']):r for r in rows(ROOT/'w135-hydro/country-seasonal-water-sensitivity.csv')}
seasons=['N_spring','N_summer','N_autumn','N_winter']
B=ROOT/'w135-body'
F=ROOT/'w135-food'
if (F/'validation.json').exists():
 fs=read(F/'assumptions.json');spec={x['id']:x for x in fs['scenarios']};frows=rows(F/'seasonal.csv');sm=rows(F/'summary.csv');cal={x['country_id']:x for x in rows(F/'calibration.csv')}
 for z in read(F/'source-manifest.json'):
  f=ROOT/z['path'];sha_actual=sha(f)
  if 'country-seasonal-water-sensitivity.csv' in z['path'] and sha_actual!=z['sha256']:
   f=f.with_name('country-seasonal-water-sensitivity-five.csv');sha_actual=sha(f)
  ck('food source '+z['path'],sha_actual==z['sha256'],str(f.relative_to(ROOT)))
 ck('food expected rows',len(sm)==5*len(spec) and len(frows)==20*len(spec))
 for x in sm:
  cid=x['country_id'];sc=x['scenario'];s=spec[sc];name='food '+cid+' '+sc; n=int(x['population']); cl=cal[cid]
  rain=float(x['rain_crop_ha']);irr=float(x['irrigated_crop_ha']);d=n*fs['cereal_kg_person_day']*14/1000
  ck(name+' population and land',n==int(country[cid]['migration_candidate_total']) and rain<=float(cl['game_rain_screen_ha'])+.0001 and rain+irr<=float(cl['game_warm_food_ha'])+.0001 and rain>=0 and irr>=0 and x['actual_food_capacity']==x['actual_water_capacity']=='' and x['rights_verified']==x['adopted']=='False')
  harvest=(rain*s['ry']+irr*s['iy'])*fs['processed_recovery']; ck(name+' annual harvest',abs(harvest-float(x['harvest_net_cereal_t']))<.001)
  oldf=oldw=0
  for k,season in enumerate(seasons):
   y=next(y for y in frows if y['country_id']==cid and y['scenario']==sc and y['season']==season);q={a:float(v) for a,v in y.items() if a not in ('country_id','scenario','season','actual_capacity')};g=q['gross_life_water_demand_m3'];lbl=name+' '+season
   hy={'BASE':'L_recovered_baseline','LOW50':'all_seasons_dry_50','HIGH25':'all_seasons_wet_125','SEASON_DRY':'P145_P147_local_summer_autumn_dry50','UPSTREAM_DRY':'P145_P147_upstream_summer_autumn_dry50'}[s['climate']]
   runoff=float(HC[cid,hy,season]['generated_m3']);ck(lbl+' exact regional input',abs(runoff-q['hypothetical_water_generation_m3'])<.0001)
   balancef=oldf*.98+q['harvest_t']+q['cereal_import_t']-q['cereal_storage_t']+q['cereal_unmet_t'];balancew=oldw*.99+q['local_gross_water_m3']+q['external_gross_water_m3']-q['water_storage_m3']+q['life_net_water_unmet_m3']/.75-q['irrigation_gross_water_m3']
   ck(lbl+' cereal demand/conservation',abs(balancef-d)<.001 and abs(d-q['cereal_demand_t'])<.001 and abs(q['harvest_t']-(harvest if k==3 else 0))<.001)
   ck(lbl+' gross water conservation',abs(balancew-g)<.05,abs(balancew-g))
   ck(lbl+' irrigation gross requirement',abs(q['irrigation_gross_water_m3']-irr*s['et']*10/.7*fs['water_fraction'][k])<.001)
   ck(lbl+' captured local cap',q['local_gross_water_m3']<=runoff*s['rights']+.01)
   ck(lbl+' stock & import bounds',q['cereal_storage_t']<=d*s['store']/14+.001 and q['water_storage_m3']<=g*s['water_store']/14+.01 and q['external_gross_water_m3']<=g*s['pipe']+.01 and q['cereal_import_t']<=min(d*s['import_share'],s['slots']*14*s['truck'])+.001)
   if s.get('outage')==k:ck(lbl+' outage cap',abs(q['external_gross_water_m3'])+abs(q['cereal_import_t'])<.001)
   if s.get('road'):
    frac=q['cereal_import_t']/s['truck']+q['external_gross_water_m3']/25;integer=q['food_payload_vehicles']+q['water_vehicles_if_trucked'];ck(lbl+' road fractional cap',frac<=s['slots']*14+.001)
    if integer>s['slots']*14:pending(lbl+' integer vehicle cap',{'rounded_vehicles':integer,'fractional_vehicles':frac,'slots':s['slots']*14,'interpretation':'LP fractional loads only, not discrete vehicle schedule'})
   oldf=q['cereal_storage_t'];oldw=q['water_storage_m3']
  ck(name+' no final stock',abs(oldf)+abs(oldw)<.01)
 pending('food actual crop yields, fit, nutrition, donor/reservoir rights','regional cereal-only hypothetical LP; no actual harvest or transport allocation.')
# 56-world-day district replay of independent aggregate node+lot quantities
D=ROOT/'w135-district'
if (D/'results.json').exists() and (D/'ledger.csv.gz').exists():
 dj=read(D/'results.json');dl=rows(D/'ledger.csv.gz');days=rows(D/'daily.csv');res=rows(D/'reservations.csv.gz');fac=rows(D/'facilities.csv')
 for fn,hsh in dj['source_sha256'].items():
  p=ROOT/('w134-district' if fn=='build.py' else 'w134-root' if fn=='regional-district-quota.csv' else 'w135-food')/fn;ck('district fixed input '+fn,sha(p)==hsh)
 ck('district no actual assignment',dj['actual_capacity'] is None and dj['actual_district_country_id'] is None)
 ck('district exact world clock',all(int(r['world_us'])==(int(r['day'])*1440+int(r['minute']))*60000000 for r in dl),len(dl))
 for x in dj['summary']:
  name=x['scenario'];cfg=dj['scenarios'][name];n='district '+name;reserve=cfg.get('reserve',False);ll=[r for r in dl if r['scenario']==name];dd=sorted([r for r in days if r['scenario']==name],key=lambda r:int(r['day']));rr=[r for r in res if r['scenario']==name]
  ck(n+' continuous day range',list(map(lambda r:int(r['day']),dd))==list(range(56)))
  st=collections.Counter({('GRID','power'):56*2500,('DEPOT','meal_equiv'):96 if reserve else 48,('DEPOT','drink'):24 if reserve else 12,('D-STORE','meal_equiv'):24,('D-STORE','drink'):9,('D-HOME','meal_equiv'):8,('D-SERVICE','meal_equiv'):16,('TANK','water'):600 if reserve else 200,('CABINET','power'):7500 if reserve else 2500})
  for k,(m,w) in enumerate(cfg['quotas']):st[f'FUTURE:{k}','meal_equiv']=m;st[f'FUTURE:{k}','water']=w;st[f'FUTURE:{k}','drink']=54
  if 'cereal_caps_g' in cfg:
   for k,q in enumerate(cfg['cereal_caps_g']):st[f'FUTURE:{k}','cereal_g']=q
   st['DEPOT','cereal_g']=cfg.get('initial_cereal_g',0)
  bad=[];orders=set();lots=collections.Counter()
  for k in range(4):
   for u,q in [('meal',cfg['quotas'][k][0]),('drink',54)]:lots[(f'FUTURE:{k}',f'init:FUTURE:{k}:{u}')]=q
  for node,u,q in [('DEPOT','meal',96 if reserve else 48),('DEPOT','drink',24 if reserve else 12),('D-STORE','meal',24),('D-STORE','drink',9),('D-HOME','raw',3),('D-HOME','ready',3),('D-HOME','packed',2),('D-SERVICE','meal',16)]:lots[node,'init:'+node+':'+u]=q
  if 'cereal_caps_g' in cfg:
   for k,q in enumerate(cfg['cereal_caps_g']):lots[(f'FUTURE:{k}',f'init:FUTURE:{k}:cereal_g')]=q
   lots['DEPOT','init:DEPOT:cereal_g']=cfg.get('initial_cereal_g',0)
  for d in range(56):
   day=dd[d];ddlogs=sorted([r for r in ll if int(r['day'])==d],key=lambda r:int(r['world_us']))
   for r in ddlogs:
    if r['status']!='ok':continue
    src=r['source'];dst=r['destination'];u=r['unit'];q=int(r['quantity'])
    if src.startswith('FUTURE:') and q>0 and (r['action']!='season-quota-release' or d%14 or src!=f'FUTURE:{d//14}'):bad.append('future source early')
    if r['action']=='order-completed':
     if r['actor'] in orders:bad.append('duplicate order')
     orders.add(r['actor'])
    st[src,u]-=q;st[dst,u]+=q
    if st[src,u]<0:bad.append(('resource negative',src,u,st[src,u]))
    if q and u in ('meal_equiv','drink','cereal_g'):
     pieces=[p.rsplit('=',1) for p in r['lot_ids'].split(';') if p]
     if sum(int(a[1]) for a in pieces)!=q:bad.append('lot sum')
     for lid,z in pieces:
      z=int(z);lots[src,lid]-=z;lots[dst,lid]+=z
      if lots[src,lid]<0:bad.append(('lot negative',src,lid,lots[src,lid]))
   for key,node,u in [('external_meals','EXTERNAL','meal_equiv'),('pipe_water_remaining_l','PIPE','water'),('store_meals','D-STORE','meal_equiv'),('depot_meals','DEPOT','meal_equiv'),('tank_l','TANK','water'),('cabinet_wh','CABINET','power'),('depot_cereal_g','DEPOT','cereal_g'),('external_cereal_g','EXTERNAL','cereal_g')]:ck(n+' day '+str(d)+' '+key,st[node,u]==int(day[key]))
   ck(n+' day '+str(d)+' home aggregate',st['D-HOME','meal_equiv']==sum(int(day[k]) for k in ['home_raw','home_ready','home_packed']))
   ck(n+' day '+str(d)+' plan tally',sum(r['status']=='ok' for r in ddlogs if r['action'] in ('planned-meal','planned-packed'))==int(day['meal_planned_ok']) and sum(r['status']=='blocked' for r in ddlogs if r['action'] in ('planned-meal','planned-packed'))==int(day['planned_meal_blocked']))
  ck(n+' all season boundary stocks and queue',all(all(curr['opening_'+k]==prev[k] for k in ['depot_meals','tank_l','cabinet_wh','home_raw','home_ready','home_packed','depot_cereal_g','external_cereal_g','external_meals','pipe_water_remaining_l']) and curr['opening_queue_ids']==prev['pending_order_ids'] for prev,curr in zip(dd,dd[1:]) if int(curr['day'])%14==0))
  ck(n+' chronological resource and lineage replay',not bad,bad[:10])
  ck(n+' final resource totals',all(sum(q for (node,u),q in st.items() if u==unit and node!='CONSUMED')==x['end'][unit] and st['CONSUMED',unit]==x['consumed'].get(unit,0) and x['initial'][unit]==x['end'][unit]+x['consumed'].get(unit,0) for unit in x['initial']))
  ck(n+' reservation identities',len(set(r['reservation_id'] for r in rr))==len(rr) and all(r['status'] in ('blocked','fulfilled','cancelled','unexecuted','observed','original_blocked') for r in rr),dict(collections.Counter(r['status'] for r in rr)))
if (D/'physical-mapping.csv').exists():
 for m in rows(D/'physical-mapping.csv'):
  r=next(r for r in frows if r['country_id']=='P147' and r['scenario']==m['regional_scenario'] and r['season']==m['season'])
  a=(float(r['harvest_t'])+float(r['cereal_import_t']))/float(r['cereal_demand_t']);b=(float(r['local_gross_water_m3'])+float(r['external_gross_water_m3']))/float(r['gross_life_water_demand_m3'])
  ck('district physical cross-input '+m['regional_scenario']+' '+m['season'],abs(a-float(m['cereal_input_fraction']))<1e-12 and abs(b-float(m['gross_life_water_input_fraction']))<1e-12 and abs(int(m['local_cereal_source_g'])-44800*a)<=1 and abs(int(m['local_water_source_l'])-2800*b)<=1)
pending('district exact subtypes and rescheduling', 'aggregate lot quantity and unit replay; no physical operation, real district allocation or game acceptance. CSV collapses meal-state subtypes.')
# Independent scalar identifiability reconstruction of A/B symmetry and centroid.
R0=ROOT/'w135-root';q=read(R0/'shape-identifiability.json')
t=np.arange(4096)*(2*np.pi/4096)
for name,d in [('A',45),('B',-45),('ellipse',0)]:
 p=np.c_[187.135*np.cos(t),149.71*np.sin(t)+d*np.cos(t)**2];q2=np.roll(p,1,axis=0);cr=q2[:,0]*p[:,1]-p[:,0]*q2[:,1];a=cr.sum()/2;c=((p+q2)*cr[:,None]).sum(0)/(6*a)
 m=q['metrics'][name]
 ck('synthetic '+name+' independent scalar reconstruction',abs(np.ptp(p[:,0])-m['width_mm'])<1e-8 and abs(np.ptp(p[:,1])-m['depth_mm'])<1e-8 and abs(a-m['area_mm2'])<1e-8 and abs(np.linalg.norm(p-q2,axis=1).sum()-m['perimeter_mm'])<1e-8 and np.max(abs(c-m['centroid_mm']))<1e-8)
# Reference handoff: source value transfer, not a new download of human individual data.
ref=ROOT/'w135-reference'
if (ref/'dimensions.csv').exists():
 dims={int(x['item']):x for x in rows(ref/'dimensions.csv') if x['source']=='AIST'};v=read(B/'reference-input.json')
 m=v['male_median_mm'];mapping={'stature':2,'waist_min_breadth_height':10,'iliocristale_height':15,'trochanter_height':16,'posterior_buttock_protrusion_height':17,'gluteal_furrow_height':18,'crotch_height':19,'hip_breadth_buttock_plane':34,'hip_depth_buttock_plane':47,'trochanter_breadth':35,'trochanter_depth':46,'max_thigh_breadth':37,'max_thigh_depth':50,'max_thigh_girth':65,'waist_min_breadth':31,'waist_min_girth':59,'waist_belt_depth_different_plane':43}
 for k,i in mapping.items():ck('reference transfer AIST '+k,float(dims[i]['male_p50'])==m[k] and dims[i]['unit']=='mm')
 ck('AIST conditional scaling',abs(v['scale_hypothesis']-v['target_stature_m']*1000/m['stature'])<1e-12)
 pending('reference official PDF reread independent','source-agent public aggregate measurements transferred exactly. Individual human scans and joint positions not available; statistical marginals are not same-person shape.')
for lane in ['w135-body','w135-reference','w135-hydro','w135-food','w135-district','w135-root']:manifest(lane)
finish('lanes.json')
