"""Partition exact coarse native-land fields to original owned fine cells and fixed crop subareas."""
from pathlib import Path
import numpy as np,csv,gzip,json,hashlib,os
P=Path(__file__).resolve().parent;W=P.parent
def rows(p):return list(csv.DictReader(gzip.open(p,'rt') if p.suffix=='.gz' else p.open()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(n,r):
 with (P/n).open('w',newline='') as f:
  d=csv.DictWriter(f,fieldnames=list(r[0]));d.writeheader();d.writerows(r)
pop=rows(W/'w132-country/country-177-water-demand-and-conditions.csv')
cells=[r for r in rows(W/'w132-country/new-five-cell-policy.csv.gz') if r['scenario']=='BASE']
assert len(cells)==len({r['cell_id'] for r in cells})==4043
assert len(pop)==177 and sum(int(r['migration_candidate_total']) for r in pop)==500_000_000
thermal=rows(W/'w137-food/thermal-input.csv')
old=np.load(W/'w137-hydro/source/climate-candidate.npz')
oldwater=np.load(W/'w134-hydro/source/seasonal-water.npz')
r=np.load(W/'w137-hydro/regional-snow-arrays.npz')
newpath=Path(os.environ.get('W138_ARRAY',str(W/'w138-hydro/moist-transport-land-arrays.npz')))
new=np.load(newpath) if newpath.exists() else None
lf=old['land_fraction'];den=np.maximum(lf.ravel(),1e-12)
AREA=4*np.pi*1250**2/4500000*1e6 # m2 fine-cell
seasons=['N_spring','N_summer','N_autumn','N_winter']
fields=['land_P','land_E','runoff','net_storage','snowfall','melt']
suffix=['P','E','R','delta','snowfall','melt']
oldfields={k:oldwater[k].reshape(4,-1)/den[None,:] for k in fields}
cases={}
def recovered(name):
 a={k:v.copy() for k,v in oldfields.items()};ind=r['indices']
 for k,s in zip(fields,suffix):a[k][:,ind]=r[name+'_regional_'+s+'_mm'].T
 return a
cases['W137_14d']=recovered('T_phase_and_melt_14d')
cases['W137_91d']=recovered('T_phase_and_melt_91_25d')
if new is not None:
 assert np.array_equal(new['land_fraction'],lf)
 print('new keys',new.files)
 for name in ['W137_baseline','legacy_transport_joint_land','saturation_transport_joint_land','saturation_transport_joint_land_refined']:
  if all(name+'_'+k in new.files for k in fields):
   cases[name]={k:new[name+'_'+k].reshape(4,-1)/den[None,:] for k in fields}
# partition each fine cell's plot portion uniformly across warm eligible cells; not actual parcel locations.
# Explicit planning sensitivities: joint scaling of all extensive water-cycle terms.
# Preserve P-E-R=storage delta; not new physical atmospheric solutions.
for tag,f in [('PLAN_DRY50',.5),('PLAN_DRY25',.25)]:
 cases[tag]={k:v*f for k,v in cases['W137_14d'].items()}
plotmap=[];output=[];checks=[]
for cid in ['P143','P144','P145','P146','P147']:
 cc=[x for x in cells if x['country_id']==cid];n=int(next(x for x in pop if x['country_id']==cid)['migration_candidate_total'])
 crop=float(next(x for x in thermal if x['country_id']==cid)['plot_area_ha'])*10000
 ids=np.array([int(x['cell_id']) for x in cc]);co=(ids//3000//5)*600+ids%3000//5
 elig=np.array([x['eligible6']=='1' and x['climate_warm_supported']=='1' for x in cc]);cropA=np.zeros(len(cc));cropA[elig]=crop/elig.sum()
 assert np.all(cropA<=AREA*.45) and np.isclose(cropA.sum(),crop)
 bgA=AREA-cropA
 for j,x in enumerate(cc):plotmap.append(dict(country_id=cid,cell_id=ids[j],coarse_cell_id=co[j],fine_area_m2=AREA,crop_area_m2=cropA[j],background_area_m2=bgA[j],warm_eligible=bool(elig[j]),actual_parcel_id=None))
 for name,data in cases.items():
  for s,season in enumerate(seasons):
   cvals={k:float(np.dot(data[k][s,co],cropA)/1000) for k in fields}
   bvals={k:float(np.dot(data[k][s,co],bgA)/1000) for k in fields}
   tot={k:cvals[k]+bvals[k] for k in fields}
   ec=cvals['land_P']-cvals['land_E']-cvals['runoff']-cvals['net_storage'];eb=bvals['land_P']-bvals['land_E']-bvals['runoff']-bvals['net_storage']
   assert abs(ec)<.02 and abs(eb)<5,(cid,name,season,ec,eb)
   output.append(dict(country_id=cid,climate=name,season=season,owned_cells=len(cc),country_area_m2=AREA*len(cc),crop_area_m2=crop,background_area_m2=bgA.sum(),**{'total_'+k+'_m3':tot[k] for k in fields},**{'crop_baseline_'+k+'_m3':cvals[k] for k in fields},**{'background_'+k+'_m3':bvals[k] for k in fields},crop_partition_residual_m3=ec,background_partition_residual_m3=eb,actual_parcel=None))
baseline=rows(W/'w137-hydro/country-seasonal-snowcoupling.csv');newcsv=Path(os.environ.get('W138_ROUTE',str(W/'w138-hydro/country-seasonal-moisture.csv')));newrows=rows(newcsv) if newcsv.exists() else []
recon=[]
for x in output:
 if x['climate'] in ('W137_14d','W137_91d'):
  oldcase='T_phase_and_melt_14d' if x['climate']=='W137_14d' else 'T_phase_and_melt_91_25d';src=baseline
 else:
  if not newrows or x['climate'].startswith('PLAN_'):continue
  oldcase=x['climate'];src=newrows
 ref=next(z for z in src if z['country_id']==x['country_id'] and z['season']==x['season'] and z['scenario']==oldcase)
 for key,refkey in [('land_P','land_P_m3'),('land_E','land_E_m3'),('runoff','generated_m3'),('net_storage','net_storage_m3')]:
  v=float(x['total_'+key+'_m3']);rv=float(ref[refkey]);res=v-rv
  assert abs(res)<=max(5,abs(rv)*1e-7),(x['country_id'],x['season'],key,res)
  recon.append(dict(country_id=x['country_id'],climate=x['climate'],season=x['season'],quantity=key,partition_m3=v,hydro_table_m3=rv,difference_m3=res))
put('partition-source-crosscheck.csv',recon)
put('plot-partition.csv',plotmap);put('field-partition-seasonal.csv',output)
print('partition',len(output),list(cases))
annual=[]
for cid in sorted(set(x['country_id'] for x in output)):
 for name in cases:
  rr=[x for x in output if x['country_id']==cid and x['climate']==name]
  z=rr[0];crop=z['crop_area_m2'];bg=z['background_area_m2']
  annual.append(dict(country_id=cid,climate=name,crop_area_ha=crop/10000,background_area_km2=bg/1e6,**{f'crop_baseline_{k}_mm_model_year':sum(x['crop_baseline_'+k+'_m3'] for x in rr)*1000/crop for k in fields},**{f'background_{k}_mm_model_year':sum(x['background_'+k+'_m3'] for x in rr)*1000/bg for k in fields},background_runoff_total_m3=sum(x['background_runoff_m3'] for x in rr),plot_runoff_excluded_m3=sum(x['crop_baseline_runoff_m3'] for x in rr),actual_capacity=None))
put('annual-field-depths.csv',annual)

(P/'partition-inputs.json').write_text(json.dumps(dict(new_array_path=str(newpath.relative_to(W)) if newpath.exists() else None,new_array_sha256=sha(newpath) if newpath.exists() else None,route_table_path=str(newcsv.relative_to(W)) if newcsv.exists() else None,route_table_sha256=sha(newcsv) if newcsv.exists() else None,climates=list(cases)),indent=2))
