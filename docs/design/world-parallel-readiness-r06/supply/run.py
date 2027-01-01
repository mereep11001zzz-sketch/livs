"""Independent surface energy budget on aggregated R05 geographic forcing; diagnostic only."""
from pathlib import Path
import hashlib,json,csv,math
import numpy as np
D=Path(__file__).resolve().parent; R=D.parents[1]; P=R/'parallel-r03'; Q=R/'parallel-r04'; R2=R/'parallel-r02'; P5=R/'parallel-r05'
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def J(p):return json.loads(p.read_text())
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,x):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=x[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(x)
locks=[]
for root,paths in [(P5,['supply/run.py','supply/column-monthly.tsv','supply/source-lock.json','supply/SOURCE-TO-SUPPLY.json']),(Q,['supply/periodic-country-monthly.tsv']),(P,['supply/catchments.tsv','supply/geo-lock.json']),(R2,['supply/hub-intake-crosswalk.tsv'])]:
 manifest={r['path']:r for r in J(root/'PUBLICATION-MANIFEST.json')['files']}
 for n in paths:
  p=root/n; assert H(p)==manifest[n]['sha256'];locks.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
for r in J(P/'supply/geo-lock.json'):
 p=P/'supply'/r['file'];assert H(p)==r['sha256'];locks.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
dump('source-lock.json',locks)
LF=334000.;CI=2100.;CW=4180.;LV=2500000.;SIG=5.670374419e-8;CS=2e6;SEC=86400.
days=[31,28,31,30,31,30,31,31,30,31,30,31]
def state(E,m,dry=0.):
 if E<0:return E/max(1e-12,dry+CI*m),0.
 if E<LF*m:return 0.,E/LF
 return (E-LF*m)/max(1e-12,dry+CW*m),m
def ent(T,m,dry=0.):
 return (dry+CI*m)*T if T<0 else LF*m+(dry+CW*m)*T
def flux(T,air,SW,LW,alb,h,soil=None,k=0.):
 return (1-alb)*SW+.98*(LW-SIG*(T+273.15)**4)+h*(air-T)+(0 if soil is None else k*(soil-T))
def surface(E,m,dry,air,SW,LW,alb,h,dt,soil=None,k=0.):
 lo=ent(-150,m,dry);hi=ent(150,m,dry)
 def r(a):return a-E-dt*flux(state(a,m,dry)[0],air,SW,LW,alb,h,soil,k)
 if not r(lo)<=0<=r(hi):raise ValueError(('surface bracket',E,m,lo,hi,r(lo),r(hi)))
 for _ in range(48):
  mid=(lo+hi)/2
  if r(mid)>0:hi=mid
  else:lo=mid
 E1=(lo+hi)/2;Ts=state(E1,m,dry)[0];qg=0 if soil is None else dt*k*(soil-Ts)
 qa=dt*flux(Ts,air,SW,LW,alb,h)
 return E1,Ts,qg,qa
def step(s,air,p,et,sw,lw,dt,h=8.,snowalb=.75):
 snow,Es,soil,Eg=s;oldm=snow+soil;oldE=Es+Eg
 sf=p*np.clip((1-air)/2,0,1);rain=p-sf;hp=ent(min(air,0),sf) if sf>0 else 0.
 hr=rain*(LF+CW*max(air,0));snow+=sf;Es+=hp;soil+=rain;Eg+=hr
 melt=0.;qg=0.
 if snow>1e-10:
  ground=state(Eg,soil,CS)[0];k=.25/max(.02,snow/250.)
  Es,Ts,qg,qa=surface(Es,snow,0.,air,sw,lw,snowalb,h,dt,ground,k)
  Eg-=qg
  mt,liquid=state(Es,snow);melt=liquid
  adv=melt*(LF+CW*max(mt,0));snow-=melt;soil+=melt;Es-=adv;Eg+=adv
  if snow<1e-10:soil+=snow;Eg+=Es;snow=Es=0.
 else:
  Eg,Ts,qg,qa=surface(Eg,soil,CS,air,sw,lw,.25,h,dt)
 # ET is imposed candidate demand, bounded by available liquid and its sensible/latent energy.
 gt,liq=state(Eg,soil,CS)
 evap=min(liq,et,max(0,Eg)/(LF+LV+CW*max(gt,0)))
 evapE=evap*(LF+LV+CW*max(gt,0));soil-=evap;Eg-=evapE
 gt,liq=state(Eg,soil,CS);quick=min(liq,max(0.,soil-140.));soil-=quick
 qe=quick*(LF+CW*max(gt,0));Eg-=qe
 gt,liq=state(Eg,soil,CS);base=max(0,liq-60)*(1-math.exp(-.008*dt/SEC));soil-=base
 be=base*(LF+CW*max(gt,0));Eg-=be
 rv=quick+base
 return (snow,Es,soil,Eg),dict(p=p,evap=evap,runoff=rv,melt=melt,air_energy=qa,ground_exchange=qg,precip_energy=hp+hr,evap_energy=evapE,runoff_energy=qe+be,mass_res=snow+soil-oldm-p+evap+rv,energy_res=Es+Eg-oldE-hp-hr-qa+evapE+qe+be,surface_T=Ts)
# Analytic controls and matched sensitivity.
ctrl=[]
def check(name,value,tol):
 ctrl.append(dict(name=name,error=float(value),tolerance=tol,passed=bool(abs(value)<=tol)))
check('radiative equilibrium W/m2',flux(0,0,0,SIG*273.15**4,.75,8),1e-10)
e,ts,qg,qa=surface(0,10,0,0,LF/.25/3600,SIG*273.15**4,.75,0,3600)
check('analytic snow melt mm',state(e,10)[1]-1,1e-8)
check('snow plateau degC',ts,1e-8)
check('phase enthalpy addition J/m2',e-qa,1e-5)
e,ts,qg,qa=surface(ent(-10,10),10,0,-10,0,SIG*263.15**4,.75,8,3600)
check('cold snow equilibrium degC',ts+10,1e-8)
a=surface(0,10,0,0,100,SIG*273.15**4,.8,0,3600)[0]
b=surface(0,10,0,0,100,SIG*273.15**4,.5,0,3600)[0]
check('albedo response analytic J/m2',(b-a)-.3*100*3600,1e-5)
s,v=step((0,0,10,ent(10,10,CS)),10,0,100,100,300,3600)
check('dry evap finite mass residual',v['mass_res'],1e-10)
check('dry evap finite energy residual',v['energy_res'],1e-4)
check('dry evap water cap violation',max(0,v['evap']-10),0)
dump('controls.json',ctrl)
assert all(r['passed'] for r in ctrl)
g=np.load(P/'supply/sources/N08-geography-design-r02.npz');d=np.load(P/'supply/sources/revised-drainage-topology.npz');c=np.load(P/'supply/sources/BASE-monthly.npz')
land=g['land'].ravel();owner=g['territory'].ravel();nx=d['next'].ravel();N=len(land);area=4*math.pi*1250**2/N;W=3000
lid=np.flatnonzero(land);valid=lid[nx[lid]>=0];pred=valid[np.argsort(nx[valid],kind='stable')];off=np.r_[0,np.bincount(nx[valid],minlength=N).cumsum()]
def catch(i):
 seen={i};st=[i]
 while st:
  a=st.pop()
  for b in pred[off[a]:off[a+1]]:
   b=int(b)
   if b not in seen:seen.add(b);st.append(b)
 return seen
old={r['hub_id']:catch(int(r['intake_cell'])) for r in T(P/'supply/catchments.tsv')}
old6=set.union(*(s for k,s in old.items() if k not in ['N06-U03','N06-W105-C01']))
old03=set.union(*(catch(int(r['candidate_intake_cell'])) for r in T(R2/'supply/hub-intake-crosswalk.tsv') if r['country_id']=='N03' and r['candidate_intake_cell']!='MISSING'))
groups={'N06-U01':old['N06-U01'],'N06-U03':old['N06-U03'],'N06-SOUTH-30':{i for i in catch(1595345)-old6 if owner[i]==6},'N06-SOUTH-60':{i for i in catch(1616362)-old6 if owner[i]==6},'N03-LOCAL-UNION':{i for i in old03 if owner[i]==3}}
F=c['fields'].reshape(12,14,-1).astype(float);L=c['land'].ravel()
rows=[];forcing=[]
for name,s in groups.items():
 f=np.array(sorted(s));idx,w=np.unique((f//W//10)*300+(f%W//10),return_counts=True);assert np.all(L[idx]>0)
 avg=lambda z:np.sum(z*w,axis=-1)/len(f)
 temp=avg(F[:,1,idx]);pr=avg(F[:,4,idx]/L[idx]);et=avg(F[:,6,idx]/L[idx]);sn=avg(F[:,7,idx]/L[idx]);so=avg(F[:,8,idx]/L[idx])
 # Equal area latitude projection; geography array from R03. Use diagnostic latitude only.
 lat=float(np.mean(np.arcsin(np.clip(1-2*((f//W+.5)/(N/W)),-1,1)))) 
 def sw(day):
  dec=math.radians(-23.4)*math.cos(2*math.pi*(day-172)/365)
  w0=math.acos(max(-1,min(1,-math.tan(lat)*math.tan(dec))))
  return max(0,1361/math.pi*(w0*math.sin(lat)*math.sin(dec)+math.cos(lat)*math.cos(dec)*math.sin(w0)))*.6
 for m in range(12):forcing.append(dict(group=name,month=m+1,latitude_deg=math.degrees(lat),proxy_temperature_C=float(temp[m]),precip_mm=float(pr[m]),ET_demand_mm=float(et[m]),SWdown_Wm2=sw(sum(days[:m])+days[m]/2),LWdown_Wm2=.8*SIG*(temp[m]+273.15)**4,actual_forcing=False))
 for label,nsub,alb,trans in [('6h',4,.75,1),('3h',8,.75,1),('1.5h',16,.75,1),('lowalbedo',8,.5,1),('cloudier',8,.75,.7)]:
  st=(float(sn[0]),ent(min(0,float(temp[0])),float(sn[0])),float(so[0]),ent(float(temp[0]),float(so[0]),CS))
  for y in range(2):
   doy=0
   for m,nd in enumerate(days):
    initial=st[0]+st[2];Ei=st[1]+st[3];tot={};mr=er=0
    for j in range(nd*nsub):
     st,v=step(st,float(temp[m]),float(pr[m]/nd/nsub),float(et[m]/nd/nsub),sw(doy+(j+.5)/nsub)*trans,.8*SIG*(temp[m]+273.15)**4,SEC/nsub,snowalb=alb)
     for k,x in v.items():tot[k]=tot.get(k,0.)+x
     mr=max(mr,abs(v['mass_res']));er=max(er,abs(v['energy_res']))
    doy+=nd
    wr=st[0]+st[2]-initial-tot['p']+tot['evap']+tot['runoff'];ep=st[1]+st[3]-Ei-tot['precip_energy']-tot['air_energy']+tot['evap_energy']+tot['runoff_energy']
    rows.append(dict(group=name,scenario=label,year=y+1,month=m+1,opening_mm=initial,snow_mm=st[0],soil_mm=st[2],soil_liquid_mm=state(st[3],st[2],CS)[1],surface_T_mean_C=tot['surface_T']/(nd*nsub),**{k:tot[k] for k in ('p','evap','runoff','melt','air_energy','ground_exchange','precip_energy','evap_energy','runoff_energy')},diagnostic_runoff_m3=tot['runoff']*len(f)*area*1000,mass_residual_mm=wr,energy_residual_Jm2=ep,max_step_water_res=mr,max_step_energy_res=er,actual_supply=False))
write('column-monthly.tsv',rows);write('diagnostic-forcing.tsv',forcing)
conv=[];cap=[];iface=[]
for name in groups:
 a={lab:np.array([r['diagnostic_runoff_m3'] for r in rows if r['group']==name and r['scenario']==lab and r['year']==2]) for lab in ('6h','3h','1.5h','lowalbedo','cloudier')}
 den=max(1.,a['1.5h'].sum());d1=float(np.sum(abs(a['6h']-a['3h']))/den);d2=float(np.sum(abs(a['3h']-a['1.5h']))/den)
 conv.append(dict(group=name,L1_6h_3h=d1,L1_3h_1p5h=d2,threshold=.005,passes=d2<.005,observed_convergence=d2<d1,year2_reference_m3=float(a['1.5h'].sum()),lowalbedo_m3=float(a['lowalbedo'].sum()),cloudier_m3=float(a['cloudier'].sum())))
 for month,q in enumerate(a['1.5h'],1):
  iface.append(dict(source_id='R06-B:'+name,month=month,calendar='365-day',candidate_m3=float(q),actual_eligible_m3=0,qualified_source=False,missing_evidence=['actual atmospheric forcing','snow/soil endpoints','groundwater/subsurface','river routing','environmental flow','rights','treatment','delivery'],actual_supply=False))
 if name=='N03-LOCAL-UNION':
  need=sorted([r for r in T(Q/'supply/periodic-country-monthly.tsv') if r['country_id']=='N03' and r['source']=='prior_capture_model' and float(r['capture_fraction'])==1 and r['storage']=='strict'],key=lambda x:int(x['month']))
  dem=np.array([float(r['domestic_need_m3'])+float(r['farm_need_m3']) for r in need]);assert len(dem)==12
  for lab,qs in a.items():
   for capture in (.3,.75,1.):
    net=dem-qs*capture;gap=max(0,float(net.sum()));cyc=None if gap>1e-3 else max(0,max(float(sum(np.r_[net,net][i:i+j])) for i in range(12) for j in range(1,13)))
    cap.append(dict(scenario=lab,capture_fraction=capture,annual_inflow_m3=float((qs*capture).sum()),annual_demand_m3=float(dem.sum()),annual_shortage_lower_m3=gap,min_cyclic_capacity_m3=cyc,actual_eligible_m3=0,actual_supply=False))
dump('TIMESTEP-CONTROLS.json',conv);write('N03-capacity-sensitivity.tsv',cap);dump('SOURCE-TO-SUPPLY.json',iface)
summary=dict(track='B',status='diagnostic only; no source qualification',prior='b62db96d7dc31963cdf2af8c50c0469c21696ab7',months=len(rows),groups=len(groups),controls_passed=sum(r['passed'] for r in ctrl),controls=len(ctrl),timestep_agreement=sum(r['passes'] for r in conv),timestep_total=len(conv),max_water_balance_mm=max(abs(r['mass_residual_mm']) for r in rows),max_energy_balance_Jm2=max(abs(r['energy_residual_Jm2']) for r in rows),source_packets=len(iface),qualified_sources=0,actual_eligible_m3=0,production_authorization=False,F06_qualified=False)
dump('TRACK-SUMMARY.json',summary);print(json.dumps(summary,indent=2))
