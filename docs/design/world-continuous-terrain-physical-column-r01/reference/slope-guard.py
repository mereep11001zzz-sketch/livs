#!/usr/bin/env python3
"""W116 exact stated F slope budget with all cardinal and allowed diagonal land edges."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--F-height',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
D=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin',dtype='<i2').reshape(1500,3000);F=np.fromfile(a.F_height,dtype='<i2').reshape(1500,3000)
t=np.load('/tmp/livs-w110-shared/combined-land-topology.npz');land=t['landmask'];assert np.array_equal(F[~land],D[~land])
freeze=Path('/tmp/livs-w116-terrain/freeze.json');rules=json.loads(freeze.read_text())
def arc(r,c,r2,c2):
 lati=np.arcsin(1-2*(r+.5)/1500);latj=np.arcsin(1-2*(r2+.5)/1500)
 dlo=(c2-c)*2*np.pi/3000
 q=np.sin((lati-latj)/2)**2+np.cos(lati)*np.cos(latj)*np.sin(dlo/2)**2
 return 2500000*np.arcsin(np.sqrt(np.clip(q,0,1)))
reports=[]
for dr,dc in [(1,0),(0,1),(1,1),(1,-1)]:
 count=0;viol=0;maxv=-1;oldsteep=0;newsteep=0;steepreg=0;bad=[];touch=0
 for r0 in range(0,1500,100):
  r1=min(1500-dr,r0+100)
  if r1<=r0:continue
  r,c=np.mgrid[r0:r1,0:3000];r2=r+dr;c2=(c+dc)%3000;k=land[r,c]&land[r2,c2]
  if dr and dc:k&=land[r2,c]&land[r,c2]
  r,c,r2,c2=r[k],c[k],r2[k],c2[k];d=arc(r,c,r2,c2)
  db=np.abs(D[r,c].astype(int)-D[r2,c2]);fb=np.abs(F[r,c].astype(int)-F[r2,c2]);budget=np.maximum(db,np.floor(.25*d).astype(int));v=fb-budget
  count+=len(v);viol+=int((v>0).sum());maxv=max(maxv,int(v.max()) if len(v) else -1);oldsteep+=int((db>d*.25).sum());newsteep+=int((fb>d*.25).sum());steepreg+=int(((db>d*.25)&(fb>db)).sum());touch+=int(((D[r,c]!=F[r,c])|(D[r2,c2]!=F[r2,c2])).sum())
  if np.any(v>0) and len(bad)<10:
   ii=np.flatnonzero(v>0)[:10-len(bad)]
   bad.extend({'ids':[int(r[i]*3000+c[i]),int(r2[i]*3000+c2[i])],'D_delta_m':int(db[i]),'F_delta_m':int(fb[i]),'budget_m':int(budget[i]),'edge_m':float(d[i]),'violation_m':int(v[i])} for i in ii)
 reports.append({'dr_dc':[dr,dc],'edge_count':count,'touches_F_edit':touch,'violating_edges':viol,'max_delta_over_budget_m':maxv,'D_grade_over_25pct':oldsteep,'F_grade_over_25pct':newsteep,'D_already_steep_worsened':steepreg,'first_violations':bad})
r,c=np.indices(D.shape,sparse=True);lat=np.degrees(np.arcsin(1-2*(r+.5)/1500));ice=land&((lat<=-60)|(lat>=70)|((lat>=60)&(D>=1000)));peak=land&(D==D[land].max())
out={'contract_SHA256':hashlib.sha256(freeze.read_bytes()).hexdigest(),'F_decoded_SHA256':hashlib.sha256(F.tobytes()).hexdigest(),'scope':'Cardinal and both diagonal land-edges, longitude periodic, diagonal only both orthogonal land. Budget max(D absolute height difference, floor(0.25 exact sphere edge metres)); all independently audited. Ice proxy geographic check separate from creator C7-specific mask. Road grade not certified.','directions':reports,'total_edges':sum(q['edge_count'] for q in reports),'violating_edges':sum(q['violating_edges'] for q in reports),'all_slope_budget_pass':all(q['violating_edges']==0 for q in reports),'ice_proxy_test':{'cells':int(ice.sum()),'changed':int(np.count_nonzero(F[ice]!=D[ice]))},'highest_D_peak_test':{'cells':int(peak.sum()),'changed':int(np.count_nonzero(F[peak]!=D[peak]))}}
a.out.write_text(json.dumps(out,indent=2)+'\n')
print(out)
