import json,pathlib,numpy as np
D=pathlib.Path(__file__).parent;out=[]
for n in (120,240,480):
 f=D/f'R25-move-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));old=json.load(open(D.parents[1]/'parallel-r24/body'/f'R24-move-{n}.json'));ph=next(x for x in old['phases'] if x['name']=='translate');state=ph['history'][n//2-1];V=.025*(30*.5**2-60*.5**3+30*.5**4)/2.4;X=.0125;Tstop=1.2;xs=X+V*Tstop/2
 rows=[];bad=[];count=0;worst={};lastx=X;lastv=V
 def ck(name,val,lim):
  global count
  count+=1;val=float(val);worst[name]=max(worst.get(name,0),val)
  if val>lim:bad.append([name,val,lim])
 ck('exact prior midpoint q',max(abs(np.array(state['q'])-r['initial_q'])),0);ck('exact prior midpoint v',max(abs(np.array(state['v'])-r['initial_v'])),0);ck('exact prior midpoint dx',abs(state['table_next_dx_m']-r['fixture']['initial_dx']),0)
 for p in r['phases']:
  T=p['duration_s'];name=p['name']
  def analytic(u):
   if name=='stop':return X+V*T*(u-u**3+u**4/2),V*(1-u)**2*(1+2*u),-6*V*u*(1-u)/T
   if name=='returnLoaded':return xs*(1-u**3*(10-15*u+6*u*u)),-xs*30*u*u*(1-u)**2/T,-xs*60*u*(1-u)*(1-2*u)/T**2
   if name in ('holdStop','unload','releaseLift','hover','lowerRecontact','reload4','hold4'):return xs,0.,0.
   return 0.,0.,0.
  for h in p['history']:
   u=h['k']/n;a,v,acc=analytic(u);b,w,_=analytic((h['k']+1)/n)
   ck('analytic x',max(abs(a-h['table_dx_m']),abs(b-h['table_next_dx_m'])),1e-12);ck('analytic v',max(abs(v-h['table_velocity_m_s']),abs(w-h['table_next_velocity_m_s'])),1e-12);ck('analytic accel',abs(acc-h['table_accel_m_s2']),1e-12)
   ck('position continuity',abs(lastx-h['table_dx_m']),1e-12);ck('velocity continuity',abs(lastv-h['table_velocity_m_s']),1e-12)
   lastx=h['table_next_dx_m'];lastv=h['table_next_velocity_m_s']
  rows.append(dict(phase=name,x_end=lastx,v_end=lastv))
 ck('terminal table x/v',max(abs(lastx),abs(lastv)),1e-12)
 out.append(dict(n=n,checks=count,passes=count-len(bad),failures=bad,worst=worst,phases=rows,stage_initial_speed_m_s=V,stage_stop_x_m=xs,stage_mass_kinetic_J=20*V*V/2))
(D/'STAGE-KINEMATIC-AUDIT.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
