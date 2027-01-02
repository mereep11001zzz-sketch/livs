from explore import *
import json,os,csv
out=P.Path(os.getenv('R24_OUTPUT',str(p/'results')));out.mkdir(parents=True,exist_ok=True)
cfg=(.85,.06,.42,90,55,70,80,120,12000,18000)
r=[]
for n in (16,32,64,128):
 h=create(cfg);assert h;rows=[];prev=st(h);maxerr=0;groundmax=0
 for t in range(1800):
  c=cmd(t,prev,(.22,.12),(.10,.70),(60,90),-.40,width=.06);a=adv(h,c,n);rows.append(a)
  maxerr=max(maxerr,abs(cfg[3]/9.81*(a[66]-prev[66])*60-sum(a[k] for k in(68,70,76))),abs(cfg[3]/9.81*(a[67]-prev[67])*60-sum(a[k]for k in(69,71,77))))
  if t>=1020:groundmax=max(groundmax,math.hypot(*a[72:74]),math.hypot(*a[74:76]))
  prev=a
 err=math.hypot(a[64]-.22,a[65]-.12);settled=all(math.hypot(x[66],x[67])<.001 and x[91] and math.hypot(x[64]-.22,x[65]-.12)<.005 for x in rows[-30:])
 r.append(dict(n=n,position=list(a[64:68]),error=err,settled=settled,momentum=maxerr,ground_max_during_carry=groundmax));l.livs_r24_destroy(h)
print(r);(out/'FEEDBACK-RESULT.json').write_text(json.dumps(r,indent=2)+'\n')
# feedback is additional test, not substitute for failed fixed input
