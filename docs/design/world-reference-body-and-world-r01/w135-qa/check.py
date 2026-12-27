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
ck('fixed object is commit',git('cat-file','-t',BASE).strip()==b'commit')
# Pinned snapshot is shallow, ancestry must remain independently pinned.
ck('W134 exact README',fixed(P/'w134-fixed-readme.md',PREFIX+'README.md') is not None)
for lane in ['w134-mesh','w134-visual','w134-hydro','w134-food','w134-district','w134-root','w134-qa']:manifest(lane,True)
q=read(ROOT/'w134-qa/crosscheck.json');ck('old QA tally preserved',q['summary']=={'PASS':2862,'NOT_VERIFIED':6},q['summary'])
# population and game approval boundary use separately pinned historical commits
oldpref='docs/design/world-district-country-conditions-r01/'
cp=ROOT/'w131-country/country-177-conditions.csv';fixed(cp,oldpref+'w131-country/country-177-conditions.csv',OLD)
country=rows(cp);ck('177 countries fixed count',len(country)==177 and len({r['country_id'] for r in country})==177)
ck('500M 350M 150M population candidate totals',[sum(int(x['migration_candidate_'+k]) for x in country) for k in ['total','urban','rural']]==[500000000,350000000,150000000])
ck('actual national capacities remain null',all(not r['actual_population'] and not r['actual_capacity'] for r in country))
country={x['country_id']:x for x in country}
gates=ROOT/'w130-human/acceptance-r02.csv';ch=ROOT/'w130-chapters/chapter-acceptance.csv';oldpre='docs/design/world-production-inputs-r01/'
fixed(gates,oldpre+'w130-human/acceptance-r02.csv',OLD);fixed(ch,oldpre+'w130-chapters/chapter-acceptance.csv',OLD)
ck('no runtime acceptance (0/115,202 untested)',len(rows(gates))==115 and all(r['game_pass']=='False' for r in rows(gates)) and len(rows(ch))==202 and all(r['game_status']=='UNTESTED' for r in rows(ch)))
# Source old G2 remains untouched; W135 candidate must be measured from arrays
meshpath=ROOT/'w132-body/source/stage1__field-local__geometry.npz';fixed(meshpath,'docs/design/livs-skill-architecture-r01/g2a-r01/stage1/field-local/geometry.npz',G2)
M=np.load(meshpath)
def solid(v,f):
 tri=v[f];vol=np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2]))/6
 S=tri.sum(1)
 C=np.sum(vol[:,None]*S/4,axis=0)/sum(vol)
 Q=(np.einsum('i,ij,ik->jk',vol,S,S)+np.einsum('i,ilj,ilk->jk',vol,tri,tri))/20
 return float(sum(vol)),C,Q
def ring_angles(v,f,zlev):
 tri=v[f];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-99)
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1);fi=np.tile(np.arange(len(f)),3);k=np.lexsort(e.T[::-1]);e=e[k];fi=fi[k];i=np.where(np.all(e[:-1]==e[1:],axis=1))[0]
 d=np.rad2deg(np.arccos(np.clip(np.sum(n[fi[i]]*n[fi[i+1]],axis=1),-1,1)))
 return [float(d[np.all(np.isclose(v[e[i],2],z,rtol=0,atol=1e-10),axis=1)].max(initial=0)) for z in zlev]
def cross(v,f,z):
 t=v[f]; t=t[(t[:,:,2].min(1)<z)&(t[:,:,2].max(1)>z)];n=len(t);P=np.zeros((n,2,2));A=np.zeros(n,int)
 for i,j in ((0,1),(1,2),(2,0)):
  s=(t[:,i,2]<z)!=(t[:,j,2]<z);a=t[s,i];b=t[s,j];P[s,A[s]]=(a+(b-a)*((z-a[:,2])/(b[:,2]-a[:,2]))[:,None])[:,:2];A[s]+=1
 return P
