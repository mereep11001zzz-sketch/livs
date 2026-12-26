#!/usr/bin/env python3
"""Trace seasonal aggregate moisture origin and representative paths using conserved flux, not weather trajectories."""
from pathlib import Path
import math,json,heapq
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent;R=1250
a=np.load(P/'moisture-flux-ledger.npz')
ref=json.loads((D/'world-climate-cause-r01/temperature-snowmix/calibration-review.json').read_text())
L=a['land_fraction'];H,W=L.shape;lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;X,Y=np.meshgrid(lon,lat)
base=np.load(D/'world-elevation-r01/elevation-candidate.npz');h=np.where(base['landmask'],base['height_m'],0).reshape(H,5,W,5).mean((1,3))/np.maximum(L,1e-12)
def xyz(x,y):
    x,y=np.broadcast_arrays(np.radians(x),np.radians(y));return np.stack([np.cos(y)*np.cos(x),np.cos(y)*np.sin(x),np.sin(y)],-1)
Q=xyz(X,Y)
def arc(lo,la):return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(Q-xyz(lo,la),axis=-1)/2))
def incoming(flow):
    E=np.roll(flow[0],1,1);Wv=np.roll(flow[1],-1,1);N=np.zeros_like(E);S=np.zeros_like(E);N[:-1]=flow[2,1:];S[1:]=flow[3,:-1]
    return np.stack([E,Wv,N,S])
def ledger(j):
    if j=='annual':
        f=a['flow'].sum(0);s=a['start'][0];end=a['end'][-1];eo=a['ocean_evap'].sum(0);el=a['land_evap'].sum(0);p=a['precip'].sum(0)
    else:f=a['flow'][j];s=a['start'][j];end=a['end'][j];eo=a['ocean_evap'][j];el=a['land_evap'][j];p=a['precip'][j]
    inc=incoming(f);den=s+eo+el+inc.sum(0);err=den-end-p-f.sum(0)
    assert np.max(np.abs(err))<1e-7
    den=np.maximum(den,1e-30);return inc/den,eo/den,el/den,s/den,p,den
ledgers={j:ledger(j) for j in ['annual',0,1,2,3]}
def propagate(m,prob):
    w=m*prob
    nxt=np.roll(w[0],-1,1)+np.roll(w[1],1,1);nxt[1:]+=w[2,:-1];nxt[:-1]+=w[3,1:];return nxt
def attribution(weights,prob,o,l,s):
    w=weights.copy();om=np.zeros_like(w);lm=np.zeros_like(w);sm=np.zeros_like(w);vis=np.zeros_like(w)
    for it in range(1800):
        vis+=w;om+=w*o;lm+=w*l;sm+=w*s
        w=propagate(w,prob)
        if float(w.sum())<1e-8:break
    total=float(om.sum()+lm.sum()+sm.sum()+w.sum());assert abs(total-1)<1e-8,total
    return om,lm,sm,vis,float(w.sum()),it+1
# Single maximum-probability diagnostic path through the same aggregate reverse-mixing network.
def path_to_sea(weights,prob,o):
    n=H*W;dist=np.full(n,np.inf);prev=np.full(n,-1,np.int32);heap=[];wf=weights.ravel();pr=prob.reshape(4,n);of=o.ravel()
    for i in np.flatnonzero(wf>0):dist[i]=-math.log(wf[i]);heapq.heappush(heap,(dist[i],int(i)))
    best=np.inf;end=-1
    while heap:
        d,i=heapq.heappop(heap)
        if d!=dist[i]:continue
        if d>=best:break
        if of[i]>0:
            nd=d-math.log(float(of[i]))
            if nd<best:best=nd;end=i
        y,x=divmod(i,W);nei=[y*W+(x-1)%W,y*W+(x+1)%W,i+W if y<H-1 else -1,i-W if y>0 else -1]
        for j,q in enumerate(nei):
            v=float(pr[j,i])
            if q>=0 and v>1e-12:
                nd=d-math.log(v)
                if nd<dist[q]:dist[q]=nd;prev[q]=i;heapq.heappush(heap,(nd,q))
    assert end>=0
    path=[end];i=end
    while prev[i]>=0:i=int(prev[i]);path.append(i)
    return path,best
result=[];maps={}
for region in ref['candidate']:
    if region['pass']:continue
    lo,la=region['lon_lat'];target=(arc(lo,la)<=region['radius_km'])&(L>=.5)
    peak=int(np.argmax(region['P_seasons_mm']))
    row={'id':region['id'],'name':region['name'],'target_lon_lat':[lo,la],'radius_km':region['radius_km'],'target_precip_mm':region['values']['p'],'min_required_mm':region['criteria']['p'][0],'wettest_season':peak,'seasonal_precip_mm':region['P_seasons_mm'],'target_grid_count':int(target.sum())}
    for label,j in [('annual','annual'),('peak',peak)]:
        prob,o,l,s,p,den=ledgers[j];weights=np.where(target,p*L,0);weights/=weights.sum()
        om,lm,sm,vis,resid,it=attribution(weights,prob,o,l,s)
        path,cost=path_to_sea(weights,prob,o);ys,xs=np.divmod(np.array(path),W);coords=np.c_[lon[xs],lat[ys]]
        length=float(np.sum(2*R*np.arcsin(np.minimum(1,np.linalg.norm(np.diff(Q[ys,xs],axis=0),axis=-1)/2))))
        psec=p[ys,xs];hsec=h[ys,xs];lf=L[ys,xs]
        # Marine sources divided into broad longitude/latitude sectors, not formal ocean names or provenance IDs.
        sector=[]
        for name,a0,b0 in [('西経180–95°',-180,-95),('西経95°–東経20°',-95,20),('東経20–120°',20,120),('東経120–180°',120,180)]:
            sector.append({'sector':name,'mass_share':float(om[(X>=a0)&(X<b0)].sum())})
        source_max=np.unravel_index(int(om.argmax()),om.shape)
        row[label]={'ocean_last_evap_share':float(om.sum()),'land_last_evap_share':float(lm.sum()),'season_initial_storage_share':float(sm.sum()),'unresolved_share':resid,'iterations':it,'ocean_sector_shares':sector,'strongest_ocean_source_cell_lon_lat':[float(lon[source_max[1]]),float(lat[source_max[0]])],'single_path_probability_product':float(math.exp(-cost)),'path_lon_lat':coords.round(5).tolist(),'path_length_km':length,'path_max_land_elevation_m':float(np.max(hsec[lf>0])) if np.any(lf>0) else 0.,'path_land_precip_mean_mm':float(np.mean(psec[lf>.5])) if np.any(lf>.5) else 0.,'sea_start_lon_lat':coords[0].tolist(),'target_end_lon_lat':coords[-1].tolist(),'mean_target_column_water_precip_mm':float(np.average(p[target],weights=L[target]))}
        maps[region['id']+'_'+label+'_ocean']=om;maps[region['id']+'_'+label+'_visits']=vis
    result.append(row)
np.savez_compressed(P/'moisture-attribution.npz',**maps)
review={'status':'Aggregate-season reverse mixing accounting and probability path, not Lagrangian parcels or unique actual wind routes. Last evaporation source, not ultimate water origin.','flux_ledger_mass_conserved':True,'targets':result}
(P/'corridor-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
print(json.dumps([{**{k:x[k] for k in ['id','target_precip_mm','min_required_mm','wettest_season']},'annual':{k:v for k,v in x['annual'].items() if k!='path_lon_lat'},'peak':{k:v for k,v in x['peak'].items() if k!='path_lon_lat'}} for x in result],ensure_ascii=False))

