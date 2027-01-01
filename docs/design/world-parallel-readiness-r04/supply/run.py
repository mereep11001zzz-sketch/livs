import pathlib,hashlib,json,csv,math,collections
import numpy as np
from scipy.optimize import linprog
D=pathlib.Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r03';Q=R/'parallel-r02';A1=R/'parallel-r01'
def tsv(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def js(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x): (D/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def write(n,rows):
 with (D/n).open('w') as h:
  w=csv.DictWriter(h,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
checks=[]
def ck(n,x):checks.append(dict(test=n,pass_=bool(x)));assert x,n
locks=[]
for base,files in [(P,['supply/geo-lock.json','supply/catchments.tsv','supply/candidate-screen.tsv','supply/union-diagnostic.tsv','supply/intake-month-diagnostic.tsv','supply/zero-diagnostic-attribution.tsv']), (Q,['supply/hub-intake-crosswalk.tsv','supply/sources/livs-priority-protein-r01/trade-investment-target/priority-monthly-land-water-animal.tsv','supply/water-annual-sensitivity.tsv','supply/water-monthly-counterfactual.tsv']), (A1,['climate/source/livs-physical-climate-r01/model.py','climate/source/livs-physical-climate-r01/BASE-audit.json','climate/results/intake-month-handoff.tsv'])]:
 pub={r['path']:r for r in js(base/'PUBLICATION-MANIFEST.json')['files']}
 for n in files:
  r=pub[n];ck('prior original '+base.name+'/'+n,H(base/n)==r['sha256'] and (base/n).stat().st_size==r['bytes']);locks.append(dict(parent=base.name,path=n,sha256=r['sha256'],bytes=r['bytes']))
for r in js(P/'supply/geo-lock.json'):
 f=P/'supply'/r['file'];ck('fixed source '+r['file'],H(f)==r['sha256'] and f.stat().st_size==r['bytes'])
 locks.append(dict(parent='parallel-r03',path='supply/'+r['file'],sha256=r['sha256'],bytes=r['bytes'],commit=r['commit'],github_path=r['path']))
dump('source-lock.json',locks)
g=np.load(P/'supply/sources/N08-geography-design-r02.npz');t=np.load(P/'supply/sources/revised-drainage-topology.npz');c=np.load(P/'supply/sources/BASE-monthly.npz')
land=g['land'].ravel();owner=g['territory'].ravel();nx=t['next'].ravel();out=t['out'].ravel();N=len(land);W=3000;area=4*math.pi*1250**2/N
lid=np.flatnonzero(land);valid=lid[nx[lid]>=0];pred=valid[np.argsort(nx[valid],kind='stable')];off=np.r_[0,np.bincount(nx[valid],minlength=N).cumsum()]
def catch(i):
 seen={i};stack=[i]
 while stack:
  a=stack.pop()
  for b in pred[off[a]:off[a+1]]:
   b=int(b)
   if b not in seen:seen.add(b);stack.append(b)
 return seen
def co(ids):
 a=np.array(sorted(ids),int);return (a//W//10)*300+(a%W//10)
fields=c['fields'].reshape(12,14,-1).astype(float);L=c['land'].ravel();days=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);ck('world days',days.sum()==365)
def intensive(ids,k):
 idx=co(ids);assert np.all(L[idx]>0)
 return fields[:,k,idx]/L[idx][None,:]
def vol(ids,k):
 return intensive(ids,k).sum(1)*area*1000
prior_c=tsv(P/'supply/catchments.tsv');p3={r['hub_id']:int(r['intake_cell']) for r in prior_c}
sets={k:catch(i) for k,i in p3.items()}
for r in prior_c:ck('prior catch count '+r['hub_id'],len(sets[r['hub_id']])==int(r['catchment_cells']))
p3flows=tsv(P/'supply/intake-month-diagnostic.tsv')
for r in p3flows:ck('prior monthly runoff '+r['hub_id']+r['month'],abs(vol(sets[r['hub_id']],5)[int(r['month'])-1]-float(r['runoff_upstream_m3']))<.005)
# Exact old model phase/bucket diagnostics; monthly storage values are averages, not endpoints.
north=[];nsummary=[]
for hub in ['N06-U01','N06-U03']:
 ss=sets[hub];idx=co(ss);f={k:intensive(ss,k) for k in [4,5,6,7,8]}
 for m in range(12):
  T=fields[m,1,idx];v={k:float(f[k][m].mean()) for k in f}
  ck('north zero '+hub+str(m),v[5]==0);ck('north bucket bounds '+hub+str(m),v[8]>=0 and v[7]>=0)
  north.append(dict(hub_id=hub,month=m+1,catchment_cells=len(ss),coarse_cells=len(set(idx)),min_monthmean_land_C=round(float(T.min()),6),max_monthmean_land_C=round(float(T.max()),6),fraction_fine_cells_monthmean_above_zero=round(float(np.mean(T>0)),8),precip_mm=round(v[4],6),ET_mm=round(v[6],6),runoff_mm=round(v[5],6),snow_storage_monthmean_mm=round(v[7],6),soil_storage_monthmean_mm=round(v[8],6),inferred_net_land_storage_change_mm=round(v[4]-v[6]-v[5],6),actual_absence=False))
 nsummary.append(dict(hub_id=hub,precip_year_mm=round(float(f[4].sum(0).mean()),6),ET_year_mm=round(float(f[6].sum(0).mean()),6),runoff_year_mm=0.,implied_net_storage_increase_mm=round(float((f[4]-f[6]-f[5]).sum(0).mean()),6),land_temperature_monthmean_min_C=round(float(fields[:,1,idx].min()),6),land_temperature_monthmean_max_C=round(float(fields[:,1,idx].max()),6),max_monthmean_soil_mm=round(float(f[8].max()),6),min_monthmean_snow_mm=round(float(f[7].min()),6),max_monthmean_snow_mm=round(float(f[7].max()),6),actual_absence=False))
write('north-source-monthly.tsv',north);write('north-source-annual.tsv',nsummary)
# Source model bucket gates exact functions; positive control for warmth, melt mass and energy, soil drainage.
def bucket(soil,snow,tl,el,L,LF=334000.):
 melt=min(snow,max(el,0)/LF,max(tl,0)*L*.9);soil+=melt;snow-=melt;el-=LF*melt
 drainage=max(0,soil-L*140);base=max(0,soil-L*60)*.008;runoff=min(soil,drainage+base);soil-=runoff
 return soil,snow,el,runoff,melt
for label,x,expected in [('cold dry',(0.,100.,-10.,1e8,1.),False),('cold wet',(100.,100.,-10.,1e8,1.),True),('warm but energy zero',(59.,100.,10.,0.,1.),False),('warm threshold crossed',(59.,100.,10.,1e8,1.),True)]:
 s,n,e,r,m=bucket(*x);ck('bucket gate '+label,(r>0)==expected);ck('mass '+label,abs(x[0]+x[1]-s-n-r)<1e-10);ck('latent '+label,abs(x[3]-e-m*334000)<1e-7)
# 30 and 60 km southern candidates are alternatives. Compare local-only incremental source vs all old N06 catchments.
old6=set.union(*(s for k,s in sets.items() if k not in ['N06-U03','N06-W105-C01']))
south=[];southq={}
for name,i in [('30km',1595345),('60km',1616362)]:
 ss=catch(i);inc={k for k in ss-old6 if owner[k]==6};gross=vol(ss,5);new=vol(inc,5);southq[name]=new
 ref=next(r for r in tsv(P/'supply/candidate-screen.tsv') if float(r['grade'])==.12 and int(r['search_km'])==int(name[:-2]) and r['hub']=='N06-W105-C01')
 ck('south annual old '+name,abs(gross.sum()-float(ref['annual_diagnostic_m3']))<.005)
 for m in range(12):
  ck('increment bounded '+name+str(m),new[m]<=gross[m]+1e-5)
  south.append(dict(alternative=name,intake_cell=i,month=m+1,distance_km=ref['distance_km'],catchment_cells=len(ss),local_new_disjoint_cells=len(inc),gross_diagnostic_m3=round(gross[m],3),incremental_local_diagnostic_m3=round(new[m],3),actual_new_water_m3=0))
write('south-monthly-alternatives.tsv',south)
# Periodic LP: units million m3 for stability. N03 no-new-source, N06 small intake uniform-yield sensitivity.
# Full monthly balance cyclic period end=next start, separate domestic priority via two LP solves.
def solve(q,dom,farm,cap,pipe=None):
 q,dom,farm=np.asarray(q)/1e6,np.asarray(dom)/1e6,np.asarray(farm)/1e6;cap=cap/1e6
 if pipe is not None:q=np.minimum(q,np.asarray(pipe)/1e6)
 eq=np.zeros((12,48)); b=q-dom-farm
 # x=close, domestic gap, farm gap, spill. Sclose-Sprev-gapD-gapF+spill=q-D-F
 for m in range(12):eq[m,m]=1;eq[m,(m-1)%12]=-1;eq[m,12+m]=-1;eq[m,24+m]=-1;eq[m,36+m]=1
 bounds=[(0,cap)]*12+[(0,float(v)) for v in dom]+[(0,float(v)) for v in farm]+[(0,None)]*12
 cd=np.r_[np.zeros(12),np.ones(12),np.zeros(24)];cf=np.r_[np.zeros(24),np.ones(12),np.zeros(12)]
 a=linprog(cd,A_eq=eq,b_eq=b,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert a.success
 z=linprog(cf,A_eq=eq,b_eq=b,A_ub=cd[None,:],b_ub=[a.fun+1e-9],bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert z.success
 v=z.x.reshape(4,12);return v*1e6,float(np.max(abs(eq@z.x-b))*1e6)
def mincap(q,d):
 diff=np.asarray(q)-np.asarray(d)
 if diff.sum()<-0.01:return None
 return max(0.,max(-sum(diff[(i+j)%12] for j in range(k)) for i in range(12) for k in range(1,13)))
base=[r for r in tsv(Q/'supply/sources/livs-priority-protein-r01/trade-investment-target/priority-monthly-land-water-animal.tsv') if r['case']=='TRADE25_TRAINING075']
prior2=tsv(Q/'supply/water-annual-sensitivity.tsv')
old03=[r for r in tsv(Q/'supply/hub-intake-crosswalk.tsv') if r['country_id']=='N03' and r['candidate_intake_cell']!='MISSING']
cs03={r['hub_id']:catch(int(r['candidate_intake_cell'])) for r in old03};oldr=[r for r in tsv(A1/'climate/results/intake-month-handoff.tsv') if r['country_id']=='N03']
for r in oldr:ck('N03 prior runoff '+r['hub_id']+r['month'],abs(vol(cs03[r['hub_id']],5)[int(r['month'])-1]-float(r['runoff_upstream_m3']))<.005)
union03=set.union(*cs03.values());loc03={i for i in union03 if owner[i]==3};q03=vol(loc03,5)
out03=[]
for m in range(12):
 gross=vol(union03,5)[m];summed=sum(vol(x,5)[m] for x in cs03.values());ck('N03 union bound '+str(m+1),q03[m]<=gross+1e-5 and gross<=summed+1e-5)
 out03.append(dict(month=m+1,existing_intakes=len(cs03),union_cells=len(union03),local_cells=len(loc03),gross_unique_diagnostic_m3=round(gross,3),local_unique_diagnostic_m3=round(q03[m],3),naive_sum_diagnostic_m3=round(summed,3),actual_supply=False))
write('N03-union-monthly.tsv',out03)
rows=[];monthrows=[];threshold=[]
for cid in ['N03','N06']:
 rr=sorted([r for r in base if r['country_id']==cid],key=lambda r:int(r['month']));ck('12 '+cid,len(rr)==12)
 arr=lambda k:np.array([float(x[k]) for x in rr])
 cap=arr('water_capacity_m3')[0];q=arr('capture_m3');dom=arr('domestic_industry_served_m3');farm=arr('human_herd_feed_water_m3');need=dom+farm
 cstrict=float(next(r['storage_cap_m3'] for r in prior2 if r['country_id']==cid and r['scenario']=='strict_storage'))
 threshold.append(dict(country_id=cid,annual_capture_m3=round(q.sum(),3),annual_need_m3=round(need.sum(),3),annual_required_fraction=round(need.sum()/q.sum(),9),min_periodic_storage_at_100pct_m3=round(mincap(q,need),3) if mincap(q,need) is not None else None,strict_capacity_m3=cstrict,candidate_capacity_m3=cap,actual_water=False))
 sources={'prior_capture_model':q}
 if cid=='N03':sources['local_unique_physical_diagnostic']=q03
 if cid=='N06':sources['local_unique_physical_diagnostic']=np.array([float(r['local_N06_runoff_m3']) for r in tsv(P/'supply/union-diagnostic.tsv')])
 for source,q0 in sources.items():
  for frac in [.30,.50,.75,.90,1.]:
   for capname,capv in [('strict',cstrict),('expanded',cap)]:
    v,err=solve(q0*frac,dom,farm,capv);ck('LP periodic conservation '+cid+source+str(frac)+capname,err<.01)
    ck('LP storage bounds '+cid+source+str(frac)+capname,v[0].min()>=-.01 and v[0].max()<=capv+.01)
    ck('LP nonnegative all '+cid+source+str(frac)+capname,v.min()>=-.01)
    dg,fg=v[1].sum(),v[2].sum();annual_lb=max(0,need.sum()-q0.sum()*frac)
    ck('annual conservation lower bound '+cid+source+str(frac)+capname,dg+fg>=annual_lb-.05)
    minc=mincap(q0*frac,need)
    if minc is not None and minc<=capv+.01:ck('contiguous deficit feasibility '+cid+source+str(frac)+capname,dg+fg<.05)
    rows.append(dict(country_id=cid,source=source,capture_fraction=frac,storage=capname,annual_supply_m3=round(q0.sum()*frac,3),annual_need_m3=round(need.sum(),3),domestic_gap_m3=round(dg,3),farm_gap_m3=round(fg,3),annual_lower_bound_m3=round(annual_lb,3),min_capacity_full_service_m3=None if minc is None else round(minc,3),closing_storage_m3=round(v[0,-1],3),spill_m3=round(v[3].sum(),3),actual_supply=False))
    for m in range(12):monthrows.append(dict(country_id=cid,source=source,capture_fraction=frac,storage=capname,month=m+1,opening_m3=round(v[0,m-1],3),candidate_inflow_m3=round(q0[m]*frac,3),domestic_need_m3=round(dom[m],3),farm_need_m3=round(farm[m],3),domestic_gap_m3=round(v[1,m],3),farm_gap_m3=round(v[2,m],3),spill_m3=round(v[3,m],3),closing_m3=round(v[0,m],3),actual_supply=False))
write('periodic-country-feasibility.tsv',rows);write('periodic-country-monthly.tsv',monthrows);write('annual-threshold.tsv',threshold)
yieldrows=[]
for name,q in southq.items():
 for frac in [.15,.30,.60]:
  for loss in [0,.10]:
   avail=q*frac*(1-loss)
   # Constant per-world-day demand; cyclic capacity determines feasible yield by bisection without borrowing storage.
   for cap in [0,1e6,10e6]:
    low=0.;hi=avail.sum()/365
    for _ in range(45):
     mid=(low+hi)/2;m=mincap(avail,mid*days)
     if m is not None and m<=cap+.0001:low=mid
     else:hi=mid
    ck('firm yield upper '+name+str(frac)+str(loss)+str(cap),low*365<=avail.sum()+.01)
    y=low;v,err=solve(avail,np.zeros(12),y*days,cap);ck('firm yield LP '+name+str(frac)+str(loss)+str(cap),v[2].sum()<.05 and err<.01)
    yieldrows.append(dict(alternative=name,fraction=frac,loss_assumption=loss,storage_cap_m3=cap,annual_available_diagnostic_m3=round(avail.sum(),3),firm_m3_per_world_day=round(y,6),firm_annual_m3=round(y*365,3),dry_month_unbuffered_m3_per_day=round(float((avail/days).min()),6),actual_supply=False))
write('south-firm-yield.tsv',yieldrows)
ck('zero actual supply all',all(not x['actual_supply'] for x in rows+yieldrows))
dump('audit-results.json',dict(passed=len(checks),checks=len(checks),tests=checks,actual_supply=False,qualified_source_count=0))
dump('TRACK-SUMMARY.json',dict(scope='R04_DIAGNOSTIC_ONLY',actual_supply=False,qualified_source_count=0,actual_new_water_m3=0,checks=len(checks),passed=len(checks),north=nsummary,annual_threshold=threshold,N03_local_union_annual_diagnostic_m3=round(float(q03.sum()),3),south_annual_new_local_diagnostic_m3={k:round(v.sum(),3) for k,v in southq.items()},replay='OPENBLAS_NUM_THREADS=1 python run.py',source_lock='source-lock.json'))
print('PASS',len(checks))
