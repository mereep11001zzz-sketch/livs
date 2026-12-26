from pathlib import Path
from physical_column import *
import json,csv,hashlib
from collections import defaultdict
P=Path(__file__).parent;src=Path('/tmp/livs-w110-shared'); Gpath=Path('/tmp/livs-w112-climate/G/climate-candidate.npz')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
checks={}
def test(key,cond):checks[key]=bool(cond);assert cond,key
# Deterministic synthetic profiles and budgets
test('sea_level_pressure_exact',float(pressure_ground(293.15,0))==P0)
p=pressure_ground(np.array([303.15,291.15,273.15,255.15]),np.array([0,2000,5000,8000]))
test('pressure_falls_with_height',np.all(np.diff(p)<0))
a=build_column(np.array([[25.,-30.],[5.,-30.]]),np.ones((2,2)),np.array([[0,0],[2000,8000.]]))
test('two_active_layers_positive',np.all(a['air_mass_kg_m2']>0) and np.all(a['capacity_mm']>0))
test('interfaces_above_ground',np.all(a['height_interfaces_m'][1:]>a['surface_height_m']) and np.all(np.diff(a['p_interfaces_Pa'],axis=0)<0))
test('mass_hydrostatic_closure',np.max(abs(a['air_mass_kg_m2'].sum(0)-.7*a['surface_pressure_Pa']/G))<1e-10)
mask=pressure_level_profile(np.array([0.,-32.]),np.array([2500.,8000.]))
test('buried_pressure_excluded',np.array_equal(mask['valid'][:,0],[False,False,True,True]) and not np.any(mask['valid'][:,1]) and np.all(np.isnan(mask['temperature_K'][~mask['valid']])))
test('saturation_temperature_monotone',np.all(np.diff(qsat(np.linspace(190,320,100),101325))>0))
test('liquid_vs_ice',float(qsat(263.15,101325,phase='liquid'))>float(qsat(263.15,101325,phase='ice')))
test('273K_vapour_pressure_611Pa',abs(float(saturation_vapour_pressure_Pa(273.15))-611.2)<1)
for f in [0.,.3,1.]:
 for excess in [-.5,0,1,15]:
  w=np.maximum(a['capacity_mm']+excess,0.)
  q=condense(w,a['capacity_mm'],a['air_mass_kg_m2'],a['temperature_K'],fraction=f)
  test('conserve_'+str(f)+'_'+str(excess),np.allclose(q['vapour_mm']+q['condensate_mm'],w,rtol=0,atol=2e-14) and (q['vapour_mm']>=0).all() and (q['condensate_mm']>=0).all())
  if excess<=0:test('no_subsat_rain_'+str(f)+'_'+str(excess),not np.any(q['condensate_mm']))
  if f==1:test('saturation_after_full_'+str(excess),(q['vapour_mm']<=a['capacity_mm']+1e-12).all())
  test('latent_positive_'+str(f)+'_'+str(excess),(q['latent_J_m2']>=0).all())
# Native mixed grid conservation with physically distinct subcolumns.
n=np.array([[0,2000],[0,6000.]])
land=n>0
b=build_column(np.array([[12.]]),np.array([[.5]]),np.array([[4000.]]),native_height_m=n,native_land=land,tland_C=np.array([[4.]]),tsea_C=np.array([[20.]]))
manual=[build_column([t],[1.],[z]) for t,z in [(20.,0),(16.,2000),(20.,0),(-8.,6000)]]
test('native_mixed_mass',np.allclose(b['air_mass_kg_m2'][:,0,0],np.mean([v['air_mass_kg_m2'][:,0] for v in manual],axis=0)))
test('native_mixed_capacity',np.allclose(b['capacity_mm'][:,0,0],np.mean([v['capacity_mm'][:,0] for v in manual],axis=0)))
# Reference W111 D exact native topology and height source.
Z=np.load(src/'elevation-candidate.npz');height=Z['height_m'].copy();i=np.load(src/'island-patch.npz');r0,r1,c0,c1=i['crop'];height[r0:r1,c0:c1]=i['height_m']
for fn in [src/'terrain-C-patch.npz',src/'L-from-C-height-patch.npz',Path('/tmp/livs-w111-terrain/D-from-L-height-patch.npz')]:
 pp=np.load(fn)
 if 'cell_id' in pp:height.ravel()[pp['cell_id']]=pp['height_m']
 else:height[pp['rows'],pp['cols']]=pp['height_m']
