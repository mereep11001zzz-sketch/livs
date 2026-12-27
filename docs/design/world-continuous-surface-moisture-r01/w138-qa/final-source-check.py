H=ROOT/'w138-hydro';F=ROOT/'w138-food'
h=read(H/'transport-validation.json')
for z in h['cases'].get('saturation_transport_joint_land_refined',[]):
 a=z['amounts'];q=z['vapor_delta_mm_cell_sum'];s=z['land_delta_mm_cell_sum'];t=z['terminal_reservoir_delta_mm_cell_sum'];name='hydro refined y'+str(z['year'])+' s'+str(z['season']);air=a['land_E']+a['ocean_E']-a['precip']-q;land=a['land_P']-a['land_E']-a['runoff']-s;ocean=a['ocean_P']+a['inland_P']-a['ocean_E']+a['runoff'];thermal=2.5e6*(a['land_E']+a['ocean_E']-a['precip'])+334000*(a['melt']-a['snowfall'])
 ck(name+' water residual closure',max(abs(air),abs(land),abs(ocean-t),abs(q+s+t),abs(a['precip']-a['land_P']-a['ocean_P']-a['inland_P']))<1e-5)
 ck(name+' latent thermal closure',abs(thermal-z['required_thermal_exchange_J_m2_cell_sum'])<1e-3 and abs(z['latent_energy_residual_J_m2_cell_sum'])<50)
M=read(H/'saturation-snapshot-manifest.json');f=H/'source/saturation-snapshot.npz';ck('hydro exact snapshot file',sha(f)==M['sha256'] and f.stat().st_size==M['bytes']);x=np.load(f)
for k,r in M['arrays'].items():
 a=x[k];ck('hydro exact snapshot decoded '+k,list(a.shape)==r['shape'] and str(a.dtype)==r['dtype'] and hashlib.sha256(a.tobytes()).hexdigest()==r['decoded_sha256'])
# Independently compute crosscheck between field+background and country actual source ledger, not a duplicate count of model comparisons.
Pmap={(r['country_id'],r['climate'],r['season']):r for r in rows(F/'field-partition-seasonal.csv')}
cl=rows(F/'partition-source-crosscheck.csv');ck('food route crosscheck exact 400 distinct quantities',len(cl)==400 and len(set((r['country_id'],r['climate'],r['season'],r['quantity']) for r in cl))==400)
ref=read(F/'partition-inputs.json');rp=ROOT/ref['route_table_path'];ck('food source exact final route table SHA',sha(rp)==ref['route_table_sha256']);source={(r['country_id'],r['scenario'],r['season']):r for r in rows(rp)}
old={(r['country_id'],r['scenario'],r['season']):r for r in rows(ROOT/'w137-hydro/country-seasonal-snowcoupling.csv')}
for r in cl:
 k=(r['country_id'],r['climate'],r['season']);c=r['climate'];p=Pmap[k];z=old[(k[0],{'W137_14d':'T_phase_and_melt_14d','W137_91d':'T_phase_and_melt_91_25d'}[c],k[2])] if c in ['W137_14d','W137_91d'] else source[k];u=r['quantity'];field='generated_m3' if u=='runoff' else u+'_m3';v=float(z[field]);g=float(p['total_'+u+'_m3']);ck('food final route source '+str(k)+' '+u,abs(v-float(r['hydro_table_m3']))<.01 and abs(g-float(r['partition_m3']))<.01 and abs(g-v)<.02)
pending('hydro refined route-to-food propagation','refined global transport has final country routing separately, exact stable saturation snapshot used for final food, no climate adoption')
fm=read(H/'full-array-manifest.json');ff=H/fm['full_local_file'];ck('hydro final full array frozen exact',sha(ff)==fm['full_sha256'] and ff.stat().st_size==fm['full_bytes']);x=np.load(ff)
for k,r in fm['full_exact_arrays'].items():
 a=x[k];ck('hydro final full decoded '+k,list(a.shape)==r['shape'] and str(a.dtype)==r['dtype'] and hashlib.sha256(a.tobytes()).hexdigest()==r['decoded_sha256'])
cm=read(H/'array-chunk-manifest.json');bb=b''.join((H/z['file']).read_bytes() for z in cm['parts']);ck('hydro final exact compact archive reassembly',len(bb)==cm['bytes'] and hashlib.sha256(bb).hexdigest()==cm['sha256']==fm['compact_sha256'])
rg=read(H/'regional-regression.json');ck('hydro explicit rejected saturation 12/17 and 5/5 comparisons',all(rg['results'][k]['old17']==12 and rg['results'][k]['old5_contrasts']==5 for k in ['saturation_transport_joint_land','saturation_transport_joint_land_refined']))
