"""R08-B diagnostic surface-energy and seasonal storage; no qualified source."""
from pathlib import Path
import csv,json,hashlib,math,sys,os
import numpy as np
D=Path(__file__).resolve().parent; ROOT=D.parents[1]; P=ROOT/'parallel-r07/supply'; G=ROOT/'parallel-r03/supply'; AC=ROOT/'oss-acquisition-r01'
if os.environ.get('R08_OUTPUT'): D=Path(os.environ['R08_OUTPUT']); D.mkdir(parents=True,exist_ok=True)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def J(p):return json.loads(p.read_text())
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,obj):(D/n).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
lock=[]
for path in ('run.py','monthly.tsv','annual.tsv','cell-forcing.tsv','seasonal-diagnostics.json','source-lock.json'):
 p=P/path; expected=next(x['sha256'] for x in J(P/'TRACK-MANIFEST.json')['files'] if x['path']==path);assert H(p)==expected;lock.append(dict(path=str(p.relative_to(ROOT)),sha256=H(p),bytes=p.stat().st_size))
for x in J(P/'source-lock.json'):
 p=ROOT/x['path']; assert H(p)==x['sha256'];lock.append(x)
for path in ('evidence/WATERSHED-PROBE.json','evidence/CPU-PACKAGE-PROBE.json','metadata/mdbartos__pysheds.json'):
 p=AC/path;lock.append(dict(path=str(p.relative_to(ROOT)),sha256=H(p),bytes=p.stat().st_size))
dump('source-lock.json',lock)
src=(P/'run.py').read_text();exec(src[src.index('LF='):src.index('# Independent published numerical example')])
old_step=step; old_sat=sat
# Below-zero water saturation over ice; above-zero over liquid, both candidates (constant latent heat).
def sat_water(T):
 return 611.2*np.exp(np.where(T<0,LS,LV)/461.5*(1/273.15-1/np.maximum(150,T+273.15)))
