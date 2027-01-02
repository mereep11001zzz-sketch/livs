#!/usr/bin/env python3
"""Independent observed grid/path readback from actual fixture and plan-time feet. Not rendering-based visibility."""
from pathlib import Path
import json,sys,math
from audit_geometry import seg_hit,inside
C=Path(sys.argv[1]);O=Path(sys.argv[2]);R=Path(__file__).parent
spec=json.load(open(R/'NATIVE-PROFILES.json'));reports=[];errors=[]
for s in spec:
 d=C/'evidence'/s['name'];trace=[json.loads(l)for l in (d/'trace.jsonl').read_text().splitlines()];rects=[]
 for line in (d/'fixture.txt').read_text().splitlines():
  x=line.split()
  if x and x[0]=='R':rects.append(tuple(float(v)/1000 for v in x[1:]))
 for p in sorted(d.glob('plan-*.json')):
  z=json.load(open(p));sid=int(p.stem.split('-')[1]);t=next(x for x in trace if x['action']=='G' and x['sessions'] and x['sessions'][-1]['session']==sid)
  a=t['actual_state'];g=z['grid'];origin=g['origin_mm'];res=g['res_mm'];w=g['width'];h=g['depth'];checked=0;paths=0;bad=0
  for i,j in enumerate((16,25)):
   feet=(a[j],a[j+1]);obs=z['observed'][i];assert len(obs)==w*h
   for k in range(w*h):
    x=(origin[0]+(k%w)*res,origin[1]+(k//w)*res);q=(x[0]/1000,x[1]/1000)
    visible=math.dist(feet,q)<=1.2 and not any(seg_hit(feet,q,r,0)for r in rects)
    blocked=any(inside(q,r,.186)for r in rects+[(0,-.04,1,.04)])
    exp=int(blocked) if visible else 2
    if exp!=obs[k]:errors.append([s['name'],sid,i,k,exp,obs[k]]);bad+=1
    checked+=1
   prev=(round(feet[0]*1000/res)*res,round(feet[1]*1000/res)*res)
   for x in z['paths'][i]:
    k=(x[1]-origin[1])//res*w+(x[0]-origin[0])//res
    if not 0<=k<len(obs)or obs[k]!=0 or abs(x[0]-prev[0])+abs(x[1]-prev[1])!=res:errors.append([s['name'],sid,i,'path',x]);bad+=1
    prev=x;paths+=1
  reports.append({'profile':s['name'],'session':sid,'plan_tick':t['tick'],'observed_cells':checked,'path_cells':paths,'rc':z['rc'],'choice':z['choice'],'errors':bad})
O.write_text(json.dumps({'reports':reports,'observed_cells':sum(x['observed_cells']for x in reports),'path_cells':sum(x['path_cells']for x in reports),'errors':errors},indent=2)+'\n')
print(len(reports),sum(x['observed_cells']for x in reports),sum(x['path_cells']for x in reports),len(errors))
assert not errors
