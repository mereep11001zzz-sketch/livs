"""Single-step conservative interface test: radiative fluxes -> H -> hydrostatic height."""
import json,numpy as np,xarray as xr
from hydrostatic import *
cfg=json.load(open('COUPLING-CONTROLS.json'));dt=cfg['seconds_world']
inp=xr.load_dataset('reference/inputs.nc',decode_cf=False)
p=np.array(inp.pres_level,dtype=float);p=np.maximum(p,1.005183574463)
t=np.array(inp.temp_layer[0],dtype=float);v=np.array(inp.water_vapor[0],dtype=float);w=np.array(inp.profile_weight,dtype=float);w/=w.sum()
mt=np.diff(p,axis=1)/G;fraction=v*18.01528/(v*18.01528+(1-v)*28.9647)
mv=mt*fraction;md=mt-mv;ml=np.zeros_like(mv)
H=(CPD*md+CPV*mv)*t+LOFF*mv
def get_heat(name):
 x=np.load('flux-'+name+'.npz');n=x['up'][0]-x['down'][0];idx=x['idx'];co=np.diff(n,axis=-1)
 out=np.zeros_like(H)
 for j,(i,k) in enumerate(zip(idx[:-1],idx[1:])):
   mass=mt[:,i:k];out[:,i:k]=co[:,j,None]*mass/mass.sum(axis=-1,keepdims=True)
 assert np.max(abs(out.sum(-1)-(n[:,-1]-n[:,0])))<1e-9
 return out
qs={'full':get_heat('lw256-60')+get_heat('sw224-60'),'reduced':get_heat('lw128-15')+get_heat('sw112-4'),'balanced30_6':get_heat('lw128-30')+get_heat('sw112-6'),'balanced30_4':get_heat('lw128-30')+get_heat('sw112-4')}
rows=[];arr={}
for name,q in qs.items():
 tchange=[];zchange=[]
 for i in range(100):
   # bottom-to-top orientation; initial pressure mass from effective interfaces.
   m=md[i,::-1];v=mv[i,::-1];l=ml[i,::-1];h=H[i,::-1];delta=dt*q[i,::-1]
   old=diagnose(m,v,l,h,p[i,0]);new=diagnose(m,v,l,h+delta,p[i,0])
   er=abs(np.sum(new['energy']-old['energy'])-np.sum(delta))/np.sum(abs(h))
   he=abs(new['energy_closure'])/np.sum(abs(new['energy']))
   ok=er<1e-12 and he<1e-12 and np.array_equal(old['mass'],new['mass']) and np.array_equal(old['p'],new['p']) and np.all(new['Tmean']>0)
   rows.append({'site':i,'method':name,'relative_H_boundary_error':float(er),'relative_hydrostatic_error':float(he),'top_height_change_m':float(new['z'][-1]-old['z'][-1]),'max_abs_temperature_change_K':float(np.max(abs(new['Tmean']-old['Tmean']))),'pass':bool(ok)})
   tchange.append((new['Tmean']-old['Tmean'])[::-1]);zchange.append((new['z']-old['z'])[::-1])
 arr[name+'_dT']=np.array(tchange);arr[name+'_dz']=np.array(zchange);arr[name+'_heating']=q
np.savez_compressed('coupling-arrays.npz',**arr)
comparisons={}
for name in ['reduced','balanced30_6','balanced30_4']:
 e=arr[name+'_dT']-arr['full_dT']
 rmse=float(np.sqrt(np.sum(w*np.sum(e*e*mt,axis=1)/mt.sum(axis=1))))
 maxe=float(np.max(abs(e)));meanheat=float(np.sum(w*(qs[name].sum(axis=1)-qs['full'].sum(axis=1))))
 comparisons[name]={'mass_weighted_temperature_RMSE_K_after_600s':rmse,'max_abs_dT_difference_K':maxe,'weighted_column_heating_bias_W_m2':meanheat}
out={'cases':rows,'pass_count':sum(x['pass'] for x in rows),'failed':[x for x in rows if not x['pass']],'comparisons':comparisons,'scope':'One imposed radiative increment; no physical advection/phase or feedback.'}
open('coupling-results.json','w').write(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k!='cases'})