def coupled(st,air,p,et,sw,lw,dt,rh):
 snow,Es,soil,Eg=[v.copy() for v in st];oldm=snow+soil;oldE=Es+Eg
 sf=p*np.clip((1-air)/2,0,1); rain=p-sf
 hp=CI*sf*np.minimum(air,0);hr=rain*(LF+CW*np.maximum(air,0))
 snow+=sf;Es+=hp;soil+=rain;Eg+=hr
 iss=snow>1e-10;ground=state(Eg,soil,CS)[0];k=np.where(iss,.25/np.maximum(.02,snow/250),0.)
 m=np.where(iss,snow,soil);dry=np.where(iss,0.,CS);E=np.where(iss,Es,Eg);alb=np.where(iss,.75,.25)
 airsat=rh*sat_water(air)
 def vapor(t):
  v=dt*8/1005*.622/101325*np.maximum(0,sat_water(t)-airsat)
  return np.where(iss,np.minimum(snow,v),0.)
 def flux(t):return (1-alb)*sw+.98*(lw-SIG*(t+273.15)**4)+8*(air-t)+k*(ground-t)
 f0=E+dt*flux(0)-LS*vapor(0)
 # Snow sublimation is solved jointly with cold energy, not a post-step temperature loss.
 # Once melt begins, surface temperature stays at the phase plateau; vapor uses total snow mass as a provisional upper bound.
 cold=f0<0;mass=m; C=np.maximum(1e-8,dry+np.where(cold,CI,CW)*mass);base=np.where(cold,0,LF*mass)
 phase=(f0>=0)&(f0<=LF*mass); temp=np.where(phase|(iss&~cold),0,np.clip((f0-base)/(C+dt*(8+k+4*.98*SIG*273.15**3)),-120,100))
 fixed=phase|(iss&~cold)
 for _ in range(7):
  v=vapor(temp); sc=sat_water(temp)
  deriv=np.where((sc>airsat)&(v<snow)&iss,dt*8/1005*.622/101325*sc*LS/(461.5*np.maximum(150,temp+273.15)**2),0.)
  resid=base+C*temp-E-dt*flux(temp)+LS*v
  temp=np.where(fixed,0,np.clip(temp-resid/(C+dt*(8+k+4*.98*SIG*(temp+273.15)**3)+LS*deriv),-120,100))
 sub=vapor(temp)
 # Melt/vapor competition on the phase plateau remains approximate: cap vapor by total initial snow mass.
 # No humidity-derived mass for a liquid-only soil surface.
 subE=sub*(LS+CI*temp);qg=dt*k*(ground-temp);qa=dt*flux(temp)-qg
 enew=E+dt*flux(temp)
 snow-=sub
 Es=np.where(iss,enew-subE,Es);Eg=np.where(iss,Eg-qg,enew)
 mt,melt=state(Es,snow);adv=melt*(LF+CW*np.maximum(mt,0))
 snow-=melt;soil+=melt;Es-=adv;Eg+=adv
 gone=snow<1e-10;soil+=np.where(gone,snow,0);Eg+=np.where(gone,Es,0);snow=np.where(gone,0,snow);Es=np.where(gone,0,Es)
 gt,liq=state(Eg,soil,CS);evap=np.minimum(np.minimum(liq,et),np.maximum(0,Eg)/(LF+LV+CW*np.maximum(gt,0)))
 evapE=evap*(LF+LV+CW*np.maximum(gt,0));soil-=evap;Eg-=evapE
 gt,liq=state(Eg,soil,CS);quick=np.minimum(liq,np.maximum(0.,soil-140));soil-=quick;qe=quick*(LF+CW*np.maximum(gt,0));Eg-=qe
 gt,liq=state(Eg,soil,CS);baseflow=np.maximum(0,liq-60)*(1-np.exp(-.008*dt/SEC));soil-=baseflow;be=baseflow*(LF+CW*np.maximum(gt,0));Eg-=be
 runoff=quick+baseflow
 # Cold equation residual, only while cold ice remains. Any clipping bound is visible, not silently corrected.
 residual=np.where(iss&cold&~gone,abs(CI*m*temp-E-dt*flux(temp)+LS*sub),0)
 return (snow,Es,soil,Eg),dict(P=p,evap=evap,sublimation=sub,runoff=runoff,melt=melt,energy=qa,precip_energy=hp+hr,evap_energy=evapE,subenergy=subE,runoff_energy=qe+be,water_res=snow+soil-oldm-p+evap+sub+runoff,energy_res=Es+Eg-oldE-hp-hr-qa+evapE+subE+qe+be,surface_T=temp,cold_res=residual)
# Source values exactly as R07. All grid cells retained, not area-averaged.
c=np.load(G/'sources/BASE-monthly.npz'); F=c['fields'].reshape(12,14,-1).astype(float);L=c['land'].ravel()
rows=T(P/'cell-forcing.tsv'); groups=list(dict.fromkeys(r['group'] for r in rows))
gids=[];idx=[];w=[];lat=[]
for name in groups:
 for r in rows:
  if r['group']==name and r['month']=='1': gids.append(name);idx.append(int(r['coarse_id']));w.append(int(r['fine_count']));lat.append(float(r['latitude_deg']))
