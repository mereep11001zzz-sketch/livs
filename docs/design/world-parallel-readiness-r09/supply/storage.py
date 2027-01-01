from pathlib import Path
import csv,json,math,os
import numpy as np
D=Path(__file__).resolve().parent;R=D.parents[1]
if os.environ.get('R09_OUTPUT'):D=Path(os.environ['R09_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
r=T(D/'route-monthly.tsv')
need=sorted([x for x in T(R/'parallel-r04/supply/periodic-country-monthly.tsv') if x['country_id']=='N03' and x['source']=='prior_capture_model' and float(x['capture_fraction'])==1 and x['storage']=='strict'],key=lambda x:int(x['month']))
dem=np.array([float(x['domestic_need_m3'])+float(x['farm_need_m3']) for x in need]);assert len(dem)==12
# Capacity limits in an idealized monthly ledger. No geography, dam design or dispatch optimization.
def simulate(q,d,c,initial,years):
 s=initial;rr=[]
 for y in range(1,years+1):
  for m,(x,yneed) in enumerate(zip(q,d),1):
   old=s;avail=old+x;served=min(yneed,avail);after=avail-served
   spill=max(0,after-c);s=after-spill;short=yneed-served
   residual=s-old-x+served+spill
   rr.append(dict(year=y,month=m,inflow_m3=float(x),demand_m3=float(yneed),storage_open_m3=float(old),served_m3=float(served),shortage_m3=float(short),spill_m3=float(spill),storage_end_m3=float(s),water_residual_m3=float(residual),actual_eligible_m3=0))
   assert s>=0 and s<=c+max(1,c)*1e-14 and abs(residual)<=max(1,old+x)*1e-12
 return rr
controls=[]
for cap,expected in [(1.,0.),(.5,.5)]:
 q=np.array([2.,0.]);d=np.array([1.,1.]);x=simulate(q,d,cap,0.,2)
 observed=sum(r['shortage_m3'] for r in x if r['year']==2)
 controls.append(dict(name=f'artificial two-month cycle, capacity {cap}',expected_shortage=expected,observed_shortage=observed,max_residual=max(abs(r['water_residual_m3']) for r in x),passed=abs(observed-expected)<1e-12))
assert all(x['passed'] for x in controls)
rows=[];summary=[]
for case in ('R08-coupled','R09-symmetric'):
 rr=sorted([x for x in r if x['group']=='N03-LOCAL-UNION' and x['case']==case and float(x['dt_h'])==3 and int(x['year'])==2],key=lambda x:int(x['month']))
 q=np.array([float(x['boundary_m3']) for x in rr]);assert len(q)==12
 for f in (.3,.75,1.):
  x=q*f;net=dem-x;annual_gap=max(0,float(net.sum()));cyc=None if annual_gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
  capacities=[('zero',0.),('R08-candidate',2166756667.021267)]
  if cyc is not None:capacities.append(('analytic-gap-bound',cyc))
  for label,cap in capacities:
   for name,s0 in [('empty',0.),('full',cap)]:
    zz=simulate(x,dem,cap,s0,3)
    for z in zz:rows.append(dict(case=case,capture_fraction=f,capacity_case=label,capacity_m3=cap,initial=name,**z))
    y3=[z for z in zz if z['year']==3];short=sum(z['shortage_m3'] for z in y3);spill=sum(z['spill_m3'] for z in y3);drift=y3[-1]['storage_end_m3']-y3[0]['storage_open_m3']
    # Independent annual mass ledger: supply + opening - closing = served + spill.
    ind=float(x.sum()+y3[0]['storage_open_m3']-y3[-1]['storage_end_m3']-sum(z['served_m3'] for z in y3)-spill)
    assert abs(ind)/max(1,float(x.sum()+cap))<1e-12
    summary.append(dict(case=case,capture_fraction=f,capacity_case=label,capacity_m3=cap,initial=name,annual_gap_lower_m3=annual_gap,analytic_cyclic_need_m3=cyc,third_year_shortage_m3=short,third_year_spill_m3=spill,third_year_storage_drift_m3=drift,independent_annual_mass_residual_m3=ind,actual_eligible_m3=0))
write('seasonal-storage.tsv',rows);dump('SEASONAL-STORAGE-SUMMARY.json',summary);dump('STORAGE-CONTROLS.json',controls)
