"""Independent cyclic-reservoir audit of R04 candidate results, rounded TSV precision."""
import csv,json,collections
from decimal import Decimal as D
from pathlib import Path
P=Path(__file__).resolve().parent;S=P.parent/'supply'
T=lambda p:list(csv.DictReader(p.open(),delimiter='\t'));check=[]
def ck(n,obs,exp):check.append(dict(name=n,observed=obs,expected=exp,pass_=obs==exp));assert obs==exp,n
rows=T(S/'periodic-country-monthly.tsv');summary=T(S/'periodic-country-feasibility.tsv');groups=collections.defaultdict(list)
key=lambda r:(r['country_id'],r['source'],D(r['capture_fraction']),r['storage'])
for r in rows:groups[key(r)].append(r)
def sumcol(rr,n):return sum(D(r[n]) for r in rr)
def near(label,a,b,tol):ck(label,abs(a-b)<=D(tol),True)
mins=[]
for r in summary:
 k=key(r);q=sorted(groups[k],key=lambda r:int(r['month']))
 tag='|'.join(map(str,k));ck(tag+' months',[int(z['month']) for z in q],list(range(1,13)))
 c=D(r['annual_supply_m3']);need=D(r['annual_need_m3']);net=[]
 near(tag+' annual inflow',sumcol(q,'candidate_inflow_m3'),c,'.007')
 near(tag+' annual need',sumcol(q,'domestic_need_m3')+sumcol(q,'farm_need_m3'),need,'.013')
 near(tag+' domestic gap',sumcol(q,'domestic_gap_m3'),D(r['domestic_gap_m3']),'.007')
 near(tag+' farm gap',sumcol(q,'farm_gap_m3'),D(r['farm_gap_m3']),'.007')
 for i,z in enumerate(q):
  n=tag+' '+z['month'];a,b,v,d,f,g,h,w=(D(z[x]) for x in ['opening_m3','closing_m3','candidate_inflow_m3','domestic_need_m3','farm_need_m3','domestic_gap_m3','farm_gap_m3','spill_m3'])
  # Eight quantities rounded to .001 m3; allow < .004 m3 and finite algorithm tolerance.
  near(n+' water conservation',a+v-d-f+g+h-w,b,'.0041')
  ck(n+' nonnegative rounded',min(a,b,v,d,f,g,h,w)>=D('-.001'),True)
  ck(n+' actual forbidden',z['actual_supply'],'False')
  near(n+' periodic handoff',b,D(q[(i+1)%12]['opening_m3']),'.003')
  net.append(d+f-v)
 # If annual capture enough, exact unrestricted min cyclic capacity = max deficit contiguous arc,
 # starting and ending at month boundaries, not an arbitrary initial stock.
 if need-c<=D('.002'):
  mincap=max([D(0)]+[sum((net+net)[i:i+j]) for i in range(12) for j in range(1,13)])
  if r['min_capacity_full_service_m3']!='':
   near(tag+' capacity via cyclic arc',mincap,D(r['min_capacity_full_service_m3']),'.016')
   mins.append({'key':list(map(str,k)),'independent_min_m3':str(mincap),'reported_min_m3':r['min_capacity_full_service_m3']})
 # Total deficits never below annual shortage as periodic start/end cannot create water.
 ck(tag+' annual bound',D(r['domestic_gap_m3'])+D(r['farm_gap_m3'])+D('.018')>=max(D(0),need-c),True)
 ck(tag+' actual supply',r['actual_supply'],'False')
out={'scope':'periodic candidate water ledger and independent cyclic arc; no actual supply','groups':len(groups),'months':len(rows),'independent_capacities':mins,'tests':check,'passed':len(check),'failed':0,'actual_supply':False,'production_authorization':False}
(P/'PERIODIC-CROSS.json').write_text(json.dumps(out,indent=2)+'\n');print('periodic cross',len(check),'monthly rows',len(rows),'candidate capacities',len(mins))
