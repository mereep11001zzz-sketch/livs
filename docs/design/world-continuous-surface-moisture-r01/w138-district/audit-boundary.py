# Independent stream replay of visible food stock, with per-day boundary continuity.
import csv,gzip,collections,json
from pathlib import Path
p=Path(__file__).resolve().parent
units={'cereal_g','protein_chilled_g','pulse_dry_g','veg_fresh_g','veg_preserved_g','fruit_fresh_g','fruit_preserved_g','oil_g'}
rows=[];checks=[]
for filename in ('ledger.csv.gz','regional-ledger.csv.gz'):
 f=p/filename
 if not f.exists():continue
 stock=collections.Counter();released=collections.Counter();used=collections.Counter();waste=collections.Counter();last=None;cur=None
 def state():
  if last is None:return
  for u in units:
   q=sum(n for (node,unit),n in stock.items() if unit==u)
   assert q>=0 and released[u]==q+used[u]+waste[u],(cur,last,u,released[u],q,used[u],waste[u])
   rows.append(dict(file=filename,scenario=cur,day=last,unit=u,visible_stock_g=q,consumed_to_date_g=used[u],quarantine_to_date_g=waste[u],released_to_date_g=released[u]))
 with gzip.open(f,'rt') as fp:
  for r in csv.DictReader(fp):
   s=r['scenario'];day=int(r['day']);u=r['unit']
   if cur!=s:
    state();stock.clear();released.clear();used.clear();waste.clear();last=None;cur=s
   if last!=day:state();last=day
   if u not in units or r['status']!='ok' or int(r['quantity'])==0:continue
   n=int(r['quantity']);a=r['source'];b=r['destination']
   if a.startswith(('FUTURE:','FUTURE_DAY:','FOOD_FUTURE:')):released[u]+=n
   else:
    # In old reference log grain proxy has zero initial depot stock. All input is released from future source.
    stock[a,u]-=n;assert stock[a,u]>=0,(filename,s,day,a,u,stock[a,u])
   if b=='CONSUMED':used[u]+=n
   elif b=='GROCERY-WASTE':waste[u]+=n
   else:stock[b,u]+=n
 state()
 checks.append({'source':filename,'visible_stock_conserved':True})
with open(p/'food-stock-replay.csv','w',newline='') as fp:
 w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(p/'food-stock-replay.json').write_text(json.dumps({'checks':checks,'day_unit_rows':len(rows),'scope':'streamed visible food stock reconstructs all releases/use/waste and carries unopened stock across day/year; no reset event inserted'},indent=2)+'\n')
