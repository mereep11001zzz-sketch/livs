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
qa=jsrc(w131+'w131-qa/crosscheck.json')
unv=[x for x in qa['results'] if x['result']=='NOT_VERIFIED']
check('W131 exact QA tally',qa['summary']=={'PASS':6317,'FAIL':0,'NOT_VERIFIED':12})
check('W131 unresolved 9 placements + 3',len(unv)==12 and sum('asset not linked' in x['test'] for x in unv)==9)
fixed='docs/design/livs-skill-architecture-r01/g2a-r01/'
g2=source(fixed+'README.md',G2).decode()
g2rows=[line for line in g2.splitlines() if line.startswith('|') and len(line.split('|'))>4 and line.split('|')[1].isdigit()]
print('G2 gate rows',[(r.split('|')[1],r.split('|')[2]) for r in g2rows])
g2g=[r.split('|')[2] for r in g2rows if 1<=int(r.split('|')[1])<=12]
check('actual G2 gate tally remains',collections.Counter(g2g)=={'合格':5,'不合格':1,'未検証':6},collections.Counter(g2g))
visual=source(fixed+'stage1/review/matched-visual.md',G2).decode()
check('actual independent K/M visual reject', '## K　不合格' in visual and '## M　不合格' in visual)
hg=rsrc(w130+'w130-human/acceptance-r02.csv'); gates=rsrc(w130+'w130-chapters/chapter-acceptance.csv')
check('existing no game pass',len(hg)==115 and all(x['game_pass']=='False' for x in hg) and len(gates)==202 and all(x['game_status']=='UNTESTED' for x in gates))
country={r['country_id']:r for r in rsrc(w131+'w131-country/country-177-conditions.csv')}
check('baseline 177 country candidate',len(country)==177 and all(not x['actual_population'] and not x['actual_capacity'] for x in country.values()))
check('population budgets', [sum(int(r['migration_candidate_'+k]) for r in country.values()) for k in ('total','urban','rural')]==[500000000,350000000,150000000])
raw=source('docs/design/world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz',local=root/'w121-transport/inputs/territorial-allocation-candidate.npz')
rast=np.load(io.BytesIO(raw)); ix=rast['territorial_index_candidate']; land=rast['physical_land_candidate']; status=rast['allocation_status']
new={k:int(v['stable_grid_index']) for k,v in country.items() if k in ['P143','P144','P145','P146','P147']}
check('W108 exact detached 697 and 4043',np.count_nonzero((status==6)&land)==697 and np.count_nonzero((status==3)&land&np.isin(ix,list(new.values())))==4043)
district=jsrc(w131+'w131-district/district-input.json')
assets=jsrc(w131+'w131-assets/fixtures.json')
life=jsrc(w131+'w131-life/fixture.json')
pending('production actual recovery','G2 visual gate 12 failed; design inputs only. 0/115 runtime acceptance.')
pending('actual game shared save','Design only.')
def manifest(lane):
 d=root/lane; f=d/'integrity-sha256.txt'
 if not f.exists():pending(lane+' manifest','not frozen');return False
 for l in f.read_text().splitlines():
  h,fn=l.split(None,1); fn=fn.strip().lstrip('*'); q=d/fn
  check(lane+' manifest '+fn,q.is_file() and sha(q.read_bytes())==h,h)
 return True
def finish():
 summary=collections.Counter(x['result'] for x in results)
 (out/'crosscheck.json').write_text(json.dumps(dict(snapshot=BASE,scope='Independent design input QA only; no production, game, human visual or real capacity acceptance',summary=summary,results=results),ensure_ascii=False,indent=2)+'\n')
 print(dict(summary))

prior=jsrc(w132+'w132-qa/crosscheck.json')
check('W132 prior tally',prior['summary'].get('PASS')==703 and prior['summary'].get('FAIL',0)==0 and prior['summary'].get('NOT_VERIFIED')==10)
for k in ('w132-body/results.json','w132-contact/profiles.csv','w132-contact/dining-fit.csv','w132-district/design-candidate.json','w132-country/policy-inputs.json','w132-country/new-five-cell-policy.csv.gz','w132-country/water-catchment-boundary.csv','w132-country/new-five-policy-comparison.csv','w132-root/P147-housing-floor.json'):source(w132+k)
source_npz={}
for tag,mode in [('K','direct'),('M','field-local')]:
 raw=source(fixed+'stage1/'+mode+'/geometry.npz',G2,root/('w132-body/source/stage1__'+mode+'__geometry.npz'))
 source_npz[tag]=np.load(io.BytesIO(raw))
