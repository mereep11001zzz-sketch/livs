"""Independent WORLD133 design QA. No game / visual adoption."""
import csv,gzip,io,json,hashlib,subprocess,collections,math,itertools,argparse
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent);p.add_argument('--repo',type=Path);p.add_argument('--baseline-only',action='store_true');a=p.parse_args()
root=a.root.resolve(); repo=(a.repo or root/'livs-geo-cache').resolve(); out=Path(__file__).resolve().parent
BASE='45781b1303f221d1689632aa636aaeecbb51374d'; G2='016a599d8882dd12ab385d0799194a40fc4fdd41'
results=[]
def check(name,ok,detail=None):results.append(dict(test=name,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def pending(name,detail):results.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
def sha(d):return hashlib.sha256(d).hexdigest()
def blob(d):return hashlib.sha1(b'blob '+str(len(d)).encode()+b'\0'+d).hexdigest()
w131='docs/design/world-district-country-conditions-r01/'
w130='docs/design/world-production-inputs-r01/'
w132='docs/design/world-reference-production-evidence-r01/'
def source(path,ref=BASE,local=None):
 global root
 if local is None:local=root/path.split('/',3)[-1].split('/',1)[-1]
 if not Path(local).exists():local=None
 if local is None and path.startswith((w132,w131,w130)):
  local=root/path.split('/',3)[-1]
 if local and Path(local).exists():data=Path(local).read_bytes()
 else:data=subprocess.check_output(['git','-C',str(repo),'show',ref+':'+path])
 tree=subprocess.check_output(['git','-C',str(repo),'ls-tree',ref,path]).decode().split()
 check('source '+path, len(tree)>2 and blob(data)==tree[2],blob(data));return data
def jsrc(path,ref=BASE,local=None):return json.loads(source(path,ref,local))
def rsrc(path,ref=BASE,local=None):return list(csv.DictReader(source(path,ref,local).decode('utf-8-sig').splitlines()))
def rows(path):
 op=gzip.open if str(path).endswith('.gz') else open
 with op(path,'rt',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def read(path):return json.loads(Path(path).read_text())
def rect_contains(b,t):return b[0]<=t[0]<=t[2]<=b[2] and b[1]<=t[1]<=t[3]<=b[3]
def overlap(b,t):return min(b[2],t[2])-max(b[0],t[0])>1e-9 and min(b[3],t[3])-max(b[1],t[1])>1e-9
country={r['country_id']:r for r in rows(root/'w131-country/country-177-conditions.csv')}
def manifest(lane):
 d=root/lane; f=d/'integrity-sha256.txt'
 if not f.exists():pending(lane+' manifest','not frozen');return False
 for l in f.read_text().splitlines():
  h,fn=l.split(None,1); fn=fn.strip().lstrip('*'); q=d/fn
  check(lane+' manifest '+fn,q.is_file() and sha(q.read_bytes())==h,h)
 return True
def finish():
 summary=collections.Counter(x['result'] for x in results)
 (out/'lane-fast.json').write_text(json.dumps(dict(snapshot=BASE,scope='Independent design input QA only; no production, game, human visual or real capacity acceptance',summary=summary,results=results),ensure_ascii=False,indent=2)+'\n')
 print(dict(summary))

# independent root scalar Pareto reconstruction
rp=root/'w134-root'
if (rp/'area-constraint-results.json').exists():
 rr=read(rp/'area-constraint-results.json'); d=(root/'w132-body/results.json').read_bytes()
 check('scalar exact source SHA',sha(d)==rr['source_sha256'])
 z=np.array(rr['anchors_z_m']); ar=np.array(rr['anchors_area_m2']);sl=np.diff(ar)/np.diff(z)
 check('scalar lower bound',abs(abs(np.diff(sl)[0])/(z[1]-z[0])-rr['necessary_C2_somewhere_abs_A_second_derivative_lower_bound'])<1e-10)
 cc=rows(rp/'area-constraint-curves.csv')
 for r in rr['results']:
  tol=r['area_tolerance_pct']; group=[x for x in cc if float(x['area_tolerance_pct'])==tol]
  zs=np.array([float(x['height_mm'])/1000 for x in group]);v1=np.array([float(x['candidate_area_cm2'])/1e4 for x in group]);v0=np.interp(zs,z,ar)
  check('scalar '+str(tol)+' bounds/three anchors',np.max(abs(v1-v0)/v0)<=tol/100+1e-10 and np.allclose(v1[[0,130,260]],ar,atol=1e-12))
  check('scalar '+str(tol)+' integrals',max(abs(np.trapz((v1-v0)[a:b],zs[a:b])) for a,b in [(0,131),(130,261)])<1e-10)
  check('scalar '+str(tol)+' second diff',abs(np.max(abs(np.diff(v1,2)/np.diff(zs)[:-1]**2))-r['max_discrete_second_derivative_m2_per_m2'])<1e-6)
 pending('scalar optimum dual proof','primal curves/curvature independently verified, no physical constraint approval')
# independently calculate food equations from actual CSV
fd=root/'w134-food'
if (fd/'seasonal-balance.csv').exists():
 for m in read(fd/'source-manifest.json'):
  raw=(root/(m['path'].split('/',3)[-1] if m.get('commit') else m['path'])).read_bytes();check('food source SHA '+m['key'],sha(raw)==m['sha256'] and (not m.get('git_blob') or blob(raw)==m['git_blob']))
 S=read(fd/'assumptions.json'); specs={x['id']:x for x in S['scenario']};su={(x['country_id'],x['scenario']):x for x in rows(fd/'country-scenario-summary.csv')}; detail=rows(fd/'seasonal-balance.csv')
 bas={(x['country_id'],int(x['season'])):x for x in rows(root/'w133-water/seasonal-requirement-bounds.csv') if x['time_mapping']=='HYPOTHETICAL_14_WORLD_DAYS'}
 check('food scenario count',len(su)==5*len(specs) and len(detail)==20*len(specs))
 for key,x in su.items():
  sp=specs[key[1]]; pop=int(x['population']); q=[y for y in detail if (y['country_id'],y['scenario'])==key]; q.sort(key=lambda y:int(y['season']));oldf=oldw=0
  check('food '+str(key)+' preserved population/actual unknown',pop==int(country[key[0]]['migration_candidate_total']) and x['adopted']=='False' and x['actual_supply']==x['actual_yield']=='')
  for y in q:
   k=int(y['season']);b=bas[key[0],k];y={a:float(v) for a,v in y.items() if a not in ('country_id','scenario','actual_capacity')};n='food '+str(key)+' s'+str(k)
   dfood=pop*42;g=float(b['gross_demand_m3'])
   fsum=oldf+y['rain_food_equiv']+y['irrigated_food_equiv']+y['external_food_equiv']+y['food_unmet_equiv']-y['food_stock_equiv']
   wsum=oldw+y['local_gross_water_m3']+y['external_gross_water_m3']+y['life_net_water_unmet_m3']/.75-y['water_stock_m3']-y['irrigation_gross_water_m3']
   check(n+' food conservation',abs(fsum-dfood)<.005)
   check(n+' gross water conservation',abs(wsum-g)<.02,abs(wsum-g))
   check(n+' exclusive crop land',y['rain_area_km2']<=float(x['rain_food_reserved_km2'])+1e-7 and y['rain_area_km2']+y['irrigated_area_km2']<=float(x['warm_food_reserved_km2'])+1e-7)
   check(n+' water charge',abs(y['irrigated_food_equiv']*sp['water_per_meal']-y['irrigation_gross_water_m3'])<.001)
   check(n+' stocks bounded',0<=y['food_stock_equiv']<=dfood/14*sp['days_storage_food']+.001 and 0<=y['water_stock_m3']<=g/14*sp['days_storage_water']+.02)
   hrow=next((r for r in rows(root/'w134-hydro/country-seasonal-water.csv') if r['country_id']==key[0] and r['season']==['N_spring','N_summer','N_autumn','N_winter'][k-1]),None); cap=float(hrow['generated_m3'] if hrow else b['W109_C_runoff_potential_m3'])*sp['capture']*(.5 if sp['disrupt'] and k==2 else 1);check(n+' local raw runoff source cap',y['local_gross_water_m3']<=cap+.001)
   check(n+' route slots',y['route_slots_equiv']<=sp['slots_day']*14 and y['route_slots_equiv']*5000+.001>=y['external_food_equiv'])
   if sp.get('road_water'):check(n+' road slots shared',y['external_food_equiv']/5000+y['external_gross_water_m3']/25<=sp['slots_day']*14+.01)
   oldf=y['food_stock_equiv'];oldw=y['water_stock_m3']
  check('food '+str(key)+' end stocks zero',abs(oldf)+abs(oldw)<.005)
 pending('food actual catchment non-double count/international supply','conditional W109 L reroute local parcel runoff upper bound only; no proof of physical routes/import inventory and other customer demand. Sector land exclusions verified against aggregate crop fractions, not parcels')
# independent replay of aggregate node-resource movements and chronological clock
dd=root/'w134-district'
if (dd/'ledger.csv.gz').exists():
 rj=read(dd/'results.json');log=rows(dd/'ledger.csv.gz');dayrows=rows(dd/'daily.csv')
 for k,m in rj['source'].items():
  raw=(root/m['path'].split('/',3)[-1]).read_bytes();check('district source SHA '+k,sha(raw)==m['sha256'] and blob(raw)==m['blob'])
 check('district national mapping absent',rj['boundary']['national_id'] is None and rj['actual_capacity'] is None)
 check('district clock exact all rows',all(int(x['world_us'])==(int(x['day'])*1440+int(x['minute']))*60000000 for x in log),len(log))
 for sc in rj['summary']:
  name=sc['scenario'];n='district '+name; reserve=name.endswith('reserve')
  st=collections.Counter({('EXTERNAL','meal_equiv'):384,('EXTERNAL','drink'):54,('PIPE','water'):2800,('GRID','power'):35000,('DEPOT','meal_equiv'):96 if reserve else 48,('DEPOT','drink'):24 if reserve else 12,('D-STORE','meal_equiv'):24,('D-STORE','drink'):9,('D-HOME','meal_equiv'):8,('D-SERVICE','meal_equiv'):16,('TANK','water'):600 if reserve else 200,('CABINET','power'):7500 if reserve else 2500})
  # all input nodes includes finite external reserves. Logs must be chronological for replay.
  ll=sorted((x for x in log if x['scenario']==name),key=lambda x:int(x['world_us']))
  bad=[]; order=set()
  for dday in range(14):
   dl=[x for x in ll if int(x['day'])==dday];daily=next(x for x in dayrows if x['scenario']==name and int(x['day'])==dday)
   for x in dl:
    if x['status']!='ok':continue
    src=x['source'],x['unit'];dst=x['destination'],x['unit'];q=int(x['quantity'])
    if x['action']=='order-completed':
     if x['actor'] in order:bad.append('order duplicate')
     order.add(x['actor'])
    st[src]-=q;st[dst]+=q
    if st[src]<0:bad.append((x['action'],src,st[src]))
   check(n+' daily stocks '+str(dday),st['DEPOT','meal_equiv']==int(daily['depot_meals']) and st['TANK','water']==int(daily['tank_l']) and st['CABINET','power']==int(daily['cabinet_wh']))
   check(n+' daily planned tally '+str(dday),sum(x['status']=='ok' for x in dl if x['action'] in ('planned-meal','planned-packed'))==int(daily['meal_planned_ok']) and sum(x['status']=='blocked' for x in dl if x['action'] in ('planned-meal','planned-packed'))==int(daily['planned_meal_blocked']))
   check(n+' daily resource blocks '+str(dday),all(sum(int(x['quantity']) for x in dl if x['unit']==u and x['status']=='blocked' and x['destination']=='CONSUMED')==int(daily[k]) for u,k in [('water','water_blocked'),('power','power_blocked')]))
  check(n+' chronological aggregate node balances nonnegative',not bad,bad[:5])
  check(n+' final balances',all(sum(q for (node,unit),q in st.items() if node!='CONSUMED' and unit==u)==sc['end'][u] and st['CONSUMED',u]==sc['consumed'].get(u,0) and sc['initial'][u]==sc['end'][u]+sc['consumed'].get(u,0) for u in sc['initial']))
 check('district lot quantities exported',all(sum(int(q.rsplit('=',1)[1]) for q in x['lot_ids'].split(';'))==int(x['quantity']) for x in log if x['status']=='ok' and x['unit'] in ('meal_equiv','drink') and int(x['quantity'])>0));pending('district exact subtypes','CSV merges raw/ready/packed into meal_equiv. Physical capacity, road and game unverified')
# hydro independent reroute source and exact owners; replay basin aggregation without routing individual paths.
hy=root/'w134-hydro'
if (hy/'validation.json').exists():
 h=read(hy/'validation.json');parts=[]
 for chunk in h['source_chunks']:
  d=subprocess.check_output(['git','-C',str(repo),'show',BASE+':'+chunk['repo']]);parts.append(d);check('hydro source chunk exact '+chunk['repo'],blob(d)==chunk['git_blob'])
 raw=b''.join(parts);check('hydro reconstructed forcing SHA',sha(raw)==h['source_sha256'])
 x=np.load(io.BytesIO(raw)); hp=root/'w121-recovered/terrain-base'
 for k,hsh in h['routing_sha256'].items():check('hydro routing bytes '+k,sha((hp/('Hstrict-'+k+'.bin')).read_bytes())==hsh)
 land=np.fromfile(hp/'Hstrict-land.bin','u1').astype(bool);dest=np.fromfile(hp/'Hstrict-next.bin','<i4');rank=np.fromfile(hp/'Hstrict-rank.bin','<i4'); lab=np.fromfile(hp/'Hstrict-out.bin','<i4')
 atlas=root/'w121-recovered/ecology-source/territorial-allocation-candidate.npz';check('hydro atlas SHA',sha(atlas.read_bytes())==h['atlas_sha256'])
 at=np.load(atlas);owner=at['territorial_index_candidate'].ravel().copy();det=(at['allocation_status'].ravel()==6)&land;owner[det]=0
 ids=np.flatnonzero(land); ed=ids[dest[ids]>=0]; te=ids[dest[ids]<0]
 check('hydro independent graph size',len(ids)==1664541 and len(ed)==1631889 and len(te)==32652 and np.count_nonzero(det)==697 and sum(np.count_nonzero(owner[ids]==i) for i in range(175,180))==4043)
 check('hydro true DAG and basin labels',np.all(rank[ed]>rank[dest[ed]]) and np.all(lab[ed]==lab[dest[ed]]) and np.all(land[dest[ed]]))
 ww=rows(hy/'all-grid-owner-closure.csv');cn=rows(hy/'country-seasonal-water.csv')
 check('hydro 177*4 maintained',len(cn)==708 and {r['country_id'] for r in cn}==set(country))
 cell_area=4*np.pi*1250**2/len(land)
 coarse=(ids//3000//5)*600+(ids%3000//5);m=np.bincount(coarse,minlength=180000)
 for k in range(4):
  rr=[r for r in ww if int(r['season'])==k]; q=x['runoff'][k].ravel();P=x['land_P'][k].ravel();E=x['land_E'][k].ravel();d=x['net_storage'][k].ravel()
  check('hydro season '+str(k)+' direct coarse waterbalance',np.max(abs(P-E-q-d))<1e-8,float(np.max(abs(P-E-q-d))))
  indiv=q[coarse]*(25*cell_area*1000)/m[coarse];g=np.bincount(owner[ids],weights=indiv)
  check('hydro season '+str(k)+' independent owner generation',all(abs(g[int(r['grid_index'])]-float(r['generated_m3']))<.05 for r in rr))
  sums={c:math.fsum(float(r[c]) for r in rr) for c in ['generated_m3','imports_gross_m3','exports_gross_m3','sea_terminal_m3','inland_terminal_m3']}
  check('hydro season '+str(k)+' global closure',abs(sums['imports_gross_m3']-sums['exports_gross_m3'])<.05 and abs(sums['generated_m3']-sums['sea_terminal_m3']-sums['inland_terminal_m3'])<.05)
  check('hydro season '+str(k)+' owner closure',max(abs(float(r['generated_m3'])+float(r['imports_gross_m3'])-float(r['exports_gross_m3'])-float(r['sea_terminal_m3'])-float(r['inland_terminal_m3'])) for r in rr)<.05)
 for r in cn:
  for days in ['14d','91_25d']:
   check('hydro '+r['country_id']+' '+r['season']+' '+days+' other bound',abs(max(0,float(r['gross_demand_'+days+'_m3'])-float(r['generated_m3']))-float(r['minimum_other_source_'+days+'_m3']))<.01)
 pending('hydro transit capture ownership and water source','gross crossings not unique water availability; exact routes not independently replayed, climate and actual infrastructure not proved')
rq=rp/'regional-district-results.json'
if rq.exists():
 j=read(rq);r=rows(rp/'regional-district-quota.csv');daily=rows(rp/'regional-district-daily.csv')
 for fn,hsh in j['source_sha256'].items():
  parent=fd if fn.endswith('.csv') else dd
  check('regional-district source '+fn,sha((parent/fn).read_bytes())==hsh)
 check('regional-district 24 seasonal independent rows',len(r)==24)
 for x in r:
  k=int(x['regional_season']);name=x['scenario'];y=next(a for a in detail if a['country_id']=='P147' and a['scenario']==name and int(a['season'])==k)
  pop=int(x['regional_population_candidate']); q=pop*42; frac=1-float(y['food_unmet_equiv'])/q
  net=float(bas['P147',k]['net_demand_m3']); wfrac=max(0,1-float(y['life_net_water_unmet_m3'])/net)
  check('regional-district '+name+' '+str(k)+' quota rounddown',abs(frac-float(x['regional_food_served_fraction']))<1e-8 and abs(wfrac-float(x['regional_life_water_served_fraction']))<1e-7 and abs(math.floor(384*frac+1e-7)-int(x['local_external_meal_cap']))<=1 and abs(math.floor(2800*wfrac+1e-7)-int(x['local_pipe_water_cap_l']))<=1)
  check('regional-district '+name+' '+str(k)+' plan total',int(x['planned_meal_ok'])+int(x['planned_meal_blocked'])==112 and not x['actual_district_country_id'] and not x['actual_supply_capacity'])
for lane in ['w134-mesh','w134-visual','w134-hydro','w134-food','w134-district']:
 manifest(lane)
finish()
