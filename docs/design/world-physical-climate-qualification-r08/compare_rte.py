"""Exact public reference regression + independently weighted coarsening and LBL mean screens."""
import json, numpy as np, xarray as xr
from pathlib import Path
P=Path(__file__).parent;R=P/'reference';gates=json.load(open(P/'GATES-FROZEN.json'))['radiation']
a=xr.load_dataset(R/'inputs.nc',decode_cf=False)
w=np.asarray(a.profile_weight,dtype=float);w/=w.sum()
labels=list(map(str,a.expt_label.values))
def flux(name):return np.load(P/f'flux-{name}.npz')
def reference(key):
 d=xr.load_dataset(R/f'{key}.nc',decode_cf=False)
 assert np.array_equal(d.plev,a.pres_level) and np.array_equal(d.lat,a.lat) and np.array_equal(d.lon,a.lon)
 return np.asarray(d[key],dtype=float)
def stats(v):
 return {'bias':float(np.sum(v*w)),'rmse':float(np.sqrt(np.sum(v*v*w))),'max_abs':float(np.max(abs(v)))}
parity={};batch={};lblout={};rows=[]
for kind,full,small,ru,rd in [('lw',256,128,'rlu','rld'),('sw',224,112,'rsu','rsd')]:
 fullarr=flux(f'{kind}{full}-60');u=fullarr['up'];d=fullarr['down']
 refs={'up':reference(ru),'down':reference(rd)}
 for k,v in [('up',u),('down',d)]:
    e=v-refs[k];good=np.isclose(v,refs[k],atol=gates['full_256_LW_224_SW']['atol_W_m2'],rtol=gates['full_256_LW_224_SW']['rtol'])
    parity[f'{kind}_{k}']={'entries':v.size,'max_abs':float(np.max(abs(e))),'rmse':float(np.sqrt(np.mean(e**2))),'fail_count':int(np.sum(~good)),'pass':bool(good.all())}
 b=flux(f'{kind}{full}-60-batch1')
 batch[kind]={k:{'max_abs':float(np.max(abs(b[k]-fullarr[k]))),'array_equal':bool(np.array_equal(b[k],fullarr[k]))} for k in ['up','down']}
 # published reduced LBL mean file, not per-site flux. Compare same forcing index f1.
 l=xr.load_dataset(R/f'{kind}-lbl-models.nc')
 sel=list(map(str,l.realization.values)).index('LBLRTM-12-8-p1-f1')
 lu=np.asarray(l[ru].isel(realization=sel),dtype=float);ld=np.asarray(l[rd].isel(realization=sel),dtype=float)
 assert str(l.expt.values[0])=='PD' and str(l.expt.values[2])=='4xCO2'
 model=np.stack([np.sum(u[...,0]*w,axis=1),np.sum(d[...,-1]*w,axis=1)],axis=1)
 ref=np.stack([lu[...,0],ld[...,-1]],axis=1);delta=(model-model[0])-(ref-ref[0])
 lblout[kind]={'PD_model':model[0].tolist(),'PD_LBL':ref[0].tolist(),'PD_bias':(model[0]-ref[0]).tolist(),'all_expt_mean_model':model.tolist(),'all_expt_mean_LBL':ref.tolist(),'delta_error':delta.tolist(),'PD_screen_pass':bool(np.max(abs(model[0]-ref[0]))<=gates['independent_LBL_PD_global_flux_abs_error_screen_W_m2'])}
 for gp in [full,small]:
  for n in ([60,30,15,12,10,6,3] if kind=='lw' else [60,30,15,6,5,4,3]):
    name=f'{kind}{gp}-{n}';x=flux(name);idx=x['idx'];up=x['up'];down=x['down'];ru2=u[:,:,idx];rd2=d[:,:,idx]
    err={'toa_up':up[:,:,0]-ru2[:,:,0],'toa_down':down[:,:,0]-rd2[:,:,0],'surface_up':up[:,:,-1]-ru2[:,:,-1],'surface_down':down[:,:,-1]-rd2[:,:,-1]}
    heat=np.diff(up-down,axis=-1)-np.diff(ru2-rd2,axis=-1)
    exp=[]
    for e,label in enumerate(labels):
      t={k:stats(v[e]) for k,v in err.items()}
      t['net_heat_weighted_rmse']=float(np.sqrt(np.mean(np.sum(heat[e]**2*w[:,None],axis=0))))
      t['worst_coarse_layer_heat_rmse']=float(np.max(np.sqrt(np.sum(heat[e]**2*w[:,None],axis=0))))
      exp.append({'label':label,**t})
    max_rmse=max(v[k]['rmse'] for v in exp for k in err);max_err=max(v[k]['max_abs'] for v in exp for k in err)
    max_heat=max(v['worst_coarse_layer_heat_rmse'] for v in exp)
    forcing=float(np.sum((err['toa_up'][2]-err['toa_up'][0])*w))
    t=gates['reduced_research_screen'];screen={'endpoint_rmse':max_rmse<=t['endpoint_weighted_rmse_max_W_m2'],'endpoint_max':max_err<=t['endpoint_max_abs_W_m2'],'heat':max_heat<=t['coarse_layer_net_heating_weighted_rmse_max_W_m2']}
    if kind=='lw':screen['4xCO2']=abs(forcing)<=t['lw_4xCO2_global_OLR_delta_error_abs_max_W_m2']
    run=json.load(open(P/f'run-{name}.json'))
    row={'name':name,'kind':kind,'gpoints':gp,'layers':n,'elapsed_compute_s':run['elapsed_compute_s'],'max_experiment_endpoint_weighted_rmse':max_rmse,'max_endpoint_abs':max_err,'max_experiment_coarse_layer_heat_rmse':max_heat,'4xCO2_toa_up_delta_error':forcing,'screen':screen,'screen_pass':all(screen.values()),'per_experiment':exp}
    rows.append(row)
    print(name,round(max_rmse,4),round(max_err,4),round(max_heat,4),round(forcing,4),row['screen_pass'])
out={'official_parity':parity,'batch_control':batch,'independent_LBL_mean':lblout,'rows':rows,'reference_reproduction_pass':all(x['pass'] for x in parity.values()),'scope':'independent test only; screen is not adoption'}
(P/'radiation-comparison-results.json').write_text(json.dumps(out,indent=2)+'\n')
print('PARITY',parity);print('BATCH',batch);print('LBL',[(k,v['PD_bias'],v['PD_screen_pass']) for k,v in lblout.items()])
