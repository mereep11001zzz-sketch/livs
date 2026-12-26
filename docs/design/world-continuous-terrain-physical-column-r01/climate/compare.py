import json,hashlib,sys,pathlib,numpy as np
P=pathlib.Path;root=P(sys.argv[1]);src=P(sys.argv[2]);out=root/'comparison';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest();ah=lambda a:hashlib.sha256(np.asarray(a).tobytes()).hexdigest()
dirs={'G':P('/tmp/livs-w112-climate/G'),'H':P('/tmp/livs-w115-climate/H'),'F':root/'F','P':root/'P','PF':root/'PF'}
r={};cases={};data=[];physical_samples=[];siteids=[]
land0=np.load(src/'elevation-candidate.npz')['landmask'];z=np.load(src/'island-patch.npz');a,b,c,d=z['crop'];land0[a:b,c:d]=z['landmask']
land=np.load(src/'combined-land-topology.npz')['landmask'];rows,cols=np.where(land&~land0);cy,cx=rows//5,cols//5;assert len(rows)==31755
uu=np.unique(cy*600+cx);uy,ux=np.divmod(uu,600)
basefields=['temperature','land_temperature','sea_temperature','wind_e','wind_n','land_fraction','ocean_fraction','inland_fraction']
for k,p in dirs.items():
 j=json.load(open(p/'review.json'));r[k]=j;z=np.load(p/'climate-candidate.npz');assert j['output_sha256']==sha(p/'climate-candidate.npz');assert len(z.files)==21
 hashes={n:ah(z[n])for n in z.files};Pp=z['precip'];lf=z['land_fraction'];annual=Pp.sum(0)
 c={'source_climate_sha256':j['output_sha256'],'native_height_sha256':j['native_height_sha256'],'climate_decoded_hashes':hashes,'old17_pass_raw':j['new_region_pass'],'old5_pass_raw':j['new_contrast_pass'],'year3_mean_land_precip_raw':float((annual*lf).sum()/lf.sum()),'year3_mean_ocean_precip_raw':float((annual*z['ocean_fraction']).sum()/z['ocean_fraction'].sum()),'country_mean_P_raw':{q['reference']:sum(q['mean_precip_mm'])for q in j['new_countries']},'fixed_region_failures':[x['id']for x in j['new_regions']if not x['passed']],'steps_per_season':j['season_steps'],'model_years':j['model_years']}
 assert j['model_years']==3 and len(j['mass_checks'])==12
 data.append({'annual':annual.astype('f4'),'seasonal_native':Pp[:,cy,cx]})
 if k in ['P','PF']:
  q=np.load(p/'physical-column-diagnostics.npz');assert sha(p/'physical-column-diagnostics.npz')==j['physical_column_sha256']
  dg={n:q[n]for n in q.files};ps=dg['surface_pressure_Pa'];pi=dg['p_interfaces_Pa'];m=dg['air_mass_kg_m2'];cap=dg['capacity_mm'];qs=dg['qsat_kgkg'];he=dg['height_interfaces_m'];qi=dg['vapour_initial'];qf=dg['vapour_final']
  assert np.all(m>0) and np.all(cap>0) and np.all(qf>=0) and np.all(np.diff(he,axis=1)>0) and np.all(np.diff(pi,axis=1)<0)
  mass_err=float(np.max(np.abs(m-(pi[:,:-1]-pi[:,1:])/9.80665)));cap_err=float(np.max(np.abs(cap-qs*m)));sat=float(np.max(qf/cap));rain_err=float(np.max(np.abs(dg['lo_cond']+dg['hi_cond']-dg['virga']-Pp)))
  assert mass_err<1e-8 and cap_err<1e-8 and sat<=1+1e-10 and rain_err<1e-8
  assert np.array_equal(qf[:-1],qi[1:])
  balance=[]
  for i in range(4):
   sm=lambda n:float(dg[n][i].sum());up,down,lo,hi,vir=[sm(n)for n in ['exchange_up','exchange_down','lo_cond','hi_cond','virga']]
   ev=float(z['ocean_E'][i].sum()+z['land_E'][i].sum());aa=ev-up+down-lo+vir-(float(qf[i,0].sum())-float(qi[i,0].sum()));bb=up-down-hi-(float(qf[i,1].sum())-float(qi[i,1].sum()))
   assert max(abs(aa),abs(bb))<1e-5
   balance.append({'season':i,'lower_vapour_residual_mm_cell':aa,'upper_vapour_residual_mm_cell':bb})
  c.update({'physical_file_sha256':j['physical_column_sha256'],'pressure_mass_independent_error_kg_m2':mass_err,'capacity_independent_error_mm':cap_err,'max_final_relative_saturation':sat,'rain_partition_independent_error_mm':rain_err,'layer_water_balance_recomputed':balance,'physical_array_hashes':j['physical_diagnostic_arrays'],'dry_air_continuity_diagnostic':j['column_fields'],'annualized_365d_diagnostic_old17':j['normalized_diagnostic_not_gate']['old17_pass_diagnostic'],'annualized_365d_diagnostic_old5':j['normalized_diagnostic_not_gate']['old5_pass_diagnostic'],'country_365d_equivalent_not_game_year':{q['reference']:q['annual_365d_equiv_precip']for q in j['new_countries']}})
  samples={}
  for n,v in dg.items():samples[n]=v[...,uy,ux]
  physical_samples.append(samples)
 cases[k]=c
# Same geometry and exact prescribed thermal/lower wind/masks. Upper forcing saved source hashes separately.
for a,b in [('G','P'),('F','PF')]:
 assert cases[a]['native_height_sha256']==cases[b]['native_height_sha256']
 for n in basefields:assert cases[a]['climate_decoded_hashes'][n]==cases[b]['climate_decoded_hashes'][n],(a,b,n)
for a in ['F','P','PF']:
 for n in ['land_fraction','ocean_fraction','inland_fraction','sea_temperature']:assert cases[a]['climate_decoded_hashes'][n]==cases['G']['climate_decoded_hashes'][n]
assert cases['F']['native_height_sha256']!=cases['G']['native_height_sha256']
for k in ['F','P','PF']:
 (out/(k+'-review.json')).write_text(json.dumps(r[k],ensure_ascii=False,indent=2)+'\n')
# Compact exact restored-native precipitation and unique restored coarse column samples; annual maps float32.
p=out/'comparison-climate.npz';np.savez_compressed(p,case=np.array(list(dirs)),rows=rows.astype('i2'),cols=cols.astype('i2'),annual_raw_float32=np.stack([v['annual']for v in data]),native_seasons_raw=np.stack([v['seasonal_native']for v in data]))
s=out/'comparison-physical-samples.npz';np.savez_compressed(s,case=np.array(['P','PF']),rows=uy.astype('i2'),cols=ux.astype('i2'),**{n:np.stack([v[n]for v in physical_samples])for n in physical_samples[0]})
report={'scope':'F legacy-G geometry comparison and physical P→PF same-clock comparison. Legacy raw units and 56day physical units are not directly calibrated; legacy gates only traceability. No climate or game adoption.','cases':cases,'forcing_isolation_exact':True,'files':{x.name:{'sha256':sha(x),'bytes':x.stat().st_size}for x in [p,s]}}
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:{'17':v['old17_pass_raw'],'5':v['old5_pass_raw'],'countries':v['country_mean_P_raw'],'p95_air':([q['prescribed_air_mass_continuity_relative_abs_p50_p95_p99_max'][1]for q in v['dry_air_continuity_diagnostic']]if 'dry_air_continuity_diagnostic'in v else None)}for k,v in cases.items()},ensure_ascii=False))
