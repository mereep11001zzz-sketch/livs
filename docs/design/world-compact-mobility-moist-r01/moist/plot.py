from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import moist as m
P=Path(__file__).parent
D=json.loads((P/'review.json').read_text());A=np.load(P/'bridge-fields.npz')
fig,ax=plt.subplots(2,2,figsize=(12.5,8.2),dpi=160)
fig.patch.set_facecolor('#f6f8fa')
for a in ax.flat:a.set_facecolor('#f6f8fa');a.grid(alpha=.17);a.spines[['top','right']].set_visible(False)
fig.suptitle('WORLD125  |  Water phase changes at conserved energy',fontsize=17,fontweight='bold',x=.075,ha='left',y=.98)
fig.text(.075,.925,'Fixed-volume dry air + vapor + retained liquid/ice  ·  equilibrium component, not rain or climate',fontsize=10,color='#43576b')
a=ax[0,0];cases=D['cases'];labels=['Condense','Evap. all','Evap. some','Deposit ice','Subl. all','Subl. some','Freeze','Melt']
v=[r['T']-r['T_before'] for r in cases];colors=['#cb6e31' if x>0 else '#2b7fa3' for x in v]
a.barh(range(len(v)),v,color=colors);a.set_yticks(range(len(v)),labels);a.invert_yaxis();a.set(xlabel='Temperature change (K)',title='A · Latent energy changes temperature')
a.axvline(0,c='#708292',lw=.8);a.set_xlim(-8,7.5)
for y,x in enumerate(v):a.text(x+(.12 if x>0 else -.12),y,f'{x:+.2f}',ha='left' if x>0 else 'right',va='center',fontsize=9)
a=ax[0,1]; pick=[0,2,3,5,6,7];vapor=np.array([cases[i]['v'] for i in pick])*1000;liq=np.array([cases[i]['l'] for i in pick])*1000;ice=np.array([cases[i]['i'] for i in pick])*1000
a.bar(range(len(pick)),vapor,color='#6f99b4',label='Vapor')
a.bar(range(len(pick)),liq,bottom=vapor,color='#3b9a81',label='Liquid')
a.bar(range(len(pick)),ice,bottom=vapor+liq,color='#ccd9e4',label='Ice')
a.set(title='B · Water remains inside the control volume',ylabel='Water density (g/m³)',xticks=range(len(pick)),xticklabels=[labels[i] for i in pick])
a.tick_params(axis='x',rotation=20);a.legend(frameon=False,ncol=3,fontsize=9,loc='upper left')
a=ax[1,0];d=1.1;v=float(m.rsat(m.T0));w=v+.012;temps=np.linspace(266.0,280.3,240);Es=np.array([m.energies_at(t,d,w,'ice' if t<m.T0 else 'liquid') for t in temps]);e0=float(m.energies_at(m.T0,d,w,'ice'));e1=float(m.energies_at(m.T0,d,w,'liquid'));energy=np.linspace(float(Es.min()),float(Es.max()),280)
q=m.equilibrium(d,w,energy)
a.plot(energy/1000,q['T'],lw=2.2,color='#2976af');a.axvspan(e0/1000,e1/1000,color='#dca56f',alpha=.26)
a.set(xlabel='Internal energy density (kJ/m³, reference 273.16 K)',ylabel='Temperature (K)',title='C · Melting energy changes phase at constant T')
a.text((e1+e0)/2000,m.T0+.7,'273.16 K plateau',fontsize=9,ha='center',color='#5c4940')
a2=a.twinx();a2.plot(energy/1000,q['l']*1000,color='#3b9a81',ls='--',lw=1.8,label='liquid')
a2.plot(energy/1000,q['i']*1000,color='#7e93aa',ls=':',lw=1.8,label='ice');a2.set_ylabel('Condensate (g/m³)',color='#3b9a81');a2.legend(frameon=False,fontsize=9,loc='upper left');a2.spines['top'].set_visible(False)
a=ax[1,1];sources=[r for r in D['bridge'] if r['source'].startswith('hllc_2_rk2_unstable') and r['source'].endswith('_end')];key=sources[0]['source'];z=(np.arange(24)+.5)*100
for name,c,label in [('injected_RH50','#708292','RH50 injection'),('injected_RH150','#2976af','RH150 injection'),('replace_same_density_pressure','#cb6e31','Equal initial density/P')]:
    aout=A[key+'_'+name];r=next(q for q in D['bridge'] if q['source']==key and q['case']==name)
    src=np.load(P.parent/'w124-air-growth/wall-traces.npz')[key]
    rho,mx,mz,E,tag=np.moveaxis(src,-1,0);orig=(E-.5*(mx*mx+mz*mz)/rho-rho*m.G*z[:,None])/(rho*m.CVD);v0=(.5 if name=='injected_RH50' else 1.5)*m.rsat(orig)
    Tpre=orig if name!='replace_same_density_pressure' else rho*m.RD*orig/(m.RD*(rho-v0)+m.RV*v0)
    a.plot(np.mean(aout[...,0]-Tpre,axis=1),z/1000,color=c,lw=2,label=label)
a.set(title='D · Actual W124 unstable field: local adjustment',xlabel='Mean phase-change ΔT (K)',ylabel='Height (km)')
a.legend(frameon=False,fontsize=8,loc='lower left')
fig.text(.075,.025,'All panels use solved state values. No phase-generated flow, droplet fall, cloud coverage or precipitation modeled.',fontsize=9,color='#43576b')
fig.tight_layout(rect=(.05,.05,.98,.88));fig.savefig(P/'WORLD125-moist-equilibrium.png',bbox_inches='tight')
