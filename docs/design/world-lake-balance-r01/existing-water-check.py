"""For R04 inland-water masks, check fixed footprint net water only. Bed/stage missing.
Exclude upstream storage input from direct terminal land supply; add modeled overflow separately.
"""
from pathlib import Path
import json,numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent;Q=D/'world-water-terrain-r01'
z=np.load(Q/'elevation-candidate.npz');w=np.load(Q/'routed/watershed-candidate.npz');S=np.load(D/'world-water-network-r01/seasonal-water.npz');cl=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz')
r=json.load(open(P/'lake-balance-review.json'));q=json.load(open(Q/'local-terrain-review.json'));land=z['landmask'];sea=z['oceanmask'];H,W=land.shape;N=land.size;area=4*np.pi*1250**2/N
def labels(mask):
    lab,n=ndimage.label(mask);p=np.arange(n+1,dtype=np.int32)
    def root(x):
        while x!=p[x]:x=p[x]
        return x
    for a,b in zip(lab[:,0],lab[:,-1]):
        if a and b:p[root(a)]=root(b)
    return np.array([root(i) for i in range(n+1)],np.int32)[lab]
lw=labels(~(land|sea)).ravel();de=labels((w['diagnostic_spill_m']>z['height_m'])&land).ravel();to=w['next_cell'].ravel();acc=w['accum_cells'].ravel();out=w['outlet_id'].ravel();ids=np.flatnonzero(land.ravel())
tag=np.zeros(N,np.int16)
for j,c in enumerate(q['storage_input_candidates'],1):tag[de==c['component']]=j
for i in ids[np.argsort(acc[ids],kind='stable')[::-1]]:
    if tag[i]==0 and to[i]>=0:tag[i]=tag[to[i]]
ci=(ids//W//5)*(W//5)+(ids%W//5);den=S['land_fraction'].ravel()[ci];runoff=np.stack([a.ravel()[ci]/den*area/1e6 for a in S['runoff']])
base=next(x for x in r['runs'] if x['scenario']=='reference' and x['initial']=='dry')
rows=[]
for k in np.unique(lw[lw>0]):
    cell=np.flatnonzero(lw==k);o=N+int(k);yy=cell//W//5;xx=cell%W//5
    T=cl['temperature'][:,yy,xx];precip=cl['precip'][:,yy,xx].sum(1)*area/1e6
    E=1.25*128*np.clip(.65+.12*np.maximum(T,0),.15,4.2)*np.clip((T+2)/4,.1,1)
    ev=E.sum(1)*area/1e6
    direct=runoff[:,(out[ids]==o)&(tag[ids]==0)].sum(1)
    from_storage=np.array([x['terminal_outflow'].get('terminal-'+str(o),0.) for x in base['network_final_seasons']])
    excluded=[x['id'] for x in r['excluded_polar'] if r['upstream_connections'][x['id']]=='terminal-'+str(o)]
    net=direct+from_storage+precip-ev-20*len(cell)*area/1e6
    rows.append({'id':int(k),'terminal_id':o,'fixed_area_km2':len(cell)*area,'seasonal_direct_land_runoff_km3':direct.tolist(),'seasonal_modeled_upstream_spill_km3':from_storage.tolist(),'seasonal_surface_precip_km3':precip.tolist(),'seasonal_evap_proxy_km3':ev.tolist(),'seasonal_net_before_storage_or_outflow_km3':net.tolist(),'unresolved_ice_upstream':excluded,'status':'fixed original water mask, not lake-depth or stage calculation'})
result={'status':'20 existing inland-water masks; no bed elevations, level, salinity or storage curve, so no permanent or seasonal classification; reference loss sensitivity at fixed area only. Ice upstream not counted. May be inland sea, lake, or river mask.','existing_count':len(rows),'rows':rows}
assert len(rows)==20 and np.isclose(sum(x['fixed_area_km2'] for x in rows),np.count_nonzero(lw)*area)
(P/'existing-water-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('existing mask checks:',len(rows))
