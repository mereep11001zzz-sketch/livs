"""Screen combined longwave+shortwave column power, diagnostic not global climate gate."""
import numpy as np,json,xarray as xr
a=xr.load_dataset('reference/inputs.nc',decode_cf=False);w=np.array(a.profile_weight,dtype=float);w/=w.sum()
def total(name):
    x=np.load('flux-'+name+'.npz');net=x['up']-x['down'];return net[:,:,-1]-net[:,:,0]
full=total('lw256-60')+total('sw224-60')
rows=[]
for lw in ['lw256-60','lw128-60','lw128-30','lw256-30','lw128-15','lw256-15']:
 for sw in ['sw224-60','sw112-60','sw112-15','sw112-6','sw112-4','sw224-4']:
    e=total(lw)+total(sw)-full;bias=np.sum(e*w,axis=1);rmse=np.sqrt(np.sum(e*e*w,axis=1))
    rows.append({'lw':lw,'sw':sw,'PD_bias_W_m2':float(bias[0]),'max_abs_experiment_bias_W_m2':float(np.max(abs(bias))),'max_experiment_RMSE_W_m2':float(np.max(rmse)),'all_experiment_bias_W_m2':bias.tolist()})
json.dump(rows,open('pair-screen-results.json','w'),indent=2)
for r in rows:
 if (r['lw'],r['sw']) in [('lw128-15','sw112-4'),('lw128-30','sw112-6'),('lw128-60','sw112-60'),('lw256-30','sw112-6'),('lw128-30','sw112-4'),('lw128-15','sw112-6')]:
  print(r['lw'],r['sw'],r['PD_bias_W_m2'],r['max_abs_experiment_bias_W_m2'],r['max_experiment_RMSE_W_m2'])