def metrics(v,f):
 t=v[f]; V=np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2]))/6
 vol=V.sum(); first=(V[:,None]*t.sum(axis=1)/4).sum(axis=0)
 # simplex second moments, includes origin vertex
 S=t.sum(axis=1); second=np.einsum('i,ij,ik->jk',V,S,S)+np.einsum('i,ilj,ilk->jk',V,t,t);second/=20
 return vol,first/vol,second
for tag,s in source_npz.items():
 v,f=s['exterior_v'],s['exterior_f'];V,C,M=metrics(v,f)
 check(tag+' exterior original volume',abs(abs(V)-.068118217)<1e-7,abs(V))
 check(tag+' original edge count',np.all(np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1),axis=0,return_counts=True)[1]==2))
if a.baseline_only:finish();raise SystemExit
def segments(v,f,h):
 t=v[f]; t=t[(t[:,:,2].min(1)<h)&(t[:,:,2].max(1)>h)]
 P=np.zeros((len(t),2,2)); A=np.zeros(len(t),int)
 for i,j in ((0,1),(1,2),(2,0)):
  s=(t[:,i,2]<h)!=(t[:,j,2]<h)
  u=t[s,i]; w=t[s,j]; p=u+(w-u)*((h-u[:,2])/(w[:,2]-u[:,2]))[:,None]
  P[s,A[s]]=p[:,:2];A[s]+=1
 return P
def outside(inner,outer):
 pts=np.vstack((inner[:,0],inner[:,1],inner.mean(axis=1)))
 x,y=pts.T; a,b=outer[:,0],outer[:,1]
 # Classic ray parity, avoiding horizontal lines.
 dy=b[:,1]-a[:,1]
 active=(a[:,1]>y[:,None])!=(b[:,1]>y[:,None])
 tx=a[:,0]+(y[:,None]-a[:,1])*(b[:,0]-a[:,0])/np.where(dy!=0,dy,1)
 inside=(np.sum(active&(tx>x[:,None]),axis=1)%2)==1
 # boundary tolerance 1 micron
 d=b-a; mag=(d*d).sum(axis=1);p=pts[:,None,:]-a
 t=np.clip(np.sum(p*d,axis=2)/np.where(mag>0,mag,1),0,1)
 gap=np.linalg.norm(p-t[:,:,None]*d,axis=2).min(axis=1)
 return int(np.count_nonzero(~inside&(gap>1e-6))),float(gap[~inside].max(initial=0))
w133='docs/design/world-local-mesh-and-supply-evidence-r01/'
oldqa=jsrc(w133+'w133-qa/crosscheck.json',local=root/'w133-qa/crosscheck.json')
check('W133 prior independent tally',oldqa['summary']=={'PASS':693,'NOT_VERIFIED':9})
for f in ['w133-mesh/results.json','w133-mesh/C-results.json','w133-mesh/seam-results.json','w133-mesh/candidate-A.npz','w133-mesh/candidate-B.npz','w133-mesh/candidate-C.npz','w133-visual/README.md','w133-water/annual-other-source-bounds.csv','w133-transport/corridor-screen.csv','w133-district/results.json','w133-root/adaptive-breakfast-results.json']:
 source(w133+f,local=root/f)
