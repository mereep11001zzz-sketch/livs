from fractions import Fraction as F
from pathlib import Path
import csv
P=Path(__file__).resolve().parent
rows=[]
for D in [120,150,165,180,185,216,222,240]:
 for machines in [2,3,4]:
  for roster in ['mon_fri','staggered_7d']:
   for demand in [50,60]:
    for start in [0,100]:
     stock=start;wip=F(0);totalmiss=0
     for y in range(1,4):
      opening=stock;produced=served=miss=0;shift_count=0;stops=0;idle=F(0)
      for d in range(365):
       # first year Jan 1 Monday; weekdays carry across year boundary.
       open_day=roster=='staggered_7d' or ((y-1)*365+d)%7<5
       # daily fulfilment may use beginning inventory or units produced before end-of-day;
       # no service can use future-day production.
       h=F(8*D,24) if open_day else F(0);shift_count+=open_day
       available=h+wip
       cycles=available//2;needed=max(0,demand+150-stock)
       done=min(cycles,needed//machines)
       if done<cycles:stops+=1;idle+=available-2*done;wip=F(0)
       else:wip=available-2*done
       new=done*machines;produced+=new;available_goods=stock+new
       eat=min(demand,available_goods);served+=eat;miss+=demand-eat;stock=available_goods-eat
       assert 0<=stock<=150 and 0<=wip<2
      assert opening+produced==served+stock and served+miss==365*demand
      totalmiss+=miss
      rows.append(dict(D=D,machines=machines,roster=roster,demand=demand,initial_stock=start,year=y,open_days=shift_count,produced=produced,served=served,unmet=miss,end_stock=stock,capacity_stop_days=stops,idle_min_per_machine=float(idle),wip_min_per_machine=float(wip)))
with (P/'finite-production.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(len(rows))
