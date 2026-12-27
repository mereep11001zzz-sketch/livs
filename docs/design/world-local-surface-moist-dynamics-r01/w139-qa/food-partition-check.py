F=ROOT/'w139-food'
if (F/'plot-partition.csv').exists():
 Pmap=rows(F/'plot-partition.csv');Fmap=rows(F/'field-partition-seasonal.csv');orig={int(r['cell_id']):r for r in rows(ROOT/'w132-country/new-five-cell-policy.csv.gz') if r['scenario']=='BASE'}
 ck('food exact 4043 original cells',len(Pmap)==len(set(int(r['cell_id']) for r in Pmap))==4043 and set(int(r['cell_id']) for r in Pmap)==set(orig))
 A=4*np.pi*1250**2/4500000*1e6
 plot={}
 for x in Pmap:
  k=int(x['cell_id']);p=orig[k];co=k//3000//5*600+k%3000//5;area=float(x['crop_area_m2']);bg=float(x['background_area_m2'])
  ck('food plot owner/area '+str(k),x['country_id']==p['country_id'] and int(x['coarse_cell_id'])==co and abs(float(x['fine_area_m2'])-A)<1e-8 and abs(area+bg-A)<1e-8 and area>=0 and area<=A*.45+1e-8 and (area<1e-8 or (p['eligible6']=='1' and p['climate_warm_supported']=='1')) and x['actual_parcel_id']=='')
  plot.setdefault(x['country_id'],[]).append(x)
 old=np.load(ROOT/'w134-hydro/source/seasonal-water.npz');n=np.load(ROOT/'w137-hydro/regional-snow-arrays.npz');lf=old['land_fraction'].ravel()
 oldfields={'land_P':'P','land_E':'E','runoff':'R','net_storage':'delta'}
 data={}
 for name,src in [('W137_14d','T_phase_and_melt_14d'),('W137_91d','T_phase_and_melt_91_25d')]:
  dd={}
  for k,v in oldfields.items():
   arr=np.divide(old[k].reshape(4,-1),lf[None,:],out=np.zeros((4,len(lf))),where=lf[None,:]>0);arr[:,n['indices']]=n[src+'_regional_'+v+'_mm'].T;dd[k]=arr
  data[name]=dd
 p=ROOT/read(F/'partition-inputs.json')['new_array_path'] if (F/'partition-inputs.json').exists() and read(F/'partition-inputs.json').get('new_array_path') else ROOT/'w138-hydro/moist-transport-land-arrays.npz'
 if (F/'partition-inputs.json').exists() and read(F/'partition-inputs.json').get('new_array_sha256'):ck('food exact stable snapshot',sha(p)==read(F/'partition-inputs.json')['new_array_sha256'])
 if p.exists():
  z=np.load(p)
  for sc in ['W137_baseline','legacy_transport_jointE','saturation_transport_jointE','legacy_transport_joint_land','saturation_transport_joint_land','saturation_transport_joint_land_refined']:
   if all(sc+'_'+k in z.files for k in oldfields):data[sc]={k:np.divide(z[sc+'_'+k].reshape(4,-1),lf[None,:],out=np.zeros((4,len(lf))),where=lf[None,:]>0) for k in oldfields}
 for tag,f in [('PLAN_DRY50',.5),('PLAN_DRY25',.25)]:data[tag]={k:v*f for k,v in data['W137_14d'].items()}
 seasons=['N_spring','N_summer','N_autumn','N_winter']
 for x in Fmap:
  pp=plot[x['country_id']];co=np.array([int(y['coarse_cell_id']) for y in pp]);crop=np.array([float(y['crop_area_m2']) for y in pp]);bg=np.array([float(y['background_area_m2']) for y in pp]);k=seasons.index(x['season']);sc=x['climate'];dd=data[sc]
  R0='food '+x['country_id']+' '+sc+' '+x['season']
  for var in oldfields:
   g=float(dd[var][k,co]@crop/1000);b=float(dd[var][k,co]@bg/1000)
   ck(R0+' partition '+var,abs(g-float(x['crop_baseline_'+var+'_m3']))<.001 and abs(b-float(x['background_'+var+'_m3']))<.02 and abs(g+b-float(x['total_'+var+'_m3']))<.02)
  ck(R0+' crop and background water closure',all(abs(float(x[p+'land_P_m3'])-float(x[p+'land_E_m3'])-float(x[p+'runoff_m3'])-float(x[p+'net_storage_m3']))<.02 for p in ['crop_baseline_','background_']) and x['actual_parcel']=='')
 pending('food parcel placement and physical production','uniform candidate subarea allocation, no actual parcel titles or validated soil/crop yield.')
