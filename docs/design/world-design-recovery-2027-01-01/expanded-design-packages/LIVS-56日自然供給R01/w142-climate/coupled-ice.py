"""W141 frozen local ring experiment: finite surface + 2 moist enthalpy layers,
prescribed horizontal transport. No real geographic climate, no momentum solve."""
import numpy as np,csv,json,hashlib,glob,io,sys
from pathlib import Path
P=Path('w142-climate');freeze=P/'design-freeze.json';assert hashlib.sha256(freeze.read_bytes()).hexdigest()==(P/'design-freeze.sha256').read_text().split()[0]
D=json.loads(freeze.read_text());assert hashlib.sha256(Path(D['base']['source']).read_bytes()).hexdigest()==D['base']['sha256']
DAY=86400.;N=24;DX=100000.;G=9.80665;RD=287.05;CD=1004.;CV=1850.;CL=4186.;LV=2.5e6;SIG=5.670374419e-8
R140=Path('recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-hydro');R139=Path('recovered/w139/docs/design/world-local-surface-moist-dynamics-r01/w139-root')
refs=list(csv.DictReader(open(R140/'representative-columns.csv')));trefs=list(csv.DictReader(open(R140/'fixed-temperature-boundary-requirement.csv')))
def ref(n):return next(q for q in refs if q['sample']==n),next(q for q in trefs if q['sample']==n and q['season']=='0' and q['days_per_season']=='14.0')
ra,ta=ref('ocean_arabia');rl,tl=ref('P143')
sea=np.arange(N)<12;land=~sea;lat=np.radians((float(ra['lat'])+float(rl['lat']))*.5)
p0=np.where(sea,float(ra['surface_pressure_assumed_Pa']),float(rl['surface_pressure_assumed_Pa']));Ts0=np.where(sea,float(ta['old_surface_T_C']),float(tl['old_surface_T_C']))
CB=np.where(sea,0.,.5*1600*800.);top=.1*p0/G;albedo=np.where(sea,.07,.18)
def es(T):return 611.2*np.exp(17.67*np.clip(T,-80,60)/(np.clip(T,-80,60)+243.5))
def sat(T,p):return .622*es(T)/np.maximum(p-es(T),1e-8)
def temp(H,V,D):return (H-LV*V)/(D*CD+CV*V)
def pressure(state):
 a,b=state['a'],state['b'];bottom=G*(top+a[0]+a[1]+b[0]+b[1]);p1=G*(top+b[0]+b[1]+.5*(a[0]+a[1]));p2=G*(top+.5*(b[0]+b[1]));return bottom,p1,p2
def initialise(ocean=10000., cold=False):
 Ts0=np.full(N,2.) if cold else globals()["Ts0"]
 d1=.3*p0/G;d2=.6*p0/G;t1=Ts0-3;t2=Ts0-25
 v1=.6*d1*sat(t1,.85*p0);v2=.4*d2*sat(t2,.4*p0)
 W=np.where(sea,ocean,50.);return dict(a=np.stack([d1,v1,(d1*CD+CV*v1)*t1+LV*v1]),b=np.stack([d2,v2,(d2*CD+CV*v2)*t2+LV*v2]),W=W,HS=(CB+CL*W)*Ts0,ro=np.zeros(N),rh=np.zeros(N),time=0.,SW=0.,OLR=0.,ev=np.zeros(N),rain=np.zeros(N),surface_diff=0.,horizontal_abs=0.,steps=0,freeze=np.zeros(N),melt=np.zeros(N),max_ice=np.zeros(N),ice_time=np.zeros(N),Tguard=Ts0-5)
def minmod(a,b):return np.where(a*b>0,np.sign(a)*np.minimum(np.abs(a),np.abs(b)),0.)
def rate(q,u,dx,method):
 if method=='upwind':sl=np.zeros_like(q)
 else:sl=minmod(q-np.roll(q,1,axis=-1),np.roll(q,-1,axis=-1)-q)
 flux=u*(q+.5*sl if u>=0 else np.roll(q-.5*sl,-1,axis=-1))
 return -(flux-np.roll(flux,1,axis=-1))/dx
def adv(q,u,dt,dx=DX,method='muscl'):
 if u==0:return q.copy()
 assert abs(u)*dt/dx<=.5
 q1=q+dt*rate(q,u,dx,method)
 return .5*q+.5*(q1+dt*rate(q1,u,dx,method))
