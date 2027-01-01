"""Analytic matched synthetic control: identical mass and count, different
surviving parent and fragment mass spectrum. Equal-density spheres ONLY."""
import json,math
rows=[]
for name,f in [('chipping',[.9988]+[.0001]*12),('equal_split',[1/13]*13)]:
 rows.append(dict(name=name,mass=sum(f),count=len(f),net_new=len(f)-1,largest=max(f),area_ratio=sum(x**(2/3) for x in f),fractions=f))
assert abs(rows[0]['mass']-rows[1]['mass'])<1e-12
assert rows[0]['net_new']==rows[1]['net_new']==12
json.dump(rows,open('fragment-distribution-control.json','w'),indent=2)
print(rows)
