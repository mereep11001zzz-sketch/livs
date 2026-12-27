H=ROOT/'w139-hydro'
if (H/'legacy-checkpoint-validation.json').exists():
 h=read(H/'legacy-checkpoint-validation.json');ck('hydro archived 7-field exact old replay',len(h['replay_compare'])==7 and all(v['max_abs']==0 and v['rms']==0 for v in h['replay_compare'].values()))
 for z in h['legacy_ledgers']:
  a=z['amounts'];q=z['vapor_delta_mm_cell_sum'];l=z['land_delta_mm_cell_sum'];t=z['terminal_reservoir_delta_mm_cell_sum'];n='hydro archive y'+str(z['year'])+' s'+str(z['season']);air=a['land_E']+a['ocean_E']-a['precip']-q;land=a['land_P']-a['land_E']-a['runoff']-l;ocean=a['ocean_P']+a['inland_P']-a['ocean_E']+a['runoff'];th=2.5e6*(a['land_E']+a['ocean_E']-a['precip'])+334000*(a['melt']-a['snowfall'])
  ck(n+' dry archive water closure',max(abs(air),abs(land),abs(ocean-t),abs(q+l+t))<1e-5)
  ck(n+' archive latent heat residual',abs(th-z['required_thermal_exchange_J_m2_cell_sum'])<.05 and abs(z['latent_energy_residual_J_m2_cell_sum'])<50)
if (H/'source/balanced-flows.npz').exists():
 z=np.load(H/'source/balanced-flows.npz')['flows'];a=read(H/'wind-projection-audit.json');ck('hydro balanced nonnegative outgoing shape',z.shape==(4,4,300,600) and np.min(z)>=0 and np.max(z.sum(1))<=.98+1e-10)
 for i,f in enumerate(z):
  inc=np.roll(f[0],1,axis=1)+np.roll(f[1],-1,axis=1)+np.vstack([f[3,:1]*0,f[3,:-1]])+np.vstack([f[2,1:],f[2,:1]*0]);div=f.sum(0)-inc
  ck('hydro seasonal independent balanced face divergence '+str(i),np.max(abs(div))<1e-10 and abs(np.max(f.sum(0))-a[i]['max_out'])<1e-10,{'max_divergence':float(np.max(abs(div)))})
  q=np.ones((300,600))
  for _ in range(128):
   q=(1-f.sum(0))*q+np.roll(f[0]*q,1,axis=1)+np.roll(f[1]*q,-1,axis=1)+np.vstack([np.zeros((1,600)),(f[3]*q)[:-1]])+np.vstack([(f[2]*q)[1:],np.zeros((1,600))])
  ck('hydro 128 steps independent uniform dry tracer '+str(i),np.max(abs(q-1))<1e-9 and abs(q.sum()-180000)<1e-8,{'max_error':float(np.max(abs(q-1)))})
 pending('hydro physically constrained wind dynamics','divergence projection, fixed winds and polar forcing synthetic sensitivity, dry transport tracer not verified momentum')
if (H/'parcel-check.json').exists():
 j=read(H/'parcel-check.json');T0,V0,T,V,P0,Q=map(np.asarray,[j['initial_T_C'],j['initial_vapor_mm'],j['final_T_C'],j['final_vapor_mm'],j['precip_mm'],j['cap_external_heat_J_m2']]);CD=1500*1004;CV=1850;CL=4186;LV=2500000;h0=(CD+CV*V0)*T0+LV*V0;h=(CD+CV*V)*T+LV*V+P0*CL*T;e=611.2*np.exp(17.67*np.clip(T,-80,60)/(np.clip(T,-80,60)+243.5));sat=1500*.622*e/(100000-e)
 ck('hydro actual parcel mass enthalpy and saturation independent',np.max(abs(V+P0-V0))<1e-10 and np.max(abs(h-h0-Q))<1e-5 and np.max(V-sat)<1e-3)
 ck('hydro parcel cap correction explicitly nonzero external heat',np.count_nonzero(Q)==2 and np.min(Q)<0,{'required_heat_J_m2':Q.tolist()})
if (H/'enthalpy-validation.json').exists():
 h=read(H/'enthalpy-validation.json');ck('hydro exact new checkpoint and old original SHA',sha(H/'source/legacy-end-state.npz')==h['source_checkpoint_sha256'] and sha(ROOT/'w138-hydro/moist-transport-land-arrays.npz')==h['source_global_W138_sha256'])
 for k,j in h['cases'].items():
  for r in j['seasons']:
   a=r['amounts'];dv=r['vapor_delta_mm_cells'];ds=r['land_delta_mm_cells'];dt=r['terminal_delta_mm_cells'];dh=r['air_enthalpy_delta_J_m2_cells'];n=k+' season'+str(r['season']);heat=a['evap_energy_J_m2']+a['external_heat_J_m2']+a['cap_heat_J_m2']-a['precip_energy_J_m2']-dh;scale=max(abs(a['evap_energy_J_m2']),abs(a['external_heat_J_m2']),abs(a['precip_energy_J_m2']),1.)
   ck(n+' independent atm/land/ocean water mass',max(abs(a['land_E']+a['ocean_E']-a['precip']-dv),abs(a['land_P']-a['land_E']-a['runoff']-ds),abs(dv+ds+dt),abs(a['ocean_P']+a['inland_P']-a['ocean_E']+a['runoff']-dt))<1e-5)
   ck(n+' air enthalpy ledger and separate surface melt',abs(heat)/scale<1e-12 and abs(334000*(a['melt']-a['snowfall'])-r['surface_freeze_melt_required_heat_J_m2_cells'])<1e-6)
  ck(k+' explicitly tracked temp/saturation bound',j['max_post_saturation_excess_mm']<1e-3 and all(r['T_max']<=60.000001 for r in j['seasons']),{'cap_cell_steps':j['cap_cell_steps'],'max_pre_excess':j['max_pre_excess_location'],'scope':'external forcing and heat cap are not meteorological quality proof'})
 pending('hydro fully coupled momentum and surface thermodynamics','explicit energy cap/relaxation and dry column prescribed; surface freeze melt required separate energy, no actual validated weather')
else:pending('hydro final enthalpy global experiment pending','only archive, balanced flux and parcel checked')
if (H/'full-array-manifest.json').exists():
 fm=read(H/'full-array-manifest.json');fn=fm['full_local_file'];ff=H/fn if (H/fn).is_file() else H/'source'/fn
 ck('hydro final full frozen exact',sha(ff)==fm['full_sha256'] and ff.stat().st_size==fm['full_bytes']);x=np.load(ff)
 for k,r in fm['full_exact_arrays'].items():
  a=x[k];ck('hydro final decoded '+k,list(a.shape)==r['shape'] and str(a.dtype)==r['dtype'] and hashlib.sha256(a.tobytes()).hexdigest()==r['decoded_sha256'])
 cm=read(H/'array-chunk-manifest.json');bb=b''.join((H/z['file']).read_bytes() for z in cm['parts']);ck('hydro final compact chunks reassembled',len(bb)==cm['bytes'] and hashlib.sha256(bb).hexdigest()==cm['sha256']==fm['compact_sha256'])
 if (H/'regional-regression.json').exists():
  rg=read(H/'regional-regression.json');pending('hydro global enthalpy geographic climate acceptance',str([(k,r['old17'],r['old5_contrasts']) for k,r in rg['results'].items()]))