test('D_native_height_sha256',hashlib.sha256(height.tobytes()).hexdigest()=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff')
land=np.load(src/'combined-land-topology.npz')['landmask'];agg=lambda a:a.reshape(300,5,600,5).mean((1,3),dtype=np.float64);L=agg(land);h=agg(np.where(land,height,0))/np.maximum(L,1e-12)
with np.load(Gpath) as z:T,tland,tsea=[z[k] for k in ('temperature','land_temperature','sea_temperature')]
summ=[]; arrays=[]
# Native 25 columns x4 seasons actual, no hydrology simulation in this subtask.
for j in range(4):
 b=build_column(T[j],L,h,native_height_m=height,native_land=land,tland_C=tland[j],tsea_C=tsea[j])
 c=build_column(T[j],L,h)
 residual=np.max(abs(b['air_mass_kg_m2'].sum(0)-.7*b['surface_pressure_Pa']/G))
 test('D_native_mass_season_'+str(j),residual<1e-9)
 test('D_native_finite_season_'+str(j),all(np.isfinite(x).all() for x in b.values()))
 # actual full-column saturation adjustment of controlled synthetic initial vapour 1.1 times capacity; no rain model.
 vap=1.1*b['capacity_mm'];q=condense(vap,b['capacity_mm'],b['air_mass_kg_m2'],b['temperature_K'])
 res=float(np.max(abs(q['vapour_mm']+q['condensate_mm']-vap)))
 test('D_saturation_mass_season_'+str(j),res<1e-9)
 summ.append({'season':j,'surface_pressure_min_max_Pa':[float(b['surface_pressure_Pa'].min()),float(b['surface_pressure_Pa'].max())],'total_air_mass_kg_m2_cell_sum':float(b['air_mass_kg_m2'].sum()),'capacity_mm_cell_sum':float(b['capacity_mm'].sum()),'layer_capacity_minmax_mm':[[float(a.min()),float(a.max())] for a in b['capacity_mm']],'native_coarse_capacity_rmse_mm':float(np.sqrt(np.mean((b['capacity_mm']-c['capacity_mm'])**2))),'max_mass_residual_kg_m2':float(residual),'max_saturation_residual_mm':res,'synthetic_saturation_latent_sum_J_m2_cell':float(q['latent_J_m2'].sum()),'array_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in b.items()}})
 arrays.append(b)
 print('D season verified',j,summ[-1],flush=True)
# Point samples and real pressure profile comparison: IGRA adjacent 850->700/500 actual heights
raw=Path('/tmp/livs-w114-upper-igra/seasonal-climatology.csv'); rows=list(csv.DictReader(raw.open())); ix={(r['station_id'],r['season'],int(r['utc_hour']),int(r['pressure_hPa']),r['variable']):r for r in rows}
def get(s,j,h,p,k):
 r=ix.get((s,j,h,p,k));return float(r['mean']) if r and r['coverage_15_of_20_all_3_months']=='True' and r['mean'] not in ('','None','nan') else None
profiles=[]
for s in sorted({r['station_id'] for r in rows}):
 for j in ['MAM','JJA','SON','DJF']:
  for hr in [0,12]:
   aa=[get(s,j,hr,850,k) for k in ('T_C','GPH_m','q_gkg')]
   if any(x is None for x in aa):continue
   for high in [700,500]:
    bb=[get(s,j,hr,high,k) for k in ('T_C','GPH_m','q_gkg')]
    if any(x is None for x in bb) or bb[1]<=aa[1] or aa[2]<=0:continue
    obs_lo,obs_hi=aa[0]+273.15,bb[0]+273.15
    pred=obs_lo*(high/850)**K;dz=(obs_lo-pred)/GAMMA
    qlo=qsat(obs_lo,85000.,phase='liquid');qhi=qsat(obs_hi,high*100.,phase='liquid');qpred=qsat(pred,high*100.,phase='liquid')
    profiles.append(dict(station=s,season=j,hour=hr,high_hPa=high,obs_T850_K=obs_lo,obs_T_high_K=obs_hi,pred_T_high_K=float(pred),error_T_K=float(pred-obs_hi),obs_dz_m=bb[1]-aa[1],pred_dz_m=float(dz),error_dz_m=float(dz-(bb[1]-aa[1])),obs_q850_gkg=aa[2],obs_q_high_gkg=bb[2],obs_qratio=bb[2]/aa[2],obs_saturation_fraction_850=float(aa[2]/1000/qlo),obs_saturation_fraction_high=float(bb[2]/1000/qhi),constant_sat_fraction_qratio_proxy=float(qpred/qlo),scope='initialized actual 850 T; conditional dry lapse, not full absolute atmosphere; qsat liquid reference for comparative RH only; actual q ratio not forced'))
def metrics(rs):
 return {'n':len(rs),'station_count':len({r['station'] for r in rs}),'T_RMSE_K':float(np.sqrt(np.mean([r['error_T_K']**2 for r in rs]))),'dz_RMSE_m':float(np.sqrt(np.mean([r['error_dz_m']**2 for r in rs]))),'median_obs_qratio':float(np.median([r['obs_qratio'] for r in rs])),'median_constant_sat_fraction_qratio_proxy':float(np.median([r['constant_sat_fraction_qratio_proxy'] for r in rs]))}
profmetrics={str(high):metrics([r for r in profiles if r['high_hPa']==high]) for high in [700,500]}
# ERA5 single-year 850/700/500; thickness not directly observed; T conditional error and q ratio only
era=Path('/tmp/livs-w114-upper-reanalysis/seasonal-sample.json')
ed=json.loads(era.read_text());edrows=[]
for r in ed:
 for high in [700,500]:
  pred=r['t850']*(high/850)**K
  edrows.append({'site':r['site'],'season':r['season'],'high_hPa':high,'observed_T_K':r['t'+str(high)],'pred_T_K':float(pred),'error_T_K':float(pred-r['t'+str(high)]),'qratio_500_850':r['q500_q850_ratio'] if high==500 else None})
erametrics={str(high):{'n':sum(r['high_hPa']==high for r in edrows),'T_RMSE_K':float(np.sqrt(np.mean([r['error_T_K']**2 for r in edrows if r['high_hPa']==high])))} for high in [700,500]}
# exact compact sample at W113 fixed sites (even unusable site geometry status recorded; no relocation)
mapping=json.load(open('/tmp/livs-w113-root/reference-model-comparison.json'))['sites']; ids=np.array(sorted({int(r['coarse_cell_id']) for r in mapping if r['usable_land_point']}))
np.savez_compressed(P/'D-column-exact-samples.npz',coarse_cell_id=ids,**{key:np.stack([v[key].reshape((*v[key].shape[:-2],-1))[...,ids] for v in arrays]) for key in arrays[0]})
report={'status':'synthetic and actual D native static column; no climate simulation or adoption','checks':checks,'D_native_global':summ,'IGRA':{'metrics':profmetrics,'rows':profiles},'ERA5_2001':{'metrics':erametrics,'rows':edrows,'scope':'single-year source; all 23 original sites pressure masks at Earth surface unavailable; diagnostic only, not ground-verified profile'},'sources':{'IGRA':sha(raw),'ERA5':sha(era),'D_G_temperature':sha(Gpath),'physical_column':sha(P/'physical_column.py'),'freeze':sha(P/'design-freeze.json')},'sample_sha256':sha(P/'D-column-exact-samples.npz')}
(P/'column-review.json').write_text(json.dumps(report,indent=2))
print('checks',len(checks),'IGRA',profmetrics,'ERA5',erametrics,flush=True)
