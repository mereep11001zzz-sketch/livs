"""Factorial terrain/wind controls on W109 L; independent readback and 22-country/site metrics.
Usage SOURCE_DIR BASE_CLIMATE OUT_DIR name:case-dir ... ."""
import sys,pathlib,json,hashlib,numpy as np
s,b,o=map(pathlib.Path,sys.argv[1:4]);o.mkdir(parents=True,exist_ok=True);cases={x.split(':',1)[0]:pathlib.Path(x.split(':',1)[1]) for x in sys.argv[4:]}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
baseline=np.load(b);j0=json.load(open(s/'L-review.json'));assert sha(b)==j0['output_sha256']
anchors=json.load(open(s/'calibration-review.json'))['candidate'];prior={x['id']:x for x in json.load(open(s/'balanced-review.json'))['regions']};assert len(anchors)==len(prior)==17
a=np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate'];w=np.load(s/'elevation-candidate.npz');h=w['height_m'].copy();isle=np.load(s/'island-patch.npz');r0,r1,c0,c1=isle['crop'];h[r0:r1,c0:c1]=isle['height_m'];p=np.load(s/'terrain-C-patch.npz');h[p['rows'],p['cols']]=p['height_m'];q=np.load(s/'L-from-C-height-patch.npz');h.ravel()[q['cell_id']]=q['height_m'];assert hashlib.sha256(h.tobytes()).hexdigest()==j0['native_height_sha256']
L=baseline['land_fraction'];H,W=L.shape;Y,X=np.meshgrid(np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H)),(np.arange(W)+.5)*360/W-180,indexing='ij')
sites=[]
for r in anchors:
 lo,la=r['lon_lat'];d=2500*np.arcsin(np.clip(np.sqrt(np.sin(np.radians(Y-la)/2)**2+np.cos(np.radians(Y))*np.cos(np.radians(la))*np.sin(np.radians(X-lo)/2)**2),0,1));m=(d<=r['radius_km'])&(L>=.5);sites.append((r,m))
five=[]
for i,ref in enumerate(['OMN','ARE','KWT','QAT','PSX']):
 y,x=np.where(a==175+i);assert len(y)>0;five.append((ref,y,x,h[y,x]))