def operator_tests():
 result={}
 for n in [24,48,96]:
  dx=2400000/n;u=5.;tend=2400000/u;dt=tend/round(tend/(.4*dx/u));steps=round(tend/dt)
  pos=(np.arange(n)+.5)/n;q=1+.2*np.sin(2*np.pi*pos)
  for m in ['upwind','muscl']:
   uniform=np.ones(n);assert np.array_equal(adv(uniform,u,dt,dx,m),uniform)
   v=q.copy()
   for _ in range(steps):v=adv(v,u,dt,dx,m)
   assert v.min()>=0 and abs(v.sum()-q.sum())<1e-9
   result[f'{n}_{m}']=dict(rms=float(np.sqrt(np.mean((v-q)**2))),mass_error=float(v.sum()-q.sum()),steps=steps)
 return result
def adjust(q,p):
 D,V,H=q;T=temp(H,V,D);cond=V>D*sat(T,p);rain=np.zeros_like(V);hp=np.zeros_like(V)
 if np.any(cond):
  ii=np.flatnonzero(cond);m=V[ii];h=H[ii];dry=D[ii];pp=p[ii];lo=T[ii].copy();hi=np.full(len(ii),60.)
  def fun(t):
   v=np.minimum(m,dry*sat(t,pp));return (dry*CD+m*CL)*t+v*(LV+(CV-CL)*t)-h
  if np.any(fun(hi)<0) or np.any(lo>60):raise RuntimeError('saturation root outside model range; no heat cap')
  # paired bisection, conserved enthalpy after liquid precipitation leaves
  for _ in range(25):
   mid=(lo+hi)*.5;mask=fun(mid)>0;hi=np.where(mask,mid,hi);lo=np.where(mask,lo,mid)
  tf=(lo+hi)*.5;vp=np.minimum(m,dry*sat(tf,pp));rain[ii]=m-vp;hp[ii]=rain[ii]*CL*tf;V[ii]=vp;H[ii]=h-hp[ii]
 return q,rain,hp
def totals(st):
 return np.array([st['a'][0].sum()+st['b'][0].sum(),(st['a'][1]+st['b'][1]+st['W']+st['ro']).sum(),(st['a'][2]+st['b'][2]+st['HS']+st['rh']).sum()])
def solar(t,year):
 phase=(t/year)%1;delta=np.radians(23.4)*np.sin(2*np.pi*phase);hour=np.arccos(np.clip(-np.tan(lat)*np.tan(delta),-1,1));return 1361*max(0,(hour*np.sin(lat)*np.sin(delta)+np.cos(lat)*np.cos(delta)*np.sin(hour))/np.pi)
LF=334000.;CI=2100.;RHOI=917.;KI=2.2
def phase(W,HS,B):
 W,HS,B=np.broadcast_arrays(W,HS,B)
 if not np.all(np.isfinite(W)) or not np.all(np.isfinite(HS)) or not np.all(np.isfinite(B)) or np.any(B<0) or np.any(W<0) or np.any((W==0)&(B<=0)):
  raise RuntimeError("invalid surface phase domain")
 I=np.where(HS>=0,0.,np.where(HS<=-LF*W,W,-HS/LF))
 L=W-I
 T=np.where(HS>=0,HS/(B+CL*W),np.where(HS<=-LF*W,(HS+LF*W)/(B+CI*W),0.))
 return T,L,I
def reconstruct(T,L,I,B):
 return (B+CL*L+CI*I)*T-LF*I
def surface_feedback(T,I):
 cover=np.minimum(I/50.,1.)
 alb=albedo+(0.55-albedo)*cover
 h=I/RHOI;K=1./(1+(h+np.roll(h,-1))/(2*KI))
 f=np.where(sea&np.roll(sea,-1),K*(T-np.roll(T,-1)),0.)
 return alb,-(f-np.roll(f,1))
def ice_diagnostic(st,oldI,dt):
 T,L,I=phase(st['W'],st['HS'],CB)
 delta=I-oldI
 st['freeze']+=np.maximum(delta,0)
 st['melt']+=np.maximum(-delta,0)
 st['max_ice']=np.maximum(st['max_ice'],I)
 st['ice_time']+=(I>0)*dt
 return T,L,I