idx=np.array(idx);w=np.array(w);lat=np.radians(lat);gids=np.array(gids)
raw=[F[:,1,idx],F[:,4,idx]/L[idx],F[:,6,idx]/L[idx],F[:,7,idx]/L[idx],F[:,8,idx]/L[idx]]
# Independent manufactured benchmark: warm + cold seasonal regions at the same geographic latitudes.
# Not an estimate, correction or fit of fictional weather. Same precip + ET to isolate thermal forcing.
phase=-np.cos(2*np.pi*(np.cumsum(days)-days/2-172)/365)
mean=15-30*np.abs(np.sin(lat)); amp=10+10*np.abs(np.sin(lat))
synt_air=mean[None,:]+phase[:,None]*np.sign(lat)[None,:]*amp[None,:]
cases=[('R07-exact-3h',8,2,old_step,False),('coupled-3h',8,10,coupled,False),('coupled-1.5h',16,2,coupled,False),('synthetic-3h',8,4,coupled,True)]
# In substep diagnostic, bound phase changes physically rather than reinitialize each year.
area=4*math.pi*1250**2/(1500*3000)
monthly=[];annual=[];cm=[]
for label,nsub,years,fn,syn in cases:
 air,pr,et,sn,so=raw
 if syn: air=synt_air
 st=(sn[0].copy(),CI*sn[0]*np.minimum(0,air[0]),so[0].copy(),ent(air[0],so[0],CS))
 for y in range(years):
  print(label,y+1,flush=True);year_m=st[0]+st[2];year_e=st[1]+st[3];yearstart=len(monthly);doy=0
  for m,nd in enumerate(days):
   start=st[0]+st[2];E0=st[1]+st[3];tot={};maxw=maxe=maxroot=0.
   for dd in range(nd):
    sw=.6*solar(lat,dec(doy+dd+.5))
    for j in range(nsub):
     st,v=fn(st,air[m],pr[m]/nd/nsub,et[m]/nd/nsub,sw,.8*SIG*(air[m]+273.15)**4,SEC/nsub,.65)
     for key,x in v.items():tot[key]=tot.get(key,0.)+x
     maxw=max(maxw,float(np.abs(v['water_res']).max())); maxe=max(maxe,float(np.abs(v['energy_res']).max())); maxroot=max(maxroot,float(np.max(v.get('cold_res',0.))))
   doy+=nd
   for g in groups:
    sel=gids==g; wt=w[sel]/w[sel].sum();agg=lambda x:float(x[sel]@wt)
    total=agg(tot['runoff'])*w[sel].sum()*area*1000
    monthly.append(dict(case=label,year=y+1,month=m+1,group=g,runoff_mm=agg(tot['runoff']),runoff_m3=total,snow_mm=agg(st[0]),soil_mm=agg(st[2]),surface_T_mean_C=agg(tot['surface_T'])/(nd*nsub),sublimation_mm=agg(tot['sublimation']),max_step_water_mm=maxw,max_step_energy_Jm2=maxe,max_cold_nonlinear_res_Jm2=maxroot,monthly_water_mm=agg(st[0]+st[2]-start-tot['P']+tot['evap']+tot['sublimation']+tot['runoff']),monthly_energy_Jm2=agg(st[1]+st[3]-E0-tot['energy']-tot['precip_energy']+tot['evap_energy']+tot['subenergy']+tot['runoff_energy']),actual_eligible_m3=0))
   if (label=='coupled-3h' and y==years-1) or (label=='synthetic-3h' and y==years-1):
    for k in range(len(idx)):cm.append(dict(case=label,year=y+1,month=m+1,group=str(gids[k]),coarse_id=int(idx[k]),fine_count=int(w[k]),runoff_mm=float(tot['runoff'][k]),rain_snow_input_mm=float(tot['P'][k]),surface_T_mean_C=float(tot['surface_T'][k]/(nd*nsub)),actual_eligible_m3=0))
  rr=monthly[yearstart:]
  for g in groups:
   sel=gids==g;wt=w[sel]/w[sel].sum();delta=(st[0]+st[2]-year_m)[sel];de=(st[1]+st[3]-year_e)[sel]
   annual.append(dict(case=label,year=y+1,group=g,annual_runoff_m3=sum(r['runoff_m3'] for r in rr if r['group']==g),storage_drift_mm=float(delta@wt),max_cell_storage_drift_mm=float(abs(delta).max()),max_cell_enthalpy_drift_Jm2=float(abs(de).max()),periodic=bool(abs(delta).max()<.1 and abs(de).max()<1e5),snow_max_mm=float(st[0][sel].max()),actual_eligible_m3=0))
 # checkpoint at completion of each case so interrupted work remains inspectable.
 write('monthly.tsv',monthly);write('annual.tsv',annual)
 if cm:write('cell-runoff.tsv',cm)
# Input audit including extremes and temperature provenance, not a claim about climate.
audit=[]
for g in groups:
 sel=gids==g
 audit.append(dict(group=g,raw_air_min_C=float(raw[0][:,sel].min()),raw_air_max_C=float(raw[0][:,sel].max()),synthetic_air_min_C=float(synt_air[:,sel].min()),synthetic_air_max_C=float(synt_air[:,sel].max()),source='BASE monthly temperature proxy; synthetic analytical seasonal contrast only',actual_forcing=False))
dump('FORCING-AUDIT.json',audit)
