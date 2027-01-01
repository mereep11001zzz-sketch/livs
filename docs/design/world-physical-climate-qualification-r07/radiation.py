"""Compare R06 gray/two bands against pinned public RFMIP RTE-RRTMGP outputs.
The reference is a model comparison, NOT LBL truth. Data remain external.
"""
import sys, json, hashlib, pathlib
import numpy as np
from netCDF4 import Dataset
from r06_atmosphere import longwave, rad
ROOT=pathlib.Path(__file__).resolve().parent
inp=Dataset(ROOT/'reference/inputs.nc'); rld=Dataset(ROOT/'reference/rld.nc'); rlu=Dataset(ROOT/'reference/rlu.nc')
def a(d,k): return np.asarray(d[k][:],dtype=float)
p=a(inp,'pres_level'); T=a(inp,'temp_layer'); vapor=a(inp,'water_vapor'); ts=a(inp,'surface_temperature')
em=a(inp,'surface_emissivity'); w=a(inp,'profile_weight');w=w/w.sum()
refd=a(rld,'rld');refu=a(rlu,'rlu')
assert np.array_equal(p,a(rld,'plev')) and np.array_equal(p,a(rlu,'plev'))
assert np.array_equal(a(inp,'lat'),a(rld,'lat')) and np.array_equal(a(inp,'lon'),a(rlu,'lon'))
assert np.all(np.diff(p,axis=-1)>0) and np.max(abs(refd[:,:,0]))==0
# Pressure difference = total mass. Convert H2O mole fraction to mass fraction.
dp=np.diff(p,axis=-1)/9.81
qfrac=vapor*18.01528/(vapor*18.01528+(1-vapor)*28.9647)
total=np.broadcast_to(dp,T.shape); q=total*qfrac;m=total-q
# Bottom-to-top bins normalized to surface-top pressure; preserve mass and vapour.
bounds=np.array([0,2200/10200,6200/10200,1.])
pf=p[:,0,None]+(p[:,-1,None]-p[:,0,None])*bounds
overlap=np.maximum(0,np.minimum(p[:,None,1:],pf[:,1:,None])-np.maximum(p[:,None,:-1],pf[:,:-1,None]))/np.diff(p,axis=1)[:,None,:]
def aggregate(v): return np.einsum('esl,sbl->esb',v,overlap)
m3=aggregate(m);q3=aggregate(q);t3=aggregate(m*T)/m3
assert np.max(abs(m.sum(-1)-m3.sum(-1)))<1e-8
assert np.max(abs(q.sum(-1)-q3.sum(-1)))<1e-8
def calc(t,m,q,mode,emissivity):
    # t/m/q are top->bottom, unlike R06.
    d=(1.71-np.log(1-.82))*m/m.sum(-1,keepdims=True);wet=.037*q
    bands=[(1.,1.,1.)] if mode=='grey' else [(.25,.07,.18),(.75,(1-.25*.07)/.75,(1-.25*.18)/.75)]
    B=rad(t-273.15); surf=rad(ts-273.15)
    shape=t.shape[:-1]+(t.shape[-1]+1,)
    down=np.zeros(shape);up=np.zeros(shape)
    for bw,sd,sw in bands:
        tr=np.exp(-(sd*d+sw*wet)); D=np.zeros(shape); U=np.zeros(shape)
        for j in range(t.shape[-1]):
            D[...,j+1]=tr[...,j]*D[...,j]+(1-tr[...,j])*B[...,j]*bw
        U[...,-1]=bw*surf*emissivity+(1-emissivity)*D[...,-1]
        for j in reversed(range(t.shape[-1])):
            U[...,j]=tr[...,j]*U[...,j+1]+(1-tr[...,j])*B[...,j]*bw
        down+=D;up+=U
    return down,up
def metrics(err):
    return {'bias':float(np.sum(err*w)), 'rmse':float(np.sqrt(np.sum(err**2*w))), 'mae':float(np.sum(abs(err)*w)), 'max_abs':float(np.max(abs(err)))}
# Project reference flux interfaces onto the same normalized pressure bins.
rd3=np.stack([np.stack([np.interp(pf[s],p[s],refd[e,s]) for s in range(100)]) for e in range(18)])
ru3=np.stack([np.stack([np.interp(pf[s],p[s],refu[e,s]) for s in range(100)]) for e in range(18)])
# Cross-check new generalized solver on exact R06 code without emissivity adjustment.
parity={}
for mode in ('grey','band'):
    d0,u0,h0=longwave(np.moveaxis(t3[:,:,::-1]-273.15,-1,0),np.moveaxis(q3[:,:,::-1],-1,0),np.moveaxis(m3[:,:,::-1],-1,0),rad(ts-273.15),mode)
    dd,uu=calc(t3,m3,q3,mode,1.)
    heat=(uu[...,1:]-dd[...,1:])-(uu[...,:-1]-dd[...,:-1])
    parity[mode]=max(float(np.max(abs(dd[...,-1]-d0))),float(np.max(abs(uu[...,0]-u0))),float(np.max(abs(heat[...,::-1]-np.moveaxis(h0,0,-1)))))
assert max(parity.values())<1e-9
def compare(d,u,rd,ru):
    net=u-d; refnet=ru-rd
    return {'olr':u[...,0]-ru[...,0], 'surface_down':d[...,-1]-rd[...,-1], 'surface_up':u[...,-1]-ru[...,-1], 'layer_heat':np.diff(net,axis=-1)-np.diff(refnet,axis=-1)}
