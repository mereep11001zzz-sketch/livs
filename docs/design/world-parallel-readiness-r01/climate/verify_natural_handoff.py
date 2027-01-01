"""Fixed source data replay: 365 calendar, national aggregation, routed two months,
and data-only admission. NOT global physical validation / new climate solution."""
import csv,json,hashlib,math,pathlib,subprocess,tempfile,sys
import numpy as np
from collections import Counter, defaultdict
R=pathlib.Path(__file__).resolve().parent
S=R/'source'/'livs-physical-climate-r01'
C=R.parent/'climate-cache'/'workspace'
O=R/'results';O.mkdir(exist_ok=True)
contract=json.loads((R/'F06-NATURAL-HANDOFF.json').read_text())
G=json.loads((R/'source'/'r06-GATES.json').read_text())
days=contract['calendar']['month_days'];start=np.r_[0,np.cumsum(days)*86400]
checks=[]
def check(name,ok,value=None,limit=None):
 row=dict(name=name,pass_=bool(ok),value=value,limit=limit);checks.append(row)
 if not ok:print('FAIL',name,value,limit)
def tsv(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def dump(p,r):p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def wr(p,field,rows):
 with p.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,field,delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def num(r,k):return float(r[k])
def absmax(a):return float(np.max(np.abs(np.asarray(a))))
def reject_negative_tests(data,known):
 # diagnostic adapter: refuses claims of validated supply and invalid periods
 def eligible(r):
  if r['country_id'] not in known:return False
  m=int(r['month']);return (1<=m<=12 and int(r['interval_start_world_s'])==start[m-1] and int(r['interval_end_world_s'])==start[m] and
   r['qualification']=='DIAGNOSTIC_ONLY' and r['allow_as_supply']=='False' and r['actual_climate_or_supply']=='False' and
   r['source_country_month_sha256']==contract['baseline']['source_country_month_sha256'] and
   r['geography_version']==contract['geography']['geography_version'] and r['precip_phase_available']=='False' and r['climate_run_id']==contract['baseline']['climate_run_id'])
 x=data[0].copy();check('diagnostic positive admission',eligible(x))
 for label,patch in [('unknown-country',{'country_id':'NO_SUCH'}),('missing-phase-promoted',{'precip_phase_available':'True'}),
                     ('as-supply',{'allow_as_supply':'True'}),('actual-climate',{'actual_climate_or_supply':'True'}),
                     ('wrong-clock',{'interval_end_world_s':11100}),('wrong-geo',{'geography_version':'old'}),('wrong-source',{'source_country_month_sha256':'wrong'}),('wrong-run',{'climate_run_id':'proxy-NORMAL'})]:
  q=x|patch
  check('reject '+label,not eligible(q))
 for k in ('daily_T2m_K','phase_liquid_mm','phase_solid_mm'):
  check('unknown not fabricated '+k,k not in x)
 return eligible
# Validate fixed cached inputs from archived source hash file, not hand-entered sample.
for h in json.loads((R/'geometry-source-hashes.json').read_text()):
 p=(R/h['local']).resolve();b=p.read_bytes()
 check('cached exact '+p.name,hashlib.sha256(b).hexdigest()==h['sha256'] and len(b)==h['bytes'])
ad=json.loads((C/'livs-time-adopted-r01'/'standard.json').read_text())
check('adopted 365 calendar',ad['year_days']==sum(days)==365 and ad['world_day_hours']==24 and ad['real_minutes_per_world_day']==185)
check('world seconds partition',int(start[-1])==31536000)
cross=tsv(C/'livs-history-society-r05'/'geo-177-crosswalk.tsv')
ids={q['country_id']:int(q['stable_grid_index']) for q in cross};known=set(ids)
check('crosswalk 177 identifiers',len(cross)==len(ids)==len(set(ids.values()))==177)
monthly=tsv(S/'BASE-country-month.tsv'); annual=tsv(S/'BASE-country-annual.tsv'); intake=tsv(S/'BASE-intake-month.tsv'); islands=tsv(S/'BASE-island-month.tsv')
mkeys={(q['country_id'],int(q['month'])):q for q in monthly}; years={q['country_id']:q for q in annual}
check('country x 12 exact',len(monthly)==len(mkeys)==2124 and set(mkeys)=={(c,m) for c in known for m in range(1,13)})
check('country annual exact',len(annual)==len(years)==177 and set(years)==known)
check('candidate status preserved',all(q['actual_climate_or_supply']=='False' for q in monthly) and all(q['actual_supply']=='False' for q in annual) and all(q['withdrawal_qualified']=='False' for q in intake) and all(q['site_calibrated']=='False' for q in islands))
ck=Counter((q['country_id'],q['hub_id'],int(q['intake_cell'])) for q in intake)
check('intake 20 x12',len(ck)==20 and len(intake)==240 and set(ck.values())=={12} and len({(q['country_id'],q['hub_id'],q['intake_cell'],q['month']) for q in intake})==240)
check('islands 3 x12',len(islands)==36 and len({q['island'] for q in islands})==3 and len({(q['island'],q['month']) for q in islands})==36)
check('monthly finite nonnegative water',all(math.isfinite(num(q,k)) and num(q,k)>=0 for q in monthly for k in ('area_km2','rain_mm','runoff_mm','evapotranspiration_mm','snow_avg_mm','soil_avg_mm','theoretical_capture30_m3','prior_crop_or_priority_fixed_need_m3','fixed_need_less_local_capture_m3')))
# Annual aggregates from printed source rows. Bounds are formatting precision, NOT model acceptance.
errors=defaultdict(list)
for c in sorted(known):
 ms=[mkeys[c,m] for m in range(1,13)];a=years[c]
 exp={
  'air_annual_C':sum(num(r,'air_C')*d for r,d in zip(ms,days))/365,
  'rain_annual_mm':sum(num(r,'rain_mm') for r in ms),
  'previous_proxy_rain_annual_mm':sum(num(r,'prior_proxy_rain_mm') for r in ms),
  'runoff_annual_mm':sum(num(r,'runoff_mm') for r in ms),
  'annual_local_capture30_m3':sum(num(r,'theoretical_capture30_m3') for r in ms),
  'annual_fixed_need_m3':sum(num(r,'prior_crop_or_priority_fixed_need_m3') for r in ms),
  'annual_gap_no_storage_transfer_m3':sum(num(r,'fixed_need_less_local_capture_m3') for r in ms),
  'annual_net_gap_even_with_perfect_storage_m3':max(0.,sum(num(r,'prior_crop_or_priority_fixed_need_m3') for r in ms)+num(a,'annual_regional_feed_export_water_m3')-sum(num(r,'theoretical_capture30_m3') for r in ms)),
  'months_below_need':sum(num(r,'fixed_need_less_local_capture_m3')>0 for r in ms)
 }
 for k,v in exp.items():errors[k].append(v-num(a,k))
for k,v in errors.items():check('printed annual replay '+k,absmax(v)<(0.00011 if 'm3' not in k else 0.02),absmax(v),'display rounding bound')
gaps=[abs(max(0,num(q,'prior_crop_or_priority_fixed_need_m3')-num(q,'theoretical_capture30_m3'))-num(q,'fixed_need_less_local_capture_m3')) for q in monthly]
check('monthly diagnostic gap replay',max(gaps)<.002,max(gaps),.002)
imax=max(abs(num(q,'runoff_upstream_m3')/(days[int(q['month'])-1]*86400)-num(q,'mean_m3_per_world_second')) for q in intake)
check('intake mean flow world-second replay',imax<.000005001,imax,.000005001)
# Climate-to-fine-grid replay of Jan & Jul. Same source formula, independent vectorization, no fit.
geo=np.load(C/'livs-minashiro-south-r02'/'N08-geography-design-r02.npz'); topo=np.load(C/'livs-climate-food-365-r01'/'revised-drainage-topology.npz'); coarse=np.load(C/'livs-physical-climate-r01'/'BASE-monthly.npz')
land=geo['land'].ravel();owner=geo['territory'].ravel();Z=geo['z'].ravel();lid=np.flatnonzero(land);ldown=topo['next'].ravel();out=topo['out'].ravel()
N=land.size;A=4*math.pi*1250**2/N;cc=np.bincount(owner[lid],minlength=400);ind=np.array([ids[c] for c in sorted(known)])
check('fine geo dimensions',geo['land'].shape==(1500,3000) and coarse['land'].shape==(150,300))
check('land area cells',int(land.sum())==1664573 and int(cc[ind].sum())==1476900,{'land':int(land.sum()),'assigned':int(cc[ind].sum()),'unassigned':int(land.sum()-cc[ind].sum())})
area_diff=max(abs(num(q,'area_km2')-cc[ids[q['country_id']]]*A) for q in monthly)
check('country area via exact cell counts',area_diff<=5.01e-5,area_diff,5.01e-5)
co=(lid//3000//10)*300+(lid%3000//10);frac=coarse['land'].ravel().astype(float)
landfrac=np.bincount(co,minlength=45000)/100
fracerr=absmax(landfrac-frac);check('coarse fraction from fixed land mask',fracerr<3e-8,fracerr,3e-8)
check('cell fractions positive for land',float(frac[co].min())>0,float(frac[co].min()))
cfields=coarse['fields'];graw=[];gridrows=[];isle=tsv(C/'livs-minashiro-south-r02'/'island-drainage-design.tsv')
iv=defaultdict(list)
for row in isle:iv[row['island']].append(int(row['cell']))
irows={(q['island'],int(q['month'])):q for q in islands}
isle_errors=[]
month_checks={}
for m in [1,7]:
 a=cfields[m-1].reshape(14,-1).astype(float)
 vals={'air_C':a[0,co]-.006*Z[lid],'rain_mm':a[4,co]/frac[co],'runoff_mm':a[5,co]/frac[co],
       'evapotranspiration_mm':a[6,co]/frac[co],'snow_avg_mm':a[7,co]/frac[co],'soil_avg_mm':a[8,co]/frac[co]}
 country={k:np.bincount(owner[lid],weights=v,minlength=400) for k,v in vals.items()}
 for k,v in country.items():
  err=max(abs(v[ids[c]]/cc[ids[c]]-num(mkeys[c,m],k)) for c in known)
  check(f'month {m} country {k} replay',err<=5.01e-5,err,5.01e-5)
 # local capture30 derived from original field not rounded means.
 e=max(abs(country['runoff_mm'][ids[c]]*A*1000*.3-num(mkeys[c,m],'theoretical_capture30_m3')) for c in known)
 check(f'month {m} capture arithmetic',e<0.0015,e,.0015)
 for name,index in iv.items():
  j=np.searchsorted(lid,index);assert np.all(lid[j]==index)
  for k in ('air_C','rain_mm','runoff_mm'):isle_errors.append(abs(float(np.mean(vals[k][j]))-num(irows[name,m],k)))
 q=vals['runoff_mm']*A*1000
 # integer sums in fine-grid projection should match coarse full-land integrals to float32 geometry fraction tolerance
 coarse_volume=float(a[5].sum()*100*A*1000); fine_volume=float(q.sum())
 rel=abs(coarse_volume-fine_volume)/max(coarse_volume,1)
 check(f'month {m} conservative land remap',rel<5e-8,rel,5e-8)
 v=np.zeros(N);v[lid]=q;graw.append(v)
 month_checks[str(m)]={'coarse_volume_m3':coarse_volume,'fine_volume_m3':fine_volume,'assigned_country_volume_m3':float(country['runoff_mm'][ind].sum()*A*1000),'unassigned_land_volume_m3':float(fine_volume-country['runoff_mm'][ind].sum()*A*1000),'land_fraction_max_error':fracerr}
check('3 islands two months area replay',max(isle_errors)<=5.01e-5,max(isle_errors),5.01e-5)
# Independent Kahn routing on fixed graph, closed local replay (not flood and not withdrawal).
with tempfile.TemporaryDirectory() as dd:
 tmp=pathlib.Path(dd);exe=tmp/'route'
 subprocess.run(['g++','-std=c++17','-O2',str(R/'route_check.cpp'),'-o',str(exe)],check=True)
 def run_route(l,nx,o,vs):
  ip=tmp/'in';op=tmp/'out'
  with ip.open('wb') as f:
   np.asarray([len(l),len(vs)],dtype='<i4').tofile(f);np.asarray(l,dtype='u1').tofile(f);np.asarray(nx,dtype='<i4').tofile(f);np.asarray(o,dtype='<i4').tofile(f)
   for v in vs:np.asarray(v,dtype='<f8').tofile(f)
  r=subprocess.run([str(exe),str(ip),str(op)],capture_output=True,text=True)
  return r,np.fromfile(op,dtype='<f8') if r.returncode==0 else None
 # tiny analytically tractable positive + negative controls
 r,a=run_route([1,1,1],[2,2,-1],[9,9,9],[[2,3,4]])
 check('route analytic 2+3+4',r.returncode==0 and np.array_equal(a,[2.,3.,9.]),None if a is None else a.tolist())
 for label,nx,outids,vs in [('cycle',[1,0,-1],[9,9,9],[[2,3,4]]),('invalid downstream',[3,2,-1],[9,9,9],[[2,3,4]]),('broken outlet',[2,2,-1],[8,9,9],[[2,3,4]]),('negative runoff',[2,2,-1],[9,9,9],[[2,-3,4]])]:
  r,a=run_route([1,1,1],nx,outids,vs);check('route rejects '+label,r.returncode!=0,r.stderr.strip())
 r,a=run_route(land,ldown,out,graw)
 check('full drainage replay valid',r.returncode==0,r.stderr.strip())
 if r.returncode:raise RuntimeError(r.stderr)
 aa=a.reshape(2,N);log=r.stdout.strip().splitlines();O.joinpath('routing-two-months.log').write_text(r.stdout)
 top=log[0].split();check('drainage topology counts',list(map(int,top[1:]))==[1664573,32672,31783,1664573],top)
 for i,m in enumerate([1,7]):
  l=log[i+1].split();src,term,diff=map(float,l[2:]);rel=abs(diff)/max(src,1)
  check(f'month {m} routing mass conservation',rel<=1e-9,rel,1e-9)
  refs=[q for q in intake if int(q['month'])==m]
  e=max(abs(float(aa[i,int(q['intake_cell'])])-num(q,'runoff_upstream_m3')) for q in refs)
  check(f'month {m} 20 intake output matches',e<.005,e,.005)
  month_checks[str(m)].update(terminal_volume_m3=term,relative_route_residual=rel,intake_max_abs_error_m3=e)
# A durable diagnostic TSV with contract keys; do not replace legacy data or invent dates.
keys=['climate_run_id','geography_version','geography_sha256','country_id','stable_grid_index','month','interval_start_world_s','interval_end_world_s','source_country_month_sha256','qualification','allow_as_supply','precip_phase_available']
values=list(contract['country_month']['required_non_null_diagnostic_fields'])
handoff=[]
for q in sorted(monthly,key=lambda r:(r['country_id'],int(r['month']))):
 m=int(q['month']);base=dict(climate_run_id=contract['baseline']['climate_run_id'],geography_version=contract['geography']['geography_version'],geography_sha256=contract['geography']['geography_sha256'],country_id=q['country_id'],stable_grid_index=ids[q['country_id']],month=m,interval_start_world_s=int(start[m-1]),interval_end_world_s=int(start[m]),source_country_month_sha256=contract['baseline']['source_country_month_sha256'],qualification='DIAGNOSTIC_ONLY',allow_as_supply='False',precip_phase_available='False')
 handoff.append(base|{k:q[k] for k in values}|{'actual_climate_or_supply':q['actual_climate_or_supply']})
eligible=reject_negative_tests(handoff,known);check('all handoff rows diagnostic-only',all(eligible(r) for r in handoff),len(handoff))
wr(O/'country-month-handoff.tsv',keys+values+['actual_climate_or_supply'],handoff)
ikeys=['climate_run_id','geography_version','geography_sha256','drainage_version','drainage_sha256','country_id','stable_grid_index','hub_id','intake_cell','month','interval_start_world_s','interval_end_world_s','source_intake_month_sha256','qualification','allow_as_supply','withdrawal_qualified','runoff_upstream_m3','mean_m3_per_world_second']
ir=[]
for q in sorted(intake,key=lambda r:(r['country_id'],r['hub_id'],int(r['month']))):
 m=int(q['month']);ir.append(dict(climate_run_id=contract['baseline']['climate_run_id'],geography_version=contract['geography']['geography_version'],geography_sha256=contract['geography']['geography_sha256'],drainage_version=contract['geography']['drainage_version'],drainage_sha256=contract['geography']['drainage_sha256'],country_id=q['country_id'],stable_grid_index=ids[q['country_id']],hub_id=q['hub_id'],intake_cell=q['intake_cell'],month=m,interval_start_world_s=int(start[m-1]),interval_end_world_s=int(start[m]),source_intake_month_sha256=contract['baseline']['source_intake_month_sha256'],qualification='DIAGNOSTIC_ONLY',allow_as_supply='False',withdrawal_qualified=q['withdrawal_qualified'],runoff_upstream_m3=q['runoff_upstream_m3'],mean_m3_per_world_second=q['mean_m3_per_world_second']))
wr(O/'intake-month-handoff.tsv',ikeys,ir)
# R06 gate arithmetic only; never substitute R01 fields with R06 country-screened candidates.
r06net=G['annual_net_energy_vs_ledger']
for n,q in r06net.items():
 err=abs(q['net_TOA_Wm2']*31536000/1e6-q['integrated_TOA_MJm2'])
 check('R06 365-day TOA integration '+n,err<1e-8 and abs(q['net_TOA_Wm2'])>1,err,1e-8)
r06=tsv(R/'source'/'r06-country-annual-screening.tsv')
check('R06 177x3 country screen diagnostic only',len(r06)==531 and len({(q['case'],q['country_id']) for q in r06})==531 and all(q['regional_climate_qualified']=='False' for q in r06))
summary={'scope':'replay only; no global climate/supply qualification','checks_total':len(checks),'checks_passed':sum(c['pass_'] for c in checks),'checks_failed':sum(not c['pass_'] for c in checks),'production_authorization':False,'climate_qualified':False,'allow_as_supply':False,'country_month_rows':len(handoff),'intake_month_rows':len(ir),'day_precip_records':0,'annual_month_replay_max_abs':{k:absmax(v) for k,v in errors.items()},'month_replay':month_checks,'country_annual_net_gap_candidate_count':sum(num(q,'annual_net_gap_even_with_perfect_storage_m3')>0 for q in annual),'country_annual_net_gap_candidate_m3':sum(num(q,'annual_net_gap_even_with_perfect_storage_m3') for q in annual),'checks':checks}
dump(O/'natural-handoff-audit.json',summary);print('audit',summary['checks_passed'],summary['checks_failed']);print(json.dumps(month_checks,indent=2))
sys.exit(1 if summary['checks_failed'] else 0)
