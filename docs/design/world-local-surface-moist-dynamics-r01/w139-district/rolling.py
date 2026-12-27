import csv,gzip,collections
from pathlib import Path
p=Path(__file__).resolve().parent
rows=[]
for n in ('individual-meals.csv.gz','regional-meals.csv.gz'):
 by=collections.defaultdict(list)
 with gzip.open(p/n,'rt') as f:
  for r in csv.DictReader(f):by[r['scenario'],r['actor']].append((int(r['day']),int(r['serve']),r['status']=='fulfilled'))
 for (s,a),vv in by.items():
  vv.sort();c=collections.Counter();streak=mx=0
  for day,t,ok in vv:
   c[day]+=int(ok);streak=0 if ok else streak+1;mx=max(mx,streak)
  days=max(c)+1
  rows.append(dict(scenario=s,actor=a,total=sum(c.values()),zero_meal_days=sum(c[i]==0 for i in range(days)),worst_rolling_7d=min(sum(c[k] for k in range(i,i+7)) for i in range(days-6)),longest_missed_meal_slots=mx))
with open(p/'rolling-individual.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