def step(st,dt,year,u1,u2,method='muscl',ocap=10000.):
 # horizontal dynamic mass and moist enthalpy transported together; no diagnosed momentum.
 olda,oldb=st['a'],st['b'];a=adv(olda,u1,dt,method=method);b=adv(oldb,u2,dt,method=method)
 st['horizontal_abs']+=float(np.abs(a-olda).sum()+np.abs(b-oldb).sum()) # heterogeneous units; diagnostic only not used
 assert np.all(a[:2]>=-1e-10) and np.all(b[:2]>=-1e-10) and min(a[0].min(),b[0].min())>1.
 st['a']=a;st['b']=b;W=st['W'];HS=st['HS'];Ts,L,oldI=phase(W,HS,CB);T1=temp(a[2],a[1],a[0]);T2=temp(b[2],b[1],b[0]);ps,p1,p2=pressure(st)
 if min(T1.min(),T2.min(),Ts.min())<-80 or max(T1.max(),T2.max(),Ts.max())>60:raise RuntimeError('temperature beyond saturation domain; no external cap')
 alb,dif=surface_feedback(Ts,oldI)
 topSW=solar(st['time']+.5*dt,year);swS=topSW*.75*.65*(1-alb);swA=topSW*.75*.35
 S=SIG*(Ts+273.15)**4;A=.75*SIG*(T1+273.15)**4;B=.5*SIG*(T2+273.15)**4
 Qs=-S+A+.25*B+swS;Q1=.75*(S+B)-2*A+.6*swA;Q2=.5*(.25*S+A)-2*B+.4*swA
 OLR=.5*(.25*S+A)+B
 sens=8*(Ts-T1);vertical=1.5*(T1-T2);Qs-=sens;Q1+=sens-vertical;Q2+=vertical
 # ocean-ocean heat exchange, no external heat or water. Face flux positive left→right.
 Qs+=dif
 st['surface_diff']+=float(abs(dif).sum()*dt)
 # bulk evaporation demand computed from actual local humidity and temperature;
 # same prescribed surface turbulence speed even no-horizontal control, no old P/E multiplier.
 rho=ps/(RD*(Ts+273.15));humid=rho*.0012*5*np.maximum(0,sat(Ts,ps)-a[1]/a[0])*dt
 hv=LV+CV*Ts;Tguard=st["Tguard"]
 energy=np.maximum(0,(HS+Qs*dt-(CB+W*CL)*Tguard)/np.maximum(hv-CL*Tguard,1e5))
 ev=np.minimum.reduce([humid,energy,L]);evH=ev*hv
 W-=ev;HS+=Qs*dt-evH;a[1]+=ev;a[2]+=Q1*dt+evH;b[2]+=Q2*dt
 # equal dry-mass exchange between layers; vapor and sensible/latent enthalpy exchanged exactly
 T1=temp(a[2],a[1],a[0]);T2=temp(b[2],b[1],b[0])
 mix=np.minimum(a[0],b[0])*(1-np.exp(-dt/(2*DAY)))
 m12=np.minimum(a[1],mix*a[1]/a[0]);m21=np.minimum(b[1],mix*b[1]/b[0]);hv12=m12*(LV+CV*T1);hv21=m21*(LV+CV*T2);dry=mix*CD*(T1-T2)
 a[1]+=m21-m12;b[1]+=m12-m21;a[2]+=hv21-hv12-dry;b[2]+=hv12-hv21+dry
 ps,p1,p2=pressure(st);a,r1,hp1=adjust(a,p1);b,r2,hp2=adjust(b,p2)
 st['a']=a;st['b']=b;rain=r1+r2;W+=rain;HS+=hp1+hp2
 cap=np.where(sea,ocap,100.);ts,liquid,_=phase(W,HS,CB);overflow=np.minimum(np.maximum(0,W-cap),liquid);rh=overflow*CL*ts;W-=overflow;HS-=rh;st['ro']+=overflow;st['rh']+=rh
 st['SW']+=float((swS+swA).sum()*dt);st['OLR']+=float(OLR.sum()*dt);st['ev']+=ev;st['rain']+=rain
 st['time']+=dt;st['steps']+=1
 ps,p1,p2=pressure(st);t1=temp(a[2],a[1],a[0]);t2=temp(b[2],b[1],b[0]);ts,ll,ii=ice_diagnostic(st,oldI,dt)
 if min(t1.min(),t2.min(),ts.min())<-80 or max(t1.max(),t2.max(),ts.max())>60:raise RuntimeError('post-step temperature outside domain')
 assert max(abs(reconstruct(ts,ll,ii,CB)-HS)/np.maximum(abs(HS),1.))<=1e-12
 assert min(a[0].min(),a[1].min(),b[0].min(),b[1].min(),W.min())>=-1e-8
 return dict(max_saturation_excess_mm=float(max(0,np.max(a[1]-a[0]*sat(t1,p1)),np.max(b[1]-b[0]*sat(t2,p2)))),min_T=float(min(ts.min(),t1.min(),t2.min())),max_T=float(max(ts.max(),t1.max(),t2.max())),min_ps=float(ps.min()),max_ps=float(ps.max()))
