#!/usr/bin/env python3
"""Independent comparison against WORLD57, not the pre-corridor climate."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
from scipy.ndimage import gaussian_filter
P=Path(__file__).resolve().parent;D=P.parent
B=D/'world-moisture-corridors-r01/adjusted';N=P/(sys.argv[1] if len(sys.argv)>1 else 'adjusted')
b=np.load(B/'climate-candidate.npz');n=np.load(N/'climate-candidate.npz')
r0=json.load(open(B/'calibration-review.json'));r1=json.load(open(N/'calibration-review.json'))
c=json.load(open(N/'climate-review.json'))
same={k:bool(np.array_equal(b[k],n[k])) for k in ('temperature','wind_e','wind_n','land_fraction','ocean_fraction','inland_fraction')}
assert all(same.values())
assert c['atmosphere_mass_residual_max']<1e-6 and c['land_mass_residual_max']<1e-6
L=b['land_fraction'];H,W=L.shape
Y,X=np.meshgrid(np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H)),(np.arange(W)+.5)*360/W-180,indexing='ij')
phi=np.radians(Y);dx=2500*np.arcsin(np.cos(phi)*np.sin(np.pi/W));dy=np.abs(np.gradient(phi,axis=0))*1250
metrics=[]
for T,u,v in zip(b['temperature'],b['wind_e'],b['wind_n']):
    T,u,v=[gaussian_filter(a,(2,2),mode=('nearest','wrap')) for a in (T,u,v)]
    grad=100*np.hypot((np.roll(T,-1,1)-np.roll(T,1,1))/(2*dx),-np.gradient(T,axis=0)/dy)
    conv=100*np.maximum(0,-(np.roll(u,-1,1)-np.roll(u,1,1))/(2*dx)+np.gradient(v,axis=0)/dy)
    metrics.append((grad,conv))
a0={x['id']:x for x in r0['candidate']};a1={x['id']:x for x in r1['candidate']}
regress=[];gains=[];rows=[]
for k,x in a0.items():
    y=a1[k];la,lo=x['lon_lat'][1],x['lon_lat'][0]
    dist=2500*np.arcsin(np.clip(np.sqrt(np.sin(np.radians(Y-la)/2)**2+np.cos(phi)*np.cos(np.radians(la))*np.sin(np.radians(X-lo)/2)**2),0,1))
    sel=(dist<=x['radius_km'])&(L>=.5)
    def avg(q):return float(np.average(q[sel],weights=L[sel]))
    pp=[avg(q) for q in n['precip']];tt=[avg(q) for q in n['temperature']]
    values={'p':sum(pp),'p_min':min(pp),'warm':max(tt),'cold':min(tt),'summer_winter_ratio':pp[1]/max(pp[3],.1)}
    assert all(abs(values[key]-y['values'][key])<1e-8 for key in values)
    checks={key:mn<=values[key]<=mx for key,(mn,mx) in x['criteria'].items()};assert checks==y['checks']
    if x['pass'] and not y['pass']:regress.append(k)
    if not x['pass'] and y['pass']:gains.append(k)
    rows.append({'id':k,'name':x['name'],'criteria':x['criteria'],'before':x['values'],'after':y['values'],'before_pass':x['pass'],'after_pass':y['pass'],'after_checks':checks,'temperature_gradient_C_per_100km':[avg(g) for g,v in metrics],'wind_convergence_proxy_per_100km':[avg(v) for g,v in metrics]})
rc=[x['name'] for x,y in zip(r0['candidate_contrasts'],r1['candidate_contrasts']) if x['pass'] and not y['pass']]
review={'status':'provisional sensitivity only; not weather prediction, measured saturation, regional climate adoption or gameplay test','source_commit':'21129446194f98d27a00f13ab622a565f2ac9cd5','same_inputs':same,'before_count':sum(x['before_pass'] for x in rows),'after_count':sum(x['after_pass'] for x in rows),'gained':gains,'regressed':regress,'contrast_regressions':rc,'contrast_count':r1['contrast_pass_candidate'],'candidate_usable':bool(gains and not regress and not rc),'mass_residuals_mm_cell':{k:c[k] for k in ['atmosphere_mass_residual_max','land_mass_residual_max']},'regions':rows,'contrasts':r1['candidate_contrasts'],'output_sha256':c['output_sha256'],'global_precip':c['annual_land_precip_mean_mm_model_year'],'global_runoff':c['annual_land_runoff_mean_mm_model_year']}
(P/('front-review.json' if N.name=='adjusted' else 'balanced-review.json')).write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in review.items() if k not in ['regions','contrasts']},ensure_ascii=False))
for row in rows:print(row['id'],round(row['before']['p'],2),round(row['after']['p'],2),row['after_pass'])