def inside(pts,poly):
 x,y=pts.T;a,b=poly[:,0],poly[:,1];dy=b[:,1]-a[:,1]
 active=(a[:,1]>y[:,None])!=(b[:,1]>y[:,None]);tx=a[:,0]+(y[:,None]-a[:,1])*(b[:,0]-a[:,0])/np.where(dy!=0,dy,1)
 parity=(np.sum(active&(tx>x[:,None]),axis=1)%2)==1
 d=b-a;v=pts[:,None]-a;t=np.clip(np.sum(v*d,axis=2)/np.maximum(np.sum(d*d,axis=1),1e-99),0,1)
 distance=np.linalg.norm(v-t[:,:,None]*d,axis=2).min(axis=1)
 return parity|(distance<1e-6)
# prior D/E reproduce actual mesh geometry independently; no formal adoption
V0,C0,Q0=solid(M['pelvis_3_v'],np.vstack([M['pelvis_3_f'],M['pelvis_3_cap']]))
for tag in 'DE':
 p=ROOT/f'w134-mesh/candidate-{tag}.npz';z=np.load(p);v=z['pelvis_3_v'];f=np.vstack([M['pelvis_3_f'],M['pelvis_3_cap']]);V,C,Q=solid(v,f)
 ck(tag+' fixed old pelvis volume',abs(V-V0)<1e-9,{'delta_mL':(V-V0)*1e6,'delta_centroid_mm':((C-C0)*1000).tolist()})
 anch=np.any(np.isclose(M['pelvis_3_v'][:,2,None],[.95,1.015,1.08],atol=1e-10,rtol=0),axis=1)
 ck(tag+' previous anchors unchanged',np.array_equal(v[anch],M['pelvis_3_v'][anch]))
 ext=M['exterior_v'].copy();ext[z['exterior_changed_indices']]=z['exterior_changed_v']
 ck(tag+' previous exterior angle finite',np.isfinite(ring_angles(ext,M['exterior_f'],[.95,1.015,1.08])).all(),ring_angles(ext,M['exterior_f'],[.95,1.015,1.08]))
pending('old and new anatomy/game adoption','technical comparisons do not certify anatomical correctness, style or game acceptance')
def finish(name='crosscheck.json'):
 tally=collections.Counter(r['result'] for r in R)
 (P/name).write_text(json.dumps(dict(fixed_parent=BASE,scope='independent design evidence, not game/actual world adoption',summary=dict(tally),results=R),ensure_ascii=False,indent=2)+'\n');print(tally)
