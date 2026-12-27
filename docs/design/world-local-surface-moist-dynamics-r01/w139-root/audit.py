import csv, json, sys, numpy as np
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
P=Path("w139-root")
prefix="muscl-" if len(sys.argv)>1 and sys.argv[1]=="muscl" else ""
r=list(csv.DictReader((P/(prefix+"dynamics-summary.csv")).open()))
r=[{k:float(v) for k,v in x.items()} for x in r]
p=np.genfromtxt(P/(prefix+"dynamics-profile.csv"),delimiter=",",names=True)
checks=[]
def chk(name,actual,threshold,passed):checks.append(dict(name=name,actual=float(actual),threshold=threshold,status="PASS" if passed else "FAIL"))
for x in r:
 s=f"{int(x['scenario'])}/{int(x['n'])}/{x['cfl']}"
 for k,tol in [('dry_err',1e-7),('water_err',1e-7),('momentum_err',1e-6),('energy_err',1e-4)]:
  chk(s+'/'+k,x[k],f"<={tol}",x[k]<=tol)
 chk(s+'/RH',x['max_rh'],'<=1+1e-10',x['max_rh']<=1+1e-10)
 chk(s+'/water_nonnegative',x['min_water'],'>=0',x['min_water']>=0)
 chk(s+'/T_range',x['min_T'],'200–350K',x['min_T']>=200 and x['max_T']<=350)
 if x['scenario']==0:chk(s+'/constant',x['uniform_change'],'<=1e-8',x['uniform_change']<=1e-8)
 if x['scenario']==2:chk(s+'/rain',x['rain_kg_m2'],'>0',x['rain_kg_m2']>0)
 if x['scenario']==3:chk(s+'/rain_and_evap',min(x['rain_kg_m2'],x['evap_kg_m2']),'>0',min(x['rain_kg_m2'],x['evap_kg_m2'])>0)
for sc in [1,4]:
 a=[x for x in r if x['scenario']==sc and x['cfl']==.35]
 e=[x['analytic_L1'] for x in a]; chk(f'analytic_convergence_{sc}',e[-1]/e[0],'<1 and monotone',all(np.diff(e)<0))
for sc in [2,3]:
 a=[x for x in r if x['scenario']==sc and x['cfl']==.35]
 b=[x for x in r if x['scenario']==sc and x['cfl']==.175][0]
 val=[x['rain_kg_m2'] for x in a]; diff=abs(val[-1]-b['rain_kg_m2'])/abs(b['rain_kg_m2']);chk(f'time_convergence_{sc}',diff,'<=1%',diff<=.01)
 spac=abs(val[-1]-val[-2])/abs(val[-1]);chk(f'space_convergence_{sc}',spac,'<=5%',spac<=.05)
fig,ax=plt.subplots(2,2,figsize=(12,8),layout='constrained')
for n,c in [(64,'#b85539'),(128,'#b48c38'),(256,'#186d8a')]:
 a=p[(p['scenario']==3)&(p['n']==n)&(p['cfl']==.35)];x=a['x_m']/1000
 ax[0,0].plot(x,a['final_T'],label=f'{n} cells',color=c);ax[0,1].plot(x,a['velocity'],color=c)
 ax[1,0].plot(x,a['rain']*1000,color=c)
 ax[1,1].plot(x,a['vapor']*1000,color=c)
a=p[(p['scenario']==3)&(p['n']==256)&(p['cfl']==.35)]
ax[0,0].plot(a['x_m']/1000,a['initial_T'],ls='--',color='gray',label='initial');ax[0,0].legend()
for a,t,y in zip(ax.flat,['Air temperature','Pressure-driven velocity','Liquid/ice transferred to reservoir','Water vapor density'],['K','m/s','g/m³','g/m³']):
 a.set(title=t,xlabel='periodic coordinate (km)',ylabel=y);a.grid(alpha=.2)
fig.suptitle('WORLD139 · local 1D energy + moisture + pressure dynamics experiment\n60 s, initial moisture gradient + finite evaporation + cooling; NOT global climate',fontsize=14)
fig.savefig(P/(prefix+'WORLD139-local-moist-dynamics.png'),dpi=150)
out={'checks':checks,'counts':{v:sum(x['status']==v for x in checks) for v in ['PASS','FAIL']},'scenarios':r}
(P/(prefix+'audit.json')).write_text(json.dumps(out,indent=2))
print(out['counts'])
print([x for x in checks if x['status']=='FAIL'])
for x in r: print(int(x['scenario']),int(x['n']),x['cfl'],x['rain_kg_m2'],x['max_rh'],x['energy_err'],x['analytic_L1'])
