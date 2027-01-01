"""Source admission control: candidate cannot be admitted without evidence and finite capacity."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent
req=('forcing','endpoints','groundwater_routing','environmental_flow','rights','treatment','delivery')
def admit(p):
 if any(p.get(k)!=True for k in req):return 0.
 return max(0.,min(p['runoff']-p['reserve'],p['intake'],p['treatment_limit'],p['delivery_limit']))
p={k:True for k in req};p.update(runoff=100,reserve=30,intake=65,treatment_limit=60,delivery_limit=50)
rows=[]
for k in req:
 q=p.copy();q[k]=False;rows.append(dict(case='missing '+k,value=admit(q),expected=0,synthetic=True))
rows.append(dict(case='full synthetic matched positive',value=admit(p),expected=50,synthetic=True))
q=p.copy();q['reserve']=105;rows.append(dict(case='reserve exceeds runoff',value=admit(q),expected=0,synthetic=True))
actual=json.loads((D/'SOURCE-TO-SUPPLY.json').read_text())
for a in actual:rows.append(dict(case=a['source_id']+':'+str(a['month']),value=admit({'runoff':a['candidate_m3']}),expected=0,synthetic=False))
assert all(x['expected']==x['value'] for x in rows)
(D/'SOURCE-ELIGIBILITY-CHECKS.json').write_text(json.dumps(rows,indent=2)+'\n')
