import sys,json,csv,hashlib,collections
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear
from upper_model import features,build_upper
P=Path(__file__).parent;src=Path('/tmp/livs-w110-shared');raw=Path('/tmp/livs-w114-upper-igra/seasonal-climatology.csv');mapfile=Path('/tmp/livs-w114-root/vertical-reference-comparison.json')
G=Path('/tmp/livs-w112-climate/G');D=Path('/tmp/livs-w111-climate/D')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
Z=np.load(src/'elevation-candidate.npz');height=Z['height_m'].copy();i=np.load(src/'island-patch.npz');a,b,c,d=i['crop'];height[a:b,c:d]=i['height_m']
for fn in [src/'terrain-C-patch.npz',src/'L-from-C-height-patch.npz',Path('/tmp/livs-w111-terrain/D-from-L-height-patch.npz')]:
 p=np.load(fn)
 if 'cell_id' in p:height.ravel()[p['cell_id']]=p['height_m']
 else:height[p['rows'],p['cols']]=p['height_m']
assert hashlib.sha256(height.tobytes()).hexdigest()=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
land=np.load(src/'combined-land-topology.npz')['landmask'];agg=lambda a:a.reshape(300,5,600,5).mean((1,3),dtype=np.float64)
L=agg(land);h=agg(np.where(land,height,0))/np.maximum(L,1e-12)
X,Y=np.meshgrid((np.arange(600)+.5)*360/600-180,np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300)))
with np.load(G/'climate-candidate.npz') as z: u,v,T,tland,tsea=[z[k] for k in ['wind_e','wind_n','temperature','land_temperature','sea_temperature']]
with np.load(G/'layer-diagnostics.npz') as z:ug,vg=z['u_upper'],z['v_upper']
feat=[features(X,Y,L,h,T[j],u[j],v[j],ug[j],vg[j]) for j in range(4)]
obs=list(csv.DictReader(raw.open()));index={(r['station_id'],r['season'],int(r['utc_hour']),int(r['pressure_hPa']),r['variable']):r for r in obs}
maps={r['station_id']:r for r in json.loads(mapfile.read_text())['data']}
freeze=json.loads((P/'design-freeze.json').read_text()); seasons=['MAM','JJA','SON','DJF'];rows=[]
def get(s,j,h,p,k):
 r=index.get((s,j,h,p,k))
 return float(r['mean']) if r and r['coverage_15_of_20_all_3_months']=='True' and r['mean'] not in ('','None','nan') else None
for s in freeze['train']+freeze['holdout']:
 m=maps[s]; assert m['livs_point_usable']; y,x=divmod(m['livs_coarse_cell_id'],600)
 for j,season in enumerate(seasons):
  pieces=[]; therm=[]
  for hour in (0,12):
   a=[get(s,season,hour,850,n) for n in ('U_ms','V_ms','GPH_m')];b=[get(s,season,hour,700,n) for n in ('U_ms','V_ms','GPH_m')]
   if all(k is not None for k in a+b) and b[2]>a[2]:
    dz=(b[2]-a[2])/1000; pieces.append([(b[0]-a[0])/dz,(b[1]-a[1])/dz])
   a=[get(s,season,hour,850,n) for n in ('T_C','q_gkg','GPH_m')];b=[get(s,season,hour,700,n) for n in ('T_C','q_gkg','GPH_m')]
   if all(k is not None for k in a+b) and b[2]>a[2] and a[1]>0:therm.append([(b[0]-a[0])/((b[2]-a[2])/1000),b[1]/a[1]])
  if pieces:
   du,dv,tu,tv=[float(a[y,x]) for a in feat[j]]
   rows.append({'station':s,'label':m['label'],'set':'train' if s in freeze['train'] else 'holdout','season':season,'cell':[y,x],'n_hours':len(pieces),'observed_gradient':np.mean(pieces,axis=0).tolist(),'G_delta':[du,dv],'thermal':[tu,tv],'thermo_lapse_C_per_km_qratio_700_850':np.mean(therm,axis=0).tolist() if therm else None})
cnt=collections.Counter(r['station'] for r in rows if r['set']=='train');A=[];B=[]
for r in rows:
 if r['set']!='train':continue
 w=1/np.sqrt(cnt[r['station']]);A.extend((np.array([r['G_delta'],r['thermal']]).T*w).tolist());B.extend((np.array(r['observed_gradient'])*w).tolist())
ans=lsq_linear(A,B,bounds=([0,0],[1,2]),tol=1e-12); assert ans.success
a,b=ans.x; fit={'coefficients_alpha_beta':ans.x.tolist(),'status':'frozen training only; no precipitation target','n_train_station_seasons':sum(r['set']=='train' for r in rows),'n_holdout_station_seasons':sum(r['set']=='holdout' for r in rows),'source_sha':{'IGRA':sha(raw),'W114_mapping':sha(mapfile),'G_climate':sha(G/'climate-candidate.npz'),'G_layer':sha(G/'layer-diagnostics.npz'),'design':sha(P/'design-freeze.json')}}
(P/'upper-fit.json').write_text(json.dumps(fit,indent=2))
for r in rows:r['candidate_delta']=(a*np.array(r['G_delta'])+b*np.array(r['thermal'])).tolist();r['U_delta']=[0.,0.]
report={'fit':fit,'rows':rows,'scope':'norm of vector shear per km difference, proxy scaling comparison only; 850-700 never defined as G/U pressure-level, holdout held from coefficient fitting','sets':{}}
for part in ['train','holdout']:
 q=[r for r in rows if r['set']==part];report['sets'][part]={}
 for candidate in ['G_delta','U_delta','candidate_delta']:
  per=collections.defaultdict(list)
  for r in q:per[r['station']].append(float(np.sum((np.array(r[candidate])-r['observed_gradient'])**2)))
  report['sets'][part][candidate]={'station_weighted_vector_rmse':float(np.sqrt(np.mean([np.mean(v) for v in per.values()]))),'by_station_rmse':{k:float(np.sqrt(np.mean(v))) for k,v in per.items()}}
(P/'fit-review.json').write_text(json.dumps(report,indent=2))
out=[build_upper(j,X,Y,L,h,tland[j],tsea[j],T[j],u[j],v[j],ug[j],vg[j]) for j in range(4)]
np.savez_compressed(P/'candidate-upper-fields.npz',u_upper=np.stack([d['u_upper'] for d in out]),v_upper=np.stack([d['v_upper'] for d in out]))
print(json.dumps({'fit':fit,'sets':report['sets'],'diagnostics':[d['diagnostic'] for d in out]},indent=2))
