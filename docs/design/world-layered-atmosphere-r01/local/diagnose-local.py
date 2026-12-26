#!/usr/bin/env python3
"""Actual L/D local fields using WORLD111 archived D/L thermal winds, no climate solves."""
import numpy as np,json,hashlib,sys
from pathlib import Path
from local_model import build_local_fields,EXCHANGE_CAP,COOLING_CAP_C,_ocean_from_land
S,T,B,C,G,O,Wk=map(Path,sys.argv[1:8]);O.mkdir(exist_ok=True,parents=True);Wk.mkdir(exist_ok=True,parents=True)
H,W=1500,3000;CH,CW=300,600;R=1250.
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
w=np.load(S/'elevation-candidate.npz');l=w['height_m'].copy();p=np.load(S/'island-patch.npz');a,b,c,d=p['crop'];l[a:b,c:d]=p['height_m'];p=np.load(S/'terrain-C-patch.npz');l[p['rows'],p['cols']]=p['height_m'];p=np.load(S/'L-from-C-height-patch.npz');l.ravel()[p['cell_id']]=p['height_m']
t=np.load(S/'combined-land-topology.npz');land=t['landmask'];sea=t['largest_ocean_4near'];p=np.load(T/'D-from-L-height-patch.npz');D=l.copy();D.ravel()[p['cell_id']]=p['height_m']
terrain=json.load(open(T/'terrain-review.json'));assert sha(l)==terrain['native_height_hashes']['L'] and sha(D)==terrain['native_height_hashes']['D']
geo=json.load(open(G/'transect-geometry.json'));assert geo['native_height_sha256']==sha(l)
results={};allfields={};hgeom={};coarse_L=land.reshape(CH,5,CW,5).mean((1,3));coarse_O=sea.reshape(CH,5,CW,5).mean((1,3))
assert np.array_equal(_ocean_from_land(land,coarse_O,5,5),sea)
def q(v):
 return {'n':int(v.size),'min':float(v.min()),'p50':float(np.median(v)),'p95':float(np.percentile(v,95)),'max':float(v.max()),'mean':float(v.mean())}
for mode,z,root in [('L',l,B),('D',D,C)]:
 rev=json.load(open(root/'review.json')) if (root/'review.json').exists() else json.load(open(S/'L-review.json'))
 arc=root/'climate-candidate.npz';assert fh(arc)==rev['output_sha256'];assert sha(z)==rev['native_height_sha256']
 c=np.load(arc);assert np.array_equal(c['land_fraction'],coarse_L) and np.array_equal(c['ocean_fraction'],coarse_O)
 h=np.where(land,z,0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(coarse_L,1e-12);hgeom[mode]=h
 fields={'lift':[],'lee':[],'cooling':[]}
 for k in range(4):
  a=build_local_fields(z,land,coarse_L,coarse_O,h,c['land_temperature'][k],c['sea_temperature'][k],c['wind_e'][k],c['wind_n'][k],R)
  for key,v in a.items():fields[key].append(v)
  print(mode,'season',k,'global ranges',[(key,float(v.min()),float(v.max())) for key,v in a.items()],flush=True)
 f={k:np.stack(v) for k,v in fields.items()};allfields[mode]=f
 assert (f['lift']>=0).all() and (f['lift']<=EXCHANGE_CAP).all() and (f['lee']>=0).all() and (f['lee']<=EXCHANGE_CAP).all() and (f['cooling']<=1e-12).all() and (f['cooling']>=-COOLING_CAP_C-1e-12).all()
 assert all(np.all(v[:,coarse_L==0]==0) for v in f.values())
 np.savez_compressed(Wk/(mode+'-local-full.npz'),**f)
 results[mode]={'native_height_sha256':sha(z),'input_climate_sha256':fh(arc),'fixed_thermal_wind_sha256':{k:sha(c[k]) for k in ['land_temperature','sea_temperature','wind_e','wind_n']},'fields_sha256':{k:sha(v) for k,v in f.items()},'global_nonzero_land_blocks_by_season':{k:[int(np.count_nonzero(np.abs(v[j])>1e-12)) for j in range(4)] for k,v in f.items()},'global_land_field_stats':{k:[q(v[j][coarse_L>0]) for j in range(4)] for k,v in f.items()}}
# Actual fixed geography; assess representative block averages without political masks.
tran={}
for name,g in geo['groups'].items():
 samples=[]
 for v in g['samples']:
  y,x=v['coarse_row'],v['coarse_col']
  samples.append({'native_cell_id':v['native_cell_id'],'distance_along_km':v['distance_along_km'],'medium':v['medium'],'L_height_m':v['height_m'],'D_height_m':int(D.ravel()[v['native_cell_id']]) if v['medium']!='inland_water' else None,'coarse_row':y,'coarse_col':x,'L':{k:f[:,y,x].tolist() for k,f in allfields['L'].items()},'D':{k:f[:,y,x].tolist() for k,f in allfields['D'].items()}})
 pairs=np.unique([v['coarse_row']*CW+v['coarse_col'] for v in g['samples'] if v['medium']=='land']);yy,xx=np.divmod(pairs,CW)
 tran[name]={'distinct_land_climate_blocks':len(pairs),'mean_fields_per_season':{mode:{k:f[:,yy,xx].mean(1).tolist() for k,f in allfields[mode].items()} for mode in ['L','D']},'samples':samples}
# Compact actual regional local fields, no runtime solve.
lon=(np.arange(CW)+.5)*360/CW-180;lat=np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH))
yy,xx=np.where((lon[None,:]>10)&(lon[None,:]<65)&(lat[:,None]>0)&(lat[:,None]<45))
outs={'coarse_row':yy.astype('i2'),'coarse_col':xx.astype('i2'),'coarse_land_fraction':coarse_L[yy,xx],'coarse_ocean_fraction':coarse_O[yy,xx]}
for mode,fields in allfields.items():
 outs[mode+'_mean_land_height_m']=hgeom[mode][yy,xx]
 for k,v in fields.items():outs[mode+'_'+k]=v[:,yy,xx]
np.savez_compressed(O/'regional-local-fields.npz',**outs)
report={'status':'local geometry/air coupling diagnostic using frozen W111 L and D input fields; no simulated new rainfall or upper/lower column budget','module_sha256':fh(Path(__file__).with_name('local_model.py')),'native_land_sha256':sha(land),'native_ocean_reconstructed_exact':True,'native_ocean_sha256':sha(sea),'cold_marine_term_is_temperature_only':True,'L_and_D_actual_fields':results,'transects':tran,'regional_npz_sha256':fh(O/'regional-local-fields.npz')}
(O/'actual-local-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