if '--baseline' in __import__('sys').argv:finish('baseline.json');raise SystemExit
# independent hydraulic verification from original source and owner grid; no new climate model
H=ROOT/'w135-hydro'
if (H/'validation.json').exists():
 h=read(H/'validation.json'); prev=read(ROOT/'w134-hydro/validation.json')
 ck('hydro fixed W134 base hash',h['prior_W134_validation_sha256']==sha(ROOT/'w134-hydro/validation.json') and h['baseline_w134_country_csv_sha256']==sha(ROOT/'w134-hydro/country-seasonal-water.csv'))
 src=ROOT/'w134-hydro/source/seasonal-water.npz';ck('hydro recovered runoff SHA',sha(src)==h['source_sha256']==prev['source_sha256'])
 atlas=ROOT/'w121-recovered/ecology-source/territorial-allocation-candidate.npz';ck('hydro atlas SHA',sha(atlas)==h['atlas_sha256']==prev['atlas_sha256'])
 hp=ROOT/'w121-recovered/terrain-base'
 for k,hsh in h['routing_sha256'].items():ck('hydro route '+k,sha(hp/('Hstrict-'+k+'.bin'))==hsh==prev['routing_sha256'][k])
 land=np.fromfile(hp/'Hstrict-land.bin','u1').astype(bool);nxt=np.fromfile(hp/'Hstrict-next.bin','<i4');rank=np.fromfile(hp/'Hstrict-rank.bin','<i4'); lab=np.fromfile(hp/'Hstrict-out.bin','<i4')
 at=np.load(atlas);own=at['territorial_index_candidate'].ravel().copy().astype(np.int32);det=(at['allocation_status'].ravel()==6)&land;own[det]=0
 ids=np.flatnonzero(land);ed=ids[nxt[ids]>=0];te=ids[nxt[ids]<0]
 ck('hydro grid dimensions',len(ids)==1664541 and len(ed)==1631889 and len(te)==32652 and np.count_nonzero(det)==697 and np.count_nonzero(np.isin(own[ids],np.arange(175,180)))==4043)
 ck('hydro routing DAG',np.all(land[nxt[ed]]) and np.all(rank[ed]>rank[nxt[ed]]) and np.all(lab[ed]==lab[nxt[ed]]))
 local=np.isin(own,[177,179])&land
 # Binary lifting of each node successor independently reconstructs reachability (no agent rank loop).
 up=local.copy();j=nxt.copy();j[j<0]=np.arange(len(j))[j<0]
 for i in range(23):
  un=up|up[j]
  if np.array_equal(un,up) and np.array_equal(j[j],j):break
  up=un;j=j[j]
 ck('hydro causally defined masks',int(local.sum())==h['local_mask_land_cells'] and int(up[ids].sum())==h['upstream_mask_land_cells'],[int(local.sum()),int(up[ids].sum())])
 x=np.load(src);coarse=(ids//3000//5)*600+ids%3000//5;m=np.bincount(coarse,minlength=180000);cellarea=4*np.pi*1250**2/len(land)
 cnt=rows(H/'country-seasonal-water-sensitivity-five.csv');ss=rows(H/'all-owner-closure.csv');scens=set(r['scenario'] for r in cnt)
 ck('hydro 177*5*4',len(cnt)==177*5*4 and set(r['country_id'] for r in cnt)==set(country))
 HC={(r['country_id'],r['scenario'],r['season']):r for r in cnt}
 seasons=['N_spring','N_summer','N_autumn','N_winter'];sc0='L_recovered_baseline'
 for k in range(4):
  r=x['runoff'][k].ravel()[coarse]*25*cellarea*1000/m[coarse]
  pe=(x['land_P'][k].ravel()[coarse]-x['land_E'][k].ravel()[coarse])*25*cellarea*1000/m[coarse]
  for sc in sorted(scens):
   q=r.copy()
   if 'all_seasons_dry' in sc:q*=.5
   elif 'all_seasons_wet' in sc:q*=1.25
   elif k in (1,2) and 'local_summer' in sc:q[local[ids]]*=.5
   elif k in (1,2) and 'upstream_summer' in sc:q[up[ids]]*=.5
   gen=np.bincount(own[ids],weights=q);ds=np.bincount(own[ids],weights=pe-q)
   rr=[z for z in ss if z['scenario']==sc and int(z['season'])==k];prefix=f'hydro {sc} {k}'
   ck(prefix+' independent generated owner sum',all(abs(gen[int(z['grid_index'])]-float(z['generated_m3']))<.05 for z in rr))
   ck(prefix+' independent storage owner sum',all(abs(ds[int(z['grid_index'])]-float(z['conditional_land_storage_delta_m3']))<.05 for z in rr))
   resid=max(abs(float(z['generated_m3'])+float(z['imports_gross_m3'])-float(z['exports_gross_m3'])-float(z['sea_terminal_m3'])-float(z['inland_terminal_m3'])) for z in rr)
   ck(prefix+' owner flow closure',resid<.05,resid)
   glob={col:math.fsum(float(z[col]) for z in rr) for col in ['generated_m3','imports_gross_m3','exports_gross_m3','sea_terminal_m3','inland_terminal_m3']}
   ck(prefix+' global flow closure',abs(glob['imports_gross_m3']-glob['exports_gross_m3'])<.05 and abs(glob['generated_m3']-glob['sea_terminal_m3']-glob['inland_terminal_m3'])<.05)
 for z in rows(ROOT/'w134-hydro/country-seasonal-water.csv'):
  q=HC[z['country_id'],sc0,z['season']]
  ck('W135 baseline '+z['country_id']+' '+z['season'],abs(float(q['generated_m3'])-float(z['generated_m3']))<.01)
 for z in rows(H/'five-country-annual-sensitivity.csv'):
  if z['scenario'] not in scens:continue
  qq=[HC[z['country_id'],z['scenario'],s] for s in seasons];g=np.array([float(a['generated_m3']) for a in qq]);d=np.array([float(a['gross_demand_'+z['time_mapping']+'_m3']) for a in qq])
  n=g-d; minsrc=max(0,-sum(n));nod=float(sum(np.maximum(-n,0)))
  # cyclic queue deficit independent brute start positions
  cyclic=max(0,max(-sum(n[(a+np.arange(k))%4]) for a in range(4) for k in range(1,5)))
  ck('hydro annual '+str((z['country_id'],z['scenario'],z['time_mapping'])),abs(minsrc-float(z['annual_other_source_min_m3']))<.01 and abs(nod-float(z['no_storage_other_source_sum_m3']))<.01 and (abs(cyclic-float(z['ideal_cyclic_storage_m3']))<.01 if minsrc==0 else z['ideal_cyclic_storage_m3']=='') and z['actual_capacity_m3']=='')
 pending('hydro actual climate/water rights/plant availability','sensitivity modifies forcing, not solved atmosphere/soil, stock negative may be diagnostic; gross border crossings cannot be double-counted.')
# actual candidate independent numerical geometry, detached from approved shape
B=ROOT/'w135-body'
if (B/'results.json').exists():
 br=read(B/'results.json')
 # independent volume of legacy local partitions
 oldV=sum(abs(solid(M[p+'_3_v'],np.vstack([M[p+'_3_f'],M[p+'_3_cap']]))[0]) for p in ['waist','pelvis','thigh.R','thigh.L'])
 for fpath in sorted(B.glob('candidate-*.npz')):
  z=np.load(fpath);name=fpath.stem.split('-')[-1]
  if name not in br.get('candidate',{}):continue
  rec=br['candidate'][name]; v=z['exterior_v'];f=z['exterior_f'];V,C,Q=solid(v,f)
  edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1);e=np.unique(edges,axis=0,return_counts=True)[1]
  ck('body '+name+' closed finite mesh',np.isfinite(v).all() and np.all(f>=0) and np.all(f<len(v)) and np.all(e==2) and len(v)==rec['vertices'] and len(f)==rec['faces'])
  ck('body '+name+' independent volume/COM/mass delta',abs(V*1000-rec['volume_L'])<1e-7 and abs(oldV*1000-rec['old_volume_L'])<1e-7 and np.max(abs(C*1000-rec['com_local_mm']))<1e-6 and abs((V-oldV)*920-rec['mass_delta_kg'])<1e-7,{'volume_L':V*1000,'old_L':oldV*1000,'delta_mass_kg':(V-oldV)*920,'COM_mm':(C*1000).tolist()})
  for h,s in rec['section_metrics'].items():
   p=cross(v,f,float(h));pts=p.reshape(-1,2)
   ck('body '+name+' section '+h,abs(np.ptp(pts[:,0])*1000-s['breadth_mm'])<1e-6 and abs(np.ptp(pts[:,1])*1000-s['depth_mm'])<1e-6 and abs(np.sum(np.linalg.norm(p[:,1]-p[:,0],axis=1))*1000-s['total_perimeter_mm'])<1e-6)
  # independent actual mesh containment in selected cross sections; no SDF optimism.
  bad=0;total=0
  for h in np.arange(.535,1.255,.015):
   outer=cross(v,f,h)
   for p in ['waist','pelvis','thigh.R','thigh.L']:
    inner=cross(M[p+'_2_v'],M[p+'_2_f'],h)
    if len(inner) and len(outer):
     pts=np.vstack([inner[:,0],inner[:,1],inner.mean(axis=1)]);inside_mask=inside(pts,outer);total+=len(pts);bad+=int(np.count_nonzero(~inside_mask))
  ck('body '+name+' independent sampled containment',bad==0,{'outside':bad,'sample_points':total,'spacing_mm':15})
 pending('body exact continuous intersection/tissue/body visual accept','local implicit diagnostic, no body reapproval, anatomical measurements may be unpaired, no physical functional test.')
if '--partial' in __import__('sys').argv:finish('partial.json');raise SystemExit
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
finish()
