import csv,json,hashlib,collections
from pathlib import Path
import numpy as np
from upper_model import features
p=Path(__file__).parent
ig=Path('/tmp/livs-w114-upper-igra/seasonal-climatology.csv')
raw=list(csv.DictReader(ig.open())); idx={(r['station_id'],r['season'],int(r['utc_hour']),int(r['pressure_hPa']),r['variable']):r for r in raw}
def get(s,j,h,lev,var):
 r=idx.get((s,j,h,lev,var));return float(r['mean']) if r and r['coverage_15_of_20_all_3_months']=='True' and r['mean'] not in ('','None','nan') else None
prof=[]
for s in sorted({r['station_id'] for r in raw}):
 for j in ['MAM','JJA','SON','DJF']:
  for h in [0,12]:
   for low,high in [(925,850),(850,700),(700,500),(850,500)]:
    a=[get(s,j,h,low,k) for k in ('T_C','q_gkg','GPH_m')];b=[get(s,j,h,high,k) for k in ('T_C','q_gkg','GPH_m')]
    if all(k is not None for k in a+b) and b[2]>a[2] and a[1]>0:
     dz=(b[2]-a[2])/1000
     prof.append(dict(station=s,season=j,hour=h,low=low,high=high,dz_km=dz,lapse_C_per_km=(b[0]-a[0])/dz,q_ratio=b[1]/a[1],low_q_gkg=a[1],high_q_gkg=b[1]))
sums={}
for low,high in [(925,850),(850,700),(700,500),(850,500)]:
 q=[r for r in prof if (r['low'],r['high'])==(low,high)]
 sums[f'{low}-{high}']={'n_station_season_hour':len(q),'station_count':len({r['station'] for r in q}),'p10_p50_p90':{k:np.percentile([r[k] for r in q],[10,50,90]).tolist() for k in ['dz_km','lapse_C_per_km','q_ratio']}}
# ERA5 sole year diagnostics, fixed W113 usable mapped low terrain D<1km (no new correspondence).
era=Path('/tmp/livs-w114-upper-reanalysis/seasonal-sample.json'); data=json.loads(era.read_text())
old=Path('/tmp/livs-w113-root/reference-model-comparison.json'); sites={r['id']:r for r in json.loads(old.read_text())['sites']}
g=Path('/tmp/livs-w112-climate/G');z=np.load(g/'climate-candidate.npz');u,v=z['wind_e'],z['wind_n'];zz=np.load(g/'layer-diagnostics.npz');ug,vg=zz['u_upper'],zz['v_upper']
f=np.load(p/'candidate-upper-fields.npz');ue,ve=f['u_upper'],f['v_upper']
seasons=['MAM','JJA','SON','DJF-calendar-year'];er=[];excluded={}
for r in data:
 s=sites.get(r['site'])
 if not s or not s['usable_land_point'] or s['D_terrain_m']>1000:
  excluded[r['site']]='unusable original W113 mapping or D terrain >1km; no replacement';continue
 y,x=divmod(s['coarse_cell_id'],600);j=seasons.index(r['season'])
 # Hypsometric dry-air thickness estimate using ERA5 monthly seasonal mean temperatures; moist correction not included.
 dz=287.05*((r['t850']+r['t700'])/2)/9.80665*np.log(850/700)/1000
 ref=np.array([r['u700']-r['u850'],r['v700']-r['v850']])/dz
 a=np.array([ug[j,y,x]-u[j,y,x],vg[j,y,x]-v[j,y,x]]);b=np.array([ue[j,y,x]-u[j,y,x],ve[j,y,x]-v[j,y,x]])
 er.append({'site':r['site'],'season':r['season'],'D_height_m':s['D_terrain_m'],'ref_dz_est_km':float(dz),'ref_gradient':ref.tolist(),'G':a.tolist(),'U':[0,0],'candidate':b.tolist()})
scores={}
for name in ['G','U','candidate']:
 per=collections.defaultdict(list);sign=[]
 for r in er:
  per[r['site']].append(np.sum((np.array(r[name])-r['ref_gradient'])**2))
  # no direction for zero; only magnitude >=0.1 in observed & model
  if abs(r['ref_gradient'][0])>=.1 and abs(r[name][0])>=.1:sign.append(np.sign(r['ref_gradient'][0])==np.sign(r[name][0]))
 scores[name]={'site_weighted_vector_rmse':float(np.sqrt(np.mean([np.mean(v) for v in per.values()]))),'zonal_sign_agree':int(sum(sign)),'zonal_sign_eligible':len(sign)}
# synthetic constant and longitude periodic rotation: model-defined common regularization, not geographic fit.
X,Y=np.meshgrid((np.arange(600)+.5)*.6-180,np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300)));zero=np.zeros_like(X);one=np.ones_like(X);T=10*np.cos(np.radians(Y))+7*np.sin(np.radians(X))*np.cos(np.radians(Y))
f0=features(X,Y,one,zero,zero,zero,zero,zero,zero)
test0=bool(np.allclose(f0[2],0,atol=1e-13) and np.allclose(f0[3],0,atol=1e-13))
a=features(X,Y,one,zero,T,zero,zero,zero,zero)
bb=features(X,Y,one,zero,np.roll(T,17,axis=1),zero,zero,zero,zero)
testrot=bool(max(np.max(abs(np.roll(a[k],17,axis=1)-bb[k])) for k in [2,3])<1e-12)
assert test0 and testrot
report={'IGRA':{'profiles':prof,'summary':sums,'note':'Coverage-qualified rows with geopotential height; not equal-spaced. q ratio is specific humidity not layer grid-column mass or saturation capacity.'},'ERA5':{'scope':'2001 single year diagnostic only; W113 usable D<=1000m pairs, Earth pressure surface not separately masked; dry hypsometric thickness estimate; not used in fit or approval. Proxy-gradient RMSE not absolute pressure-level wind error.','included':sorted({r['site'] for r in er}),'excluded':excluded,'rows':er,'scores':scores},'synthetic_checks':{'constant_T_no_balanced_shear':test0,'longitude_roll17_periodic':testrot},'source_hashes':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in [ig,era,old,p/'candidate-upper-fields.npz']}}
(p/'diagnostics-review.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'IGRA':sums,'ERA5':scores,'sites':report['ERA5']['included'],'tests':report['synthetic_checks']},indent=2))
