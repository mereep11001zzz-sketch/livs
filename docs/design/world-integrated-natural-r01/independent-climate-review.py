"""W58 17 site ranges and 5 new regions; no target tuning.
Usage INPUT_REVIEW_DIR OLD_W58_NPZ NEW_NPZ W108_TERRITORY_NPZ OUTPUT_JSON."""
import sys,json,hashlib,pathlib,numpy as np
s=pathlib.Path(sys.argv[1]);old,new,territory=map(pathlib.Path,sys.argv[2:5]);out=pathlib.Path(sys.argv[5]);bs=np.load(old);ns=np.load(new)
anchors=json.load(open(s/'calibration-review.json'))['candidate'];prior={x['id']:x for x in json.load(open(s/'balanced-review.json'))['regions']}
assert len(anchors)==len(prior)==17
def coords(H,W):return np.meshgrid(np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H)),(np.arange(W)+.5)*360/W-180,indexing='ij')
def result(z,anchor):
 l=z['land_fraction'];Y,X=coords(*l.shape);lo,la=anchor['lon_lat'];d=2500*np.arcsin(np.clip(np.sqrt(np.sin(np.radians(Y-la)/2)**2+np.cos(np.radians(Y))*np.cos(np.radians(la))*np.sin(np.radians(X-lo)/2)**2),0,1));m=(d<=anchor['radius_km'])&(l>=.5);assert m.any()
 def a(q):return float(np.average(q[m],weights=l[m]))
 p=[a(q) for q in z['precip']];t=[a(q) for q in z['temperature']]
 vals={'p':sum(p),'p_min':min(p),'warm':max(t),'cold':min(t),'summer_winter_ratio':p[1]/max(p[3],.1)}
 checks={k:v[0]<=vals[k]<=v[1] for k,v in prior[anchor['id']]['criteria'].items()}
 return {'cells':int(m.sum()),'values':vals,'checks':checks,'pass':all(checks.values()),'P_seasons_mm':p,'T_seasons_C':t}
rows=[]
for a in anchors:
 b=result(bs,a);n=result(ns,a);assert all(abs(b['values'][k]-prior[a['id']]['after'][k])<1e-7 for k in b['values']),a['id']
 rows.append({'id':a['id'],'name':a['name'],'criteria':prior[a['id']]['criteria'],'old':b,'new':n})
areg=np.load(territory)['territorial_index_candidate'];nL=ns['land_fraction'];H,W=nL.shape;sh=areg.shape;assert sh==(H*5,W*5)
five=[]
for code,ref in zip(range(175,180),['OMN','ARE','KWT','QAT','PSX']):
 m=areg==code;f=m.reshape(H,5,W,5).sum((1,3));sel=f>0
 five.append({'reference':ref,'grid_index':code,'native_cells':int(m.sum()),'coarse_cells':int(sel.sum()),'temperature_seasonal_C':[float(np.average(x[sel],weights=f[sel])) for x in ns['temperature']],'precip_column_seasonal_mm':[float(np.average(x[sel],weights=f[sel])) for x in ns['precip']],'note':'Coarse atmosphere column values weighted by the country footprint; not local terrain lapse-adjusted weather or available freshwater.'})
for k in ['land_fraction','ocean_fraction','inland_fraction']:
 assert np.all(np.isfinite(ns[k])) and np.all((ns[k]>=0)&(ns[k]<=1))
assert np.max(np.abs(ns['land_fraction']+ns['ocean_fraction']+ns['inland_fraction']-1))<1e-8
for key in ['temperature','precip','wind_e','wind_n','runoff_land_mm']:assert np.isfinite(ns[key]).all()
assert (ns['precip']>=0).all() and (ns['runoff_land_mm']>=0).all()
out.write_text(json.dumps({'source_old_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'source_new_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),'old_count':sum(x['old']['pass'] for x in rows),'new_count':sum(x['new']['pass'] for x in rows),'regressed':[x['id'] for x in rows if x['old']['pass'] and not x['new']['pass']],'regions':rows,'five_countries':five,'global_land_fraction_sum':float(nL.sum())},ensure_ascii=False,indent=2))
print('old/new pass',sum(x['old']['pass'] for x in rows),sum(x['new']['pass'] for x in rows))
