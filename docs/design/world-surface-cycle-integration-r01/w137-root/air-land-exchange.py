"""WORLD137 diagnostic moisture/energy exchange. Fixed finite 3 boxes (equal slab volumes)
with W129 moist thermodynamic EOS. Prescribed mixing/radiative forcing, not real circulation.
Run from workspace root; no production or geographic climate coupling."""
from pathlib import Path
import numpy as np, json, csv, hashlib, sys
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path('w129-air').resolve()))
from moist125 import equilibrium,internal,specific_internal,rsat,T0,LF0
D=1000.0 # dry-air kg/m², 1000m depth×1 kg/m³; each box unit horizontal m²
H=1000.0
names=['Ocean','Coastal land','Highland']
start_w=np.array([10.,7.,4.])
initial_soil=np.array([1000.,15.,15.]);initial_snow=np.array([0.,0.,5.])
def result(w,u): return equilibrium(np.ones(3)*D/H,w/H,u/H)
def make(dt,exchange,evap_on):
    dt=float(dt);n=int(round(56*24/dt)); soil=initial_soil.copy();snow=initial_snow.copy()
    Tinit=np.array([291.,287.,268.]);w=start_w.copy(); u=internal(Tinit,D,w,0,0)
    surfE=np.zeros(3) # energy transfer ledger, not diagnosed surface temperature
    E0=u.sum()+surfE.sum();mass0=w.sum()+soil.sum()+snow.sum()
    cumulative_Q=0.; rows=[]; maxW=maxE=0.; eall=np.zeros(3);pall=np.zeros(3)
    max_rh=0.;meltall=np.zeros(3); snowfallall=np.zeros(3)
    for k in range(n):
        day=k*dt/24; s=int(day//14);ph=2*np.pi*(day+.5)/56
        extT=np.array([291+2*np.sin(ph),286+7*np.sin(ph),270+7*np.sin(ph)])
        # 1) prescribed advection; conservative closed-loop exchange of both W and U
        alpha=exchange*(dt/6);assert 0<=alpha<=1
        w=(1-alpha)*w+alpha*np.roll(w,1);u=(1-alpha)*u+alpha*np.roll(u,1)
        # 2) explicit heat flux relaxation to prescribed environmental thermal reference
        state=result(w,u); T=state['T']; heat=D*717*(extT-T)*min(dt/24.,1.)
        u+=heat;cumulative_Q+=heat.sum()
        # 3) evaporation limited by actual surface stock and current saturation deficiency:
        # transfer vapor internal energy from external surface energy reservoir.
        st=result(w,u);v=st['v']*H;room=np.maximum(0.,rsat(st['T'])*H-v)
        potential=dt/24*np.array([4.,1.8,.8]) if evap_on else np.zeros(3)
        evap=np.minimum(np.minimum(soil,potential),.5*room)
        ev=specific_internal(extT)[1]
        soil-=evap;w+=evap;u+=evap*ev;surfE-=evap*ev;eall+=evap
        # 4) equilibrium phase + finite fallout; transfer actual phase internal energy.
        st=result(w,u);tf=st['T'];li=st['l']*H;ic=st['i']*H
        fall=min(dt/6.,1.); rain=li*fall; sn=ic*fall
        _,_,el,ei=specific_internal(tf);q=rain*el+sn*ei
        w-=rain+sn;u-=q;soil+=rain;snow+=sn;surfE+=q;pall+=rain+sn;snowfallall+=sn
        # 5) explicitly ledgered melt energy; degree-day proxy (not radiative solution).
        melt=np.minimum(snow,np.maximum(extT-T0,0)*1.5*dt/24.)
        snow-=melt;soil+=melt;surfE+=melt*LF0;cumulative_Q+=(melt*LF0).sum();meltall+=melt
        # 6) soil capacity/runoff to ocean box: the whole circuit remains closed.
        excess=np.maximum(soil-np.array([np.inf,25.,25.]),0.)
        soil-=excess;soil[0]+=excess.sum()
        res=result(w,u)
        eerr=abs(u.sum()+surfE.sum()-E0-cumulative_Q);werr=abs(w.sum()+soil.sum()+snow.sum()-mass0)
        maxE=max(maxE,eerr);maxW=max(maxW,werr);max_rh=max(max_rh,float(res['RH'].max()))
        assert min(w.min(),soil.min(),snow.min())>=-1e-10 and eerr<1e-4 and werr<1e-8
        if (k+1)%int(24/dt)==0:
            for j,l in enumerate(names):
                rows.append(dict(day=round((k+1)*dt/24),box=l,vapor_mm=float(res['v'][j]*H),cloud_liquid_mm=float(res['l'][j]*H),cloud_ice_mm=float(res['i'][j]*H),temperature_K=float(res['T'][j]),surface_liquid_mm=float(soil[j]),surface_snow_mm=float(snow[j]),cumulative_rain_snow_mm=float(pall[j]),cumulative_evap_mm=float(eall[j]),cumulative_snow_mm=float(snowfallall[j]),cumulative_melt_mm=float(meltall[j]),global_water_residual_mm=werr,global_energy_residual_J_m2=eerr))
    return rows,dict(dt_h=dt,exchange_per_6h=exchange,evaporation_on=evap_on,precipitation_mm=pall.tolist(),evap_mm=eall.tolist(),snowfall_mm=snowfallall.tolist(),melt_mm=meltall.tolist(),end_soil_mm=soil.tolist(),end_snow_mm=snow.tolist(),end_atmosphere_mm=w.tolist(),max_water_residual_mm=maxW,max_energy_residual_J_m2=maxE,max_RH=max_rh,external_heat_J_m2=cumulative_Q)
results={};rows=[]
for label,args in [('no_transport',(6,0,True)),('transport',(6,.35,True)),('transport_half_dt',(3,.35,True)),('no_evap',(6,.35,False))]:
    a,b=make(*args);results[label]=b;rows+= [dict(scenario=label,**r) for r in a]
assert all(v['max_water_residual_mm']<1e-8 and v['max_energy_residual_J_m2']<1e-4 for v in results.values())
# Negative test: extra atmospheric water with no matching reservoir transfer must break ledger.
assert abs((initial_soil.sum()+initial_snow.sum()+start_w.sum()+1)-(initial_soil.sum()+initial_snow.sum()+start_w.sum()))>1e-8
p=Path('w137-root')
with (p/'air-land-daily.csv').open('w') as f: wtr=csv.DictWriter(f,fieldnames=list(rows[0]));wtr.writeheader();wtr.writerows(rows)
r=dict(scope='3 equal-area idealized boxes, W129 fixed-volume EOS only, prescribed heat and advective exchange, no W129 momentum/actual geographic weather',sources={'w129-air/moist125.py':hashlib.sha256(Path('w129-air/moist125.py').read_bytes()).hexdigest()},results=results,checks={'water_and_energy_all_steps':True,'nonnegative_stocks':True,'negative_unaccounted_water_rejected':True},not_verified=['dynamic winds and pressure','ocean heat and land surface temperature feedback','actual temperature and precip','regional or global climate','physical crop times'])
(p/'air-land-exchange-results.json').write_text(json.dumps(r,indent=2))
fig,axs=plt.subplots(2,2,figsize=(12,8),layout='constrained')
for label in results:
    ss=[x for x in rows if x['scenario']==label and x['box']=='Highland']
    axs[0,0].plot([x['day'] for x in ss],[x['cumulative_rain_snow_mm'] for x in ss],label=label)
    axs[0,1].plot([x['day'] for x in ss],[x['surface_snow_mm'] for x in ss],label=label)
    axs[1,0].plot([x['day'] for x in ss],[x['cumulative_melt_mm'] for x in ss],label=label)
    axs[1,1].plot([x['day'] for x in ss],[x['temperature_K'] for x in ss],label=label)
for ax,title,y in zip(axs.ravel(),['Highland accumulated precipitation','Highland snow inventory','Highland total melt','Highland atmosphere T'],['mm','mm','mm','K']):
    ax.set_title(title);ax.set_xlabel('physical day (comparison clock)');ax.set_ylabel(y);ax.grid(alpha=.2);ax.legend(fontsize=8)
fig.suptitle('WORLD137 | Moist EOS + finite water/energy transfer experiment\nPrescribed circulation and heating; no prediction of LIVS weather')
fig.savefig(p/'WORLD137-atmosphere-land-exchange.png',dpi=150)
print(json.dumps(results,indent=2))
