"""R07 cell-resolved diagnostic surface model, not qualified source."""
from pathlib import Path
import csv,hashlib,json,math
import numpy as np
D=Path(__file__).resolve().parent; R=D.parents[1]; P=R/'parallel-r03'; Q=R/'parallel-r04'; R2=R/'parallel-r02'; P6=R/'parallel-r06'
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def J(p):return json.loads(p.read_text())
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,x):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=x[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(x)
locks=[]
for root,paths in [(P6,['supply/run.py','supply/column-monthly.tsv','supply/SOURCE-TO-SUPPLY.json','supply/N03-capacity-sensitivity.tsv']),(Q,['supply/periodic-country-monthly.tsv']),(P,['supply/catchments.tsv','supply/geo-lock.json']),(R2,['supply/hub-intake-crosswalk.tsv'])]:
 manifest={r['path']:r for r in J(root/'PUBLICATION-MANIFEST.json')['files']}
 for n in paths:
  p=root/n;assert H(p)==manifest[n]['sha256'];locks.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
for r in J(P/'supply/geo-lock.json'):
 p=P/'supply'/r['file'];assert H(p)==r['sha256'];locks.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
dump('source-lock.json',locks)
LF=334000.;CI=2100.;CW=4180.;LV=2500000.;LS=LV+LF;SIG=5.670374419e-8;CS=2e6;SEC=86400.
days=np.array([31,28,31,30,31,30,31,31,30,31,30,31])
def state(E,m,dry=0.):
 return np.where(E<0,E/np.maximum(1e-8,dry+CI*m),np.maximum(0,E-LF*m)/np.maximum(1e-8,dry+CW*m)),np.clip(E/LF,0,m)
def ent(T,m,dry=0.):return np.where(T<0,(dry+CI*m)*T,LF*m+(dry+CW*m)*T)
def solar(lat,dec,S=1361.):
 w=np.arccos(np.clip(-np.tan(lat)*np.tan(dec),-1,1));return np.maximum(0,S/np.pi*(w*np.sin(lat)*np.sin(dec)+np.cos(lat)*np.cos(dec)*np.sin(w)))
def dec(d):return -np.radians(23.4)*np.cos(2*np.pi*(d-172)/365)
def sat(T): # simple Clausius-Clapeyron over ice, constant L; candidate
 return 611.2*np.exp(LS/461.5*(1/273.15-1/np.maximum(150,T+273.15)))
def step(st,air,p,et,sw,lw,dt,rh):
 snow,Es,soil,Eg=[v.copy() for v in st];oldm=snow+soil;oldE=Es+Eg
 sf=p*np.clip((1-air)/2,0,1);rain=p-sf;hp=CI*sf*np.minimum(air,0);hr=rain*(LF+CW*np.maximum(air,0))
 snow+=sf;Es+=hp;soil+=rain;Eg+=hr
 iss=snow>1e-10;ground=state(Eg,soil,CS)[0];k=np.where(iss,.25/np.maximum(.02,snow/250),0.)
 mass=np.where(iss,snow,soil);dry=np.where(iss,0.,CS);E=np.where(iss,Es,Eg);alb=np.where(iss,.75,.25)
 # Implicit solve T with exact latent plateau; Newton derivative monotone.
 f0=(1-alb)*sw+.98*(lw-SIG*273.15**4)+8*air+k*ground
 trial=E+dt*f0;phase=(trial>=0)&(trial<=LF*mass);cold=trial<0
 C=np.maximum(1e-8,dry+np.where(cold,CI,CW)*mass);base=np.where(cold,0,LF*mass)
 temp=np.where(phase,0,np.clip((trial-base)/(C+dt*(8+k+4*.98*SIG*273.15**3)),-120,100))
 for _ in range(5):
  f=(1-alb)*sw+.98*(lw-SIG*(temp+273.15)**4)+8*(air-temp)+k*(ground-temp)
  temp=np.where(phase,0,temp-(base+C*temp-E-dt*f)/(C+dt*(8+k+4*.98*SIG*(temp+273.15)**3)))
 flux=(1-alb)*sw+.98*(lw-SIG*(temp+273.15)**4)+8*(air-temp)+k*(ground-temp)
 Enew=E+dt*flux;qg=dt*k*(ground-temp);qa=dt*flux-qg
 Es=np.where(iss,Enew,Es);Eg=np.where(iss,Eg-qg,Enew)
 mt,melt=state(Es,snow);adv=melt*(LF+CW*np.maximum(mt,0));snow-=melt;soil+=melt;Es-=adv;Eg+=adv
 # Vapor deficit only over remaining ice; RH not supplied and must remain sensitivity.
 Ts=state(Es,snow)[0];dqs=.622*(sat(Ts)-rh*sat(air))/101325.
 demand=dt*8/1005.*np.maximum(dqs,0) if rh>=0 else np.zeros_like(dqs)
 # Explicit split limits available ice and energy to model bracket −120C; count cap.
 cap=np.maximum(0,Es+120*CI*snow)/np.maximum(1,LS+CI*(Ts+120))
 sublim=np.where(snow>1e-10,np.minimum(np.minimum(snow,demand),cap),0)
 subenergy=sublim*(LS+CI*Ts);Es-=subenergy;snow-=sublim
 # Preserve all residual energy when snow disappears.
 gone=snow<1e-10;soil+=np.where(gone,snow,0);Eg+=np.where(gone,Es,0);snow=np.where(gone,0,snow);Es=np.where(gone,0,Es)
 gt,liq=state(Eg,soil,CS);evap=np.minimum(np.minimum(liq,et),np.maximum(0,Eg)/(LF+LV+CW*np.maximum(gt,0)))
 evapE=evap*(LF+LV+CW*np.maximum(gt,0));soil-=evap;Eg-=evapE
 gt,liq=state(Eg,soil,CS);quick=np.minimum(liq,np.maximum(0.,soil-140));soil-=quick;qe=quick*(LF+CW*np.maximum(gt,0));Eg-=qe
 gt,liq=state(Eg,soil,CS);base=np.maximum(0,liq-60)*(1-np.exp(-.008*dt/SEC));soil-=base;be=base*(LF+CW*np.maximum(gt,0));Eg-=be
 runoff=quick+base
 return (snow,Es,soil,Eg),dict(P=p,evap=evap,sublimation=sublim,runoff=runoff,melt=melt,energy=qa,precip_energy=hp+hr,evap_energy=evapE,subenergy=subenergy,runoff_energy=qe+be,water_res=snow+soil-oldm-p+evap+sublim+runoff,energy_res=Es+Eg-oldE-hp-hr-qa+evapE+subenergy+qe+be,surface_T=temp,subcap=np.where((snow>1e-10)&(demand>cap+1e-10),1.,0.))
# Independent published numerical example: FAO56 chapter 3 Example 8 Earth geometry, not LIVS weather.
j=246.;lat=np.radians(-20.);earthdec=.409*np.sin(2*np.pi*j/365-1.39);dr=1+.033*np.cos(2*np.pi*j/365)
faoval=float(solar(lat,earthdec,S=.082*1e6/60*dr)*SEC/1e6)
theta=np.linspace(-np.pi,np.pi,100001);integral=float(np.trapezoid(np.maximum(0,1361*(np.sin(lat)*np.sin(earthdec)+np.cos(lat)*np.cos(earthdec)*np.cos(theta))),theta)/(2*np.pi))
checks=[dict(name='FAO56 Example8 (published rounded 32.2 MJ m-2 d-1)',value=faoval,reference=32.2,error=faoval-32.2,tolerance=.1,passed=abs(faoval-32.2)<.1),dict(name='independent daylight numerical quadrature',value=integral,reference=float(solar(lat,earthdec)),error=integral-float(solar(lat,earthdec)),tolerance=1e-5,passed=abs(integral-float(solar(lat,earthdec)))<1e-5)]
dump('REFERENCE-CHECKS.json',checks);assert all(x['passed'] for x in checks)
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
rows=[];annual=[];forcing=[];cases=[('cell-6h',4,.65,True,5),('cell-3h',8,.65,True,5),('mean-3h',8,.65,False,5),('humid-3h',8,.85,True,5),('cell-1.5h',16,.65,True,2),('no-sub-3h',8,-1,True,2)]
for name,s in groups.items():
 f=np.array(sorted(s));idx,w=np.unique((f//W//10)*300+(f%W//10),return_counts=True);assert np.all(L[idx]>0)
 weight=w/w.sum();la=np.arcsin(np.clip(1-2*((idx//300+.5)/150),-1,1))
 raw=[F[:,1,idx],F[:,4,idx]/L[idx],F[:,6,idx]/L[idx],F[:,7,idx]/L[idx],F[:,8,idx]/L[idx]]
 for m in range(12):
  for k,i in enumerate(idx):forcing.append(dict(group=name,month=m+1,coarse_id=int(i),fine_count=int(w[k]),latitude_deg=float(np.degrees(la[k])),air_proxy_C=float(raw[0][m,k]),P_mm=float(raw[1][m,k]),ET_mm=float(raw[2][m,k]),RH_source='scenario only',actual_forcing=False))
 for label,nsub,rh,is_cell,years in cases:
  vals=raw if is_cell else [v@weight[:,None] for v in raw];wt=weight if is_cell else np.ones(1);lat=la if is_cell else np.array([la@weight])
  air,pr,et,sn,so=vals;st=(sn[0].copy(),CI*sn[0]*np.minimum(0,air[0]),so[0].copy(),ent(air[0],so[0],CS))
  print(name,label,len(wt),flush=True)
  for y in range(years):
   initial=st[0]+st[2];snow0=st[0].copy();energy0=st[1]+st[3];r0=len(rows);doy=0
   for m,nd in enumerate(days):
    start=st[0]+st[2];E0=st[1]+st[3];tot={};mr=er=0.
    # preserve daily solar irradiation despite substep count; monthly atmosphere is proxy.
    for day in range(nd):
     sw=.6*solar(lat,dec(doy+day+.5))
     for jsub in range(nsub):
      st,v=step(st,air[m],pr[m]/nd/nsub,et[m]/nd/nsub,sw,.8*SIG*(air[m]+273.15)**4,SEC/nsub,rh)
      for k,x in v.items():tot[k]=tot.get(k,0.)+x
      mr=max(mr,float(np.max(np.abs(v['water_res']))));er=max(er,float(np.max(np.abs(v['energy_res']))))
    doy+=nd
    agg=lambda x:float(x@wt)
    rows.append(dict(group=name,case=label,year=y+1,month=m+1,cell_count=len(wt),P_mm=agg(tot['P']),evap_mm=agg(tot['evap']),sublimation_mm=agg(tot['sublimation']),runoff_mm=agg(tot['runoff']),runoff_m3=agg(tot['runoff'])*len(f)*area*1000,snow_mm=agg(st[0]),soil_mm=agg(st[2]),snow_max_mm=float(st[0].max()),surface_T_mean_C=agg(tot['surface_T'])/(nd*nsub),subcap_cell_steps=float(tot['subcap'].sum()),max_step_water_res_mm=mr,max_step_energy_res_Jm2=er,monthly_water_res_mm=agg(st[0]+st[2]-start-tot['P']+tot['evap']+tot['sublimation']+tot['runoff']),monthly_energy_res_Jm2=agg(st[1]+st[3]-E0-tot['energy']-tot['precip_energy']+tot['evap_energy']+tot['subenergy']+tot['runoff_energy']),actual_eligible_m3=0))
   rr=rows[r0:];annual.append(dict(group=name,case=label,year=y+1,annual_runoff_m3=sum(r['runoff_m3'] for r in rr),storage_drift_mm=agg(st[0]+st[2]-initial),snow_drift_mm=agg(st[0]-snow0),max_cell_storage_drift_mm=float(np.max(np.abs(st[0]+st[2]-initial))),energy_drift_Jm2=agg(st[1]+st[3]-energy0),sublimation_mm=sum(r['sublimation_mm'] for r in rr),periodic=bool(np.max(np.abs(st[0]+st[2]-initial))<.1 and np.max(np.abs(st[1]+st[3]-energy0))<1e5),actual_eligible_m3=0))
write('monthly.tsv',rows);write('annual.tsv',annual);write('cell-forcing.tsv',forcing)