results={}; arrays={}; aggregate_model={}; site_predictions={}; full_predictions={}
for mode in ('grey','band'):
  for n,t,dm,dq in [(3,t3,m3,q3),(60,T,m,q)]:
    for surface,emiss in [('original',1.),('matched',em)]:
      d,u=calc(t,dm,dq,mode,emiss)
      rd,ru=(rd3,ru3) if n==3 else (refd,refu)
      err=compare(d,u,rd,ru);name=f'{mode}-{n}-{surface}'
      full_predictions[name]=np.stack([d,u],axis=-1)
      # 18 scenarios. Report a weighted, sitewise flux difference and perturbation response error.
      out={}
      for e,label in enumerate(inp['expt_label'][:]):
        out[str(label)]={k:metrics(v[e]) for k,v in err.items() if k!='layer_heat'}
        out[str(label)]['delta_olr_vs_PD']=metrics(err['olr'][e]-err['olr'][0])
        out[str(label)]['delta_surface_down_vs_PD']=metrics(err['surface_down'][e]-err['surface_down'][0])
        # heat profile errors in W/m2 per layer; no comparison of 60 to 3 as same layer.
        out[str(label)]['layer_heat_weighted_rmse']=float(np.sqrt(np.mean(np.sum(err['layer_heat'][e]**2*w[:,None],axis=0))))
      results[name]=out
      arrays[name]=[float(np.sum(u[0,:,0]*w)),float(np.sum(d[0,:,-1]*w))]
      aggregate_model[name]=np.stack([np.sum(u[...,0]*w,axis=1),np.sum(d[...,-1]*w,axis=1)],axis=1)
      # Store our actual endpoint fluxes and comparable pressure-bin heating; not the external reference fields.
      if n==3: hpred=np.diff(u-d,axis=-1)
      else:
        pr=np.stack([np.stack([np.interp(pf[s],p[s],(u-d)[e,s]) for s in range(100)]) for e in range(18)])
        hpred=np.diff(pr,axis=-1)
      site_predictions[name]=np.concatenate([u[...,0,None],d[...,-1,None],hpred],axis=-1)
# 60 layer baseline coarsened to same bins, compare heat at like pressure interfaces.
coarse={}
for mode in ('grey','band'):
    d,u=calc(T,m,q,mode,em)
    d3=np.stack([np.stack([np.interp(pf[s],p[s],d[e,s]) for s in range(100)]) for e in range(18)])
    u3=np.stack([np.stack([np.interp(pf[s],p[s],u[e,s]) for s in range(100)]) for e in range(18)])
    er=compare(d3,u3,rd3,ru3)
    coarse[mode]={'pd_layer_heat_rmse':[float(np.sqrt(np.sum(er['layer_heat'][0,:,i]**2*w))) for i in range(3)]}
# Independent line-by-line global-mean fluxes reduced by Pincus et al. (2020).
# No per-site LBL errors can be computed from this aggregate file.
lbl=Dataset(ROOT/'reference/lw-lbl-models.nc')
names=list(map(str,lbl['realization'][:]))
labels=list(map(str,lbl['expt'][:]))
assert labels[0]=='PD' and labels[2]=='4xCO2' and len(labels)==18
ids=[names.index(k) for k in ['LBLRTM-12-8-p1-f1','ARTS-2-3-p2-f1','GFDL-GRTCODE-p1-f1','4AOP-v1-5-p1-f1']]
# ARTS p2 and other p1 are named alternatives in published ensemble; do not average variants as independent.
lbl_values=np.stack([a(lbl,'rlu')[ids,:,0],a(lbl,'rld')[ids,:,-1]],axis=-1)
assert np.all(np.isfinite(lbl_values))
reference_mean=np.stack([np.sum(refu[...,0]*w,axis=1),np.sum(refd[...,-1]*w,axis=1)],axis=1)
aggregate_model['RTE-RRTMGP-reference']=reference_mean
lbl_out={'labels':labels,'models':[names[i] for i in ids],'units':'W m-2 (OLR, surface down)','pd_lblrtm_mean':lbl_values[0,0].tolist(),'pd_reference_spread_minmax':np.stack([lbl_values[:,0].min(0),lbl_values[:,0].max(0)]).tolist(),'comparisons':{}}
for name,value in aggregate_model.items():
    err=value-lbl_values[0]
    perturb=(value-value[0])-(lbl_values[0]-lbl_values[0,0])
    lbl_out['comparisons'][name]={'PD_error':err[0].tolist(),'experiment_mean_error':err.tolist(),'perturbation_error':perturb.tolist(),'PD_model_mean':value[0].tolist()}
summary={'lbl_global_mean':lbl_out,'source':'RFMIP UColorado 1.2 / RTE-RRTMGP-181204. Research-only external reference fluxes, NC-SA; raw input not included in engine.','sites':100,'experiments':18,'weighted_model_pd_means_olr_down':arrays,'reference_pd_means_olr_down':[float(np.sum(refu[0,:,0]*w)),float(np.sum(refd[0,:,-1]*w))],'r06_exact_parity_max_Wm2':parity,'comparisons':results,'coarse_matched_heat':coarse}
np.savez_compressed(ROOT/'radiation-site-predictions.npz',**site_predictions)
np.savez_compressed(ROOT/'radiation-full-predictions.npz',**full_predictions)
(ROOT/'radiation-results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print('Reference PD means OLR/down',summary['reference_pd_means_olr_down'])
print('R06 parity',parity)
for k,v in results.items():
 pd=v['Present day (PD)'];co=v['4xCO2'];print(k,'PD OLR/down RMSE',pd['olr']['rmse'],pd['surface_down']['rmse'],'4xCO2 delta OLR error',co['delta_olr_vs_PD']['bias'])