def state_bytes(s):
 bio=io.BytesIO();np.savez(bio,**s);return bio.getvalue()
def load_bytes(b):
 x=np.load(io.BytesIO(b));return {k:x[k].item() if x[k].ndim==0 else x[k].copy() for k in x.files}
def replay_test():
 s=initialise();year=56*DAY
 for _ in range(24):step(s,3600,year,5,-3)
 b=state_bytes(s);q=load_bytes(b)
 for _ in range(24):step(s,3600,year,5,-3);step(q,3600,year,5,-3)
 assert all(np.array_equal(s[k],q[k]) for k in s)
 return dict(checkpoint_steps=24,replayed_steps=24,all_state_fields_bit_exact=True,checkpoint_sha256=hashlib.sha256(b).hexdigest(),phase_absolute_seconds=s['time'])
def run(name,days,dt,u1,u2,ocap=10000.,cold=False):
 st=initialise(ocap,cold);base=totals(st);year=days*DAY;K=int(round(year/dt));dt=year/K
 summary=[];maxsat=0.;maxwater=maxdry=maxenergy=0.;failure=None;initial=base.tolist();prev_ev=st['ev'].copy();prev_r=st['rain'].copy();prev_sw=0;prev_olr=0;daily=[]
 for k in range(K):
  # A possibly failed numerical step may have touched arrays. Restore last committed
  # state, including time and flux ledger, rather than count a partial step.
  committed={kk:(vv.copy() if isinstance(vv,np.ndarray) else vv) for kk,vv in st.items()}
  try:q=step(st,dt,year,u1,u2,ocap=ocap)
  except (RuntimeError,AssertionError) as e:
   st=committed;failure=dict(step=k,time_days=st['time']/DAY,reason=str(e) or 'positivity/CFL assertion',rolled_back=True);break
  maxsat=max(maxsat,q['max_saturation_excess_mm'])
  z=totals(st);res=z-base-np.array([0.,0.,st['SW']-st['OLR']]);maxdry=max(maxdry,abs(res[0])/base[0]);maxwater=max(maxwater,abs(res[1])/base[1]);maxenergy=max(maxenergy,abs(res[2])/max(abs(base[2]),1.))
  if (k+1)%int(DAY/dt)==0 or k+1==K:
   ts,li,ice=phase(st['W'],st['HS'],CB)
   daily.append(dict(day=st['time']/DAY, SST=float(ts[sea].mean()), landT=float(ts[land].mean()), iceSea=float(ice[sea].mean()), iceLand=float(ice[land].mean()), freezeSea=float(st['freeze'][sea].mean()), meltSea=float(st['melt'][sea].mean()), freezeLand=float(st['freeze'][land].mean()), meltLand=float(st['melt'][land].mean()), E=float(st['ev'].mean()), P=float(st['rain'].mean())))
  if (k+1)%max(1,K//4)==0 or k+1==K:
   ts,li,ice=phase(st['W'],st['HS'],CB);p1=temp(st['a'][2],st['a'][1],st['a'][0]);p2=temp(st['b'][2],st['b'][1],st['b'][0])
   summary.append(dict(name=name,end_physics_day=st['time']/DAY,calendar_day=st['time']/year*56,ev_mm_mean=float((st['ev']-prev_ev).mean()),P_mm_mean=float((st['rain']-prev_r).mean()),SST_C_mean=float(ts[sea].mean()),land_T_C_mean=float(ts[land].mean()),lower_T_C_mean=float(p1.mean()),upper_T_C_mean=float(p2.mean()),SW_J_m2_mean=float((st['SW']-prev_sw)/N),OLR_J_m2_mean=float((st['OLR']-prev_olr)/N),dry_relative_residual=maxdry,water_relative_residual=maxwater,energy_relative_residual=maxenergy,**q))
   prev_ev=st['ev'].copy();prev_r=st['rain'].copy();prev_sw=st['SW'];prev_olr=st['OLR']
   print(name,'day',round(st['time']/DAY,2),'SST',round(float(ts[sea].mean()),2),'P',round(float(st['rain'].mean()),2),flush=True)
 z=totals(st);res=z-base-np.array([0.,0.,st['SW']-st['OLR']]);ts,li,ice=phase(st['W'],st['HS'],CB)
 complete=failure is None and st['steps']==K
 gates=dict(dry=bool(maxdry<=1e-10),water=bool(maxwater<=1e-10),energy=bool(maxenergy<=1e-9),finite_saturation=bool(maxsat<=.001))
 result=dict(name=name,physics_days=days,dt_s=dt,steps=st['steps'],planned_steps=K,complete=complete,failure=failure,gates=gates,max_dry_relative=maxdry,max_water_relative=maxwater,max_energy_relative=maxenergy,max_saturation_excess_mm=maxsat,initial_totals=initial,final_totals=z.tolist(),final_residual=res.tolist(),total_E_mm=float(st['ev'].mean()),total_P_mm=float(st['rain'].mean()),final_SST_C=float(ts[sea].mean()),final_land_T_C=float(ts[land].mean()),final_surface_temperature_C=ts.tolist(),final_lower_T_C=temp(st['a'][2],st['a'][1],st['a'][0]).tolist(),final_upper_T_C=temp(st['b'][2],st['b'][1],st['b'][0]).tolist(),final_dry_mass_lower=st['a'][0].tolist(),final_water_vapor_lower=st['a'][1].tolist(),final_surface_water_mm=st['W'].tolist(),final_ice_mm=ice.tolist(),max_ice_mm=st['max_ice'].tolist(),gross_freeze_mm=st['freeze'].tolist(),gross_melt_mm=st['melt'].tolist(),ice_time_s=st['ice_time'].tolist(), daily=daily, radiation=dict(SW=st['SW'],OLR=st['OLR']))
 return result,summary
def main():
 tests=operator_tests();rep=replay_test();print('operators/replay',tests,rep,flush=True)
 results={};profiles=[]
 if '--resume' in sys.argv and (P/'coupled-results.json').exists():
  results=json.load(open(P/'coupled-results.json'))['cases']
  if (P/'coupled-seasonal.csv').exists():profiles=list(csv.DictReader(open(P/'coupled-seasonal.csv')))
 cases=[('56d_no_horizontal',56,3600,0,0,10000),('56d_MUSCL_3600',56,3600,5,-3,10000),('56d_MUSCL_1800',56,1800,5,-3,10000),('365d_MUSCL_3600',365,3600,5,-3,10000),('365d_MUSCL_1800',365,1800,5,-3,10000),('365d_holdout_reversed_6000',365,3600,-5,3,6000),('365d_holdout_cold_1000',365,3600,5,-3,1000,True)]
 for args in cases:
  if '--resume' in sys.argv and args[0] in results and results[args[0]]['complete']:continue
  r,p=run(*args);results[r['name']]=r;profiles=[q for q in profiles if q['name']!=r['name']]+p
  (P/'coupled-results.json').write_text(json.dumps(dict(freeze_sha256=hashlib.sha256(freeze.read_bytes()).hexdigest(),source_hashes={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [R140/'representative-columns.csv',R140/'fixed-temperature-boundary-requirement.csv',R139/'README.md',R139/'moist-dynamics.cpp']},operator_tests=tests,replay=rep,cases=results,scope='synthetic periodic coast ring; freshwater equilibrium phase and effective ice optical/heat resistance only; fixed winds, pressure diagnostic, no global climate'),indent=2,default=lambda o:o.item() if isinstance(o,np.generic) else str(o)))
  if profiles:
   with (P/'coupled-seasonal.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(profiles[0]));w.writeheader();w.writerows(profiles)
  print(r['name'],'complete',r['complete'],'failure',r['failure'],'E/P',r['total_E_mm'],r['total_P_mm'],flush=True)
if __name__=='__main__':main()
