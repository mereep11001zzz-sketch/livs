import pathlib,json,numpy as np
D=pathlib.Path(__file__).parent;result=[]
for n in (120,240,480):
 file=D/f'R24-move-{n}.json'
 if not file.exists():continue
 r=json.load(open(file));err={};checks=0;fail=[]
 def ck(k,z,limit):
  global checks
  checks+=1;z=float(z);err[k]=max(err.get(k,0),z)
  if z>limit:fail.append([k,z,limit])
 last=0.
 for p in r['phases']:
  for h in p['history']:
   i=h['k'];T=p['duration_s'];name=p['name'];u=i/n;u1=(i+1)/n
   # Separate factorized smoothstep polynomial, derivative independently differentiated.
   f=lambda t:t**3*(10-15*t+6*t*t)
   a=lambda t:60*t*(1-t)*(1-2*t)/(T*T)
   if name=='translate':x0,x1,acc=.025*f(u),.025*f(u1),.025*a(u)
   elif name=='returnLoaded':x0,x1,acc=.025*(1-f(u)),.025*(1-f(u1)),-.025*a(u)
   elif name=='holdMoved':x0=x1=.025;acc=0.
   else:x0=x1=acc=0.
   ck('position continuity',abs(last-h['table_dx_m']),1e-12);ck('analytic displacement',max(abs(h['table_dx_m']-x0),abs(h['table_next_dx_m']-x1)),1e-12);ck('analytic acceleration',abs(h['table_accel_m_s2']-acc),1e-12);last=h['table_next_dx_m']
  if p['name'] in ('translate','returnLoaded','holdMoved'):ck('complete phase',abs(len(p['history'])-n),0)
 ck('initial/terminal zero translation',abs(last),1e-12)
 result.append(dict(n=n,checks=checks,passes=checks-len(fail),failures=fail,worst=err))
(D/'STAGE-KINEMATIC-AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