rows=[];checks={}
def ck(k,v):checks[k]=bool(v);assert v,k
def summarize(name,z,j,path):
 ck(name+'_native_height_expected', (j['native_height_sha256']==j0['native_height_sha256']) == (name in ('W109-L','W')))
 ck(name+'_all_masks_equal',all(np.array_equal(z[k],baseline[k]) for k in ['land_fraction','ocean_fraction','inland_fraction']))
 ck(name+'_sea_temperature_same',np.array_equal(z['sea_temperature'],baseline['sea_temperature']))
 if name in ('W109-L','W'):ck(name+'_same_thermal',all(np.array_equal(z[k],baseline[k]) for k in ['temperature','land_temperature']))
 ck(name+'_all_finite_nonnegative_precip',np.isfinite(z['precip']).all() and (z['precip']>=0).all())
 ck(name+'_mass_12',len(j['mass_checks'])==12 and max(j['maximum_atmosphere_residual_mm_cell'],j['maximum_land_residual_mm_cell'],j['maximum_precip_partition_residual_mm_cell'])<1e-6)
 ck(name+'_same_held_sources',all(j['source_hashes'][k]==v for k,v in j0['source_hashes'].items() if k not in ['current_ocean_candidate','old_W58','preferred_height_input']))
 stats=[]
 for r,m in sites:
  p=[float(np.average(v[m],weights=L[m])) for v in z['precip']];t=[float(np.average(v[m],weights=L[m])) for v in z['temperature']]
  vals={'p':sum(p),'p_min':min(p),'warm':max(t),'cold':min(t),'summer_winter_ratio':p[1]/max(p[3],.1)}
  gate={k:lo<=vals[k]<=hi for k,(lo,hi) in prior[r['id']]['criteria'].items()};stats.append({'id':r['id'],'name':r['name'],'criteria':prior[r['id']]['criteria'],'P_seasons_mm':p,'T_seasons_C':t,'values':vals,'checks':gate,'pass':all(gate.values())})
 ck(name+'_old_region_count_matches',sum(x['pass'] for x in stats)==j['new_region_pass'])
 countries=[]
 for ref,y,x,zv in five:
  p=z['precip'][:,y//5,x//5];t=z['land_temperature'][:,y//5,x//5];low=zv<300
  countries.append({'reference':ref,'cells':len(y),'mean_P_mm_model_year':float(p.sum(0).mean()),'mean_P_season':p.mean(1).tolist(),'land_T_coarse_season':t.mean(1).tolist(),'fixed_L_lowland_cells':int(low.sum()),'lowland_P_mm_model_year':float(p[:,low].sum(0).mean()) if low.any() else None,'upland_P_mm_model_year':float(p[:,~low].sum(0).mean()) if (~low).any() else None,'model_runoff_land_mm_mean':float(z['runoff_land_mm'][y//5,x//5].mean())})
 ck(name+'_all_new_country_means',all(abs(r['mean_P_mm_model_year']-sum(next(q for q in j['new_countries'] if q['reference']==r['reference'])['mean_precip_mm']))<1e-7 for r in countries))
 return {'case':name,'controls':j.get('controls',{}),'full_output_SHA256':sha(path),'old17_pass':sum(x['pass'] for x in stats),'old17_failed':[x['id'] for x in stats if not x['pass']],'five_contrasts_pass':j['new_contrast_pass'],'old17':stats,'new5':countries,'global_model_year_precip_mean_land':float(np.sum(z['precip'].sum(0)*L)/np.sum(L))}
rows.append(summarize('W109-L',baseline,j0,b))
for name,path in cases.items():
 j=json.load(open(path/'review.json'));q=path/'climate-candidate.npz';assert j['output_sha256']==sha(q)
 rows.append(summarize(name,np.load(q),j,q))
by={x['case']:x for x in rows};base={x['reference']:x['mean_P_mm_model_year'] for x in rows[0]['new5']}
for r in rows:
 for x in r['new5']:x['delta_from_L_mm']=x['mean_P_mm_model_year']-base[x['reference']]
factorial=[]
if {'W','D','DW'}<=set(by):
 for ref in base:
  v=lambda name:next(r['mean_P_mm_model_year'] for r in by[name]['new5'] if r['reference']==ref)
  factorial.append({'reference':ref,'terrain_delta':v('D')-base[ref],'wind_delta':v('W')-base[ref],'combined_delta':v('DW')-base[ref],'interaction_mm':v('DW')-v('D')-v('W')+base[ref]})
if {'W','D','DW'}<=set(cases):
 d=np.load(cases['D']/'climate-candidate.npz');dw=np.load(cases['DW']/'climate-candidate.npz')
 ck('D_DW_identical_thermal',all(np.array_equal(d[k],dw[k]) for k in ['temperature','land_temperature','sea_temperature']))
 ck('D_DW_identical_native_height',json.load(open(cases['D']/'review.json'))['native_height_sha256']==json.load(open(cases['DW']/'review.json'))['native_height_sha256'])
 ck('W_D_DW_ocean_input_same',len({json.load(open(cases[x]/'review.json'))['source_hashes']['current_ocean_candidate'] for x in ('W','D','DW')})==1)
json.dump({'checks':checks,'independent_check_count':len(checks),'all_pass':all(checks.values()),'cases':rows,'factorial':factorial},open(o/'factorial-comparison.json','w'),ensure_ascii=False,indent=2)
print([(r['case'],r['old17_pass'],r['five_contrasts_pass'],[(x['reference'],round(x['mean_P_mm_model_year'])) for x in r['new5']]) for r in rows])