check('W133 A/B/C visual nonadoption retained', '不合格' in (root/'w133-visual/README.md').read_text())
s=source_npz['M']; v=s['pelvis_3_v'];f=np.vstack((s['pelvis_3_f'],s['pelvis_3_cap']));ev=s['exterior_v']
V,C,Q=metrics(v,f)
def audit_mesh(fn):
 q=np.load(fn); keys=q.files
 if 'pelvis_3_v' not in keys:pending(fn.name+' geometry schema unavailable',keys);return
 u=q['pelvis_3_v']; name=fn.parent.name+'/'+fn.name
 check(name+' same topology vertex length',u.shape==v.shape)
 check(name+' finite',np.isfinite(u).all())
 anch=np.any(np.isclose(v[:,2,None],[.95,1.015,1.08],rtol=0,atol=1e-9),axis=1)
 check(name+' fixed ring exact',np.array_equal(u[anch],v[anch]))
 V2,C2,Q2=metrics(u,f)
 check(name+' outer volume preserved (.001mL)',abs(V2-V)*1e6<.001,abs(V2-V)*1e6)
 check(name+' signed volume positive',V2*V>0)
 check(name+' independent delta COM/inertia finite',np.isfinite(C2).all() and np.isfinite(Q2).all(),{'delta_center_mm':((C2-C)*1000).tolist(),'delta_sec_mom':(Q2-Q).tolist()})
 if 'exterior_changed_indices' in keys:
  ii=q['exterior_changed_indices'];ee=q['exterior_changed_v']
  from scipy.spatial import cKDTree
  dd,j=cKDTree(v).query(ev[ii]);check(name+' exact exterior mapping',len(ii)==len(set(ii)) and np.all(dd<1e-8) and np.array_equal(ee,u[j]))
  check(name+' deltas local',np.all((ev[ii,2]>.95)&(ev[ii,2]<1.08)))
 oldout=[];newout=[];fo=s['pelvis_3_f'];inner=s['pelvis_2_v'];fi=s['pelvis_2_f'];width=[];oldwidth=[]
 for h in np.arange(.9505,1.08,.004):
  r=segments(inner,fi,h);o=segments(v,fo,h);n=segments(u,fo,h);oldout.append(outside(r,o));newout.append(outside(r,n));oldwidth.append(np.ptp(o[:,:,0])*1000);width.append(np.ptp(n[:,:,0])*1000)
 flags=[(n,o) for n,o in zip(newout,oldout) if n[0]>o[0]]
 check(name+' sampled muscle containment nonregression',not flags,{'samples':len(newout),'old_bad':sum(x[0]>0 for x in oldout),'new_bad':sum(x[0]>0 for x in newout)})
 check(name+' width samples finite',np.isfinite(width).all(),{'old_950_1015_width_range_mm':np.ptp(oldwidth[:17]),'new_950_1015_width_range_mm':np.ptp(width[:17])})
 # compare actual shared edge normals at every anchor, not aggregate width
 def normal_metrics(e):
  faces=s['exterior_f']; tri=e[faces]; normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);nn=np.linalg.norm(normals,axis=1);normals/=np.maximum(nn[:,None],1e-99)
  ed=np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[0,2]]]),axis=1); faceid=np.tile(np.arange(len(faces)),3); order=np.lexsort(ed.T[::-1]);ed=ed[order];faceid=faceid[order]; idx=np.flatnonzero(np.all(ed[:-1]==ed[1:],axis=1))
  ang=np.rad2deg(np.arccos(np.clip(np.sum(normals[faceid[idx]]*normals[faceid[idx+1]],axis=1),-1,1)))
  ret=[]
  for h in [.95,1.015,1.08]:
   mask=np.all(np.isclose(e[ed[idx],2],h,rtol=0,atol=1e-9),axis=1)
   ret.append(float(ang[mask].max(initial=0)))
  return ret
 if 'exterior_changed_indices' in keys:
  e=ev.copy();e[ii]=ee; check(name+' actual shared normal angles finite',np.isfinite(normal_metrics(e)).all(),{'old_deg':normal_metrics(ev),'new_deg':normal_metrics(e)})
 pending(name+' exact continuous containment/visual adoption','sampled geometry and independent axes only; separate evaluator')
for fn in sorted((root/'w133-mesh').glob('candidate-*.npz')):audit_mesh(fn)
for fn in sorted((root/'w134-mesh').glob('candidate-*.npz')):audit_mesh(fn)
# independent root scalar Pareto reconstruction
rp=root/'w134-root'
if (rp/'area-constraint-results.json').exists():
 rr=read(rp/'area-constraint-results.json'); d=source(w132+'w132-body/results.json')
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
  raw=source(m['path'],m['commit']);check('district source SHA '+k,sha(raw)==m['sha256'] and blob(raw)==m['blob'])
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
  d=source(chunk['repo']);parts.append(d);check('hydro source chunk exact '+chunk['repo'],blob(d)==chunk['git_blob'])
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
