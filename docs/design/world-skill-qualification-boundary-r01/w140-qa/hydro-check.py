D=ROOT/'w140-hydro';j=read(D/'validation.json');src=ROOT/'w137-hydro/source/climate-candidate.npz';z=np.load(src);ck('W140 hydro exact W109 source SHA',sha(src)==j['source_sha256']);L=z['land_fraction'];O=z['ocean_fraction'];J=z['inland_fraction'];E=z['land_E']+z['ocean_E'];pr=z['precip'];area=4*np.pi*1250**2/180000
# Independent spherical equal-area insolation integration: derive from quadrature of positive cosine rather than hour-angle formula.
phi=np.arcsin(1-2*(np.arange(300)+.5)/300);H=np.linspace(-np.pi,np.pi,4096,endpoint=False)+np.pi/4096;I=[]
for center in [0,14,28,42]:
 a=[]
 for day in range(center-7,center+7):
  dec=np.radians(23.4)*np.sin(2*np.pi*day/56);cosz=np.cos(phi)[:,None]*np.cos(dec)*np.cos(H)[None,:]+np.sin(phi)[:,None]*np.sin(dec);a.append(np.maximum(cosz,0).mean(1))
 I.append(np.mean(a,axis=0)*1361)
Toa=np.broadcast_to(np.array(I)[:,:,None],E.shape);SW=Toa*.75*.65*(1-(.18*L+.07*(O+J)))
r=rows(D/'unit-power-budget.csv');ck('hydro 24 exact seasonal power cases',len(r)==24)
for x in r:
 d=float(x['mapping_days_per_season']);s=int(x['season']);mask={'global':np.ones(L.shape,bool),'mostly_land':L>=.95,'mostly_ocean':O>=.95}[x['domain']];en=E[s][mask]*2.5e6/(d*86400);n='hydro irradiance '+str(d)+' '+str(s)+' '+x['domain'];ck(n+' exact archived P/E and unit power',mask.sum()==int(x['cell_count']) and abs(pr[s][mask].mean()-float(x['old_P_mm_column']))<1e-9 and abs(E[s][mask].mean()-float(x['old_E_mm_column']))<1e-9 and abs(en.mean()-float(x['old_E_power_W_m2']))<1e-9)
 ck(n+' independent angular insolation quadrature',abs(Toa[s][mask].mean()-float(x['TOA_W_m2']))<.001 and abs(SW[s][mask].mean()-float(x['illustrative_surface_SW_W_m2']))<.001)
f=read(D/'forcing-comparison.json');ck('hydro exact yearly physical seconds and archived volume',all(abs(E.sum(0).mean()*2.5e6/(4*d*86400)-f['old_full_year_E_power_W_m2'][str(d)])<1e-9 for d in [14.,91.25]) and abs(pr.sum()*area/1e6-f['old_full_year_P_km3'])<1e-7)
rr=rows(D/'representative-columns.csv');samples={r['sample']:r for r in rr};ck('hydro representative columns 27 exact',len(rr)==27 and len(samples)==27)
for x in rr:
 k=int(x['coarse_index']);p=float(x['surface_pressure_assumed_Pa']);ll=float(x['lower_dry_mass_kg_m2']);uu=float(x['upper_dry_mass_kg_m2']);om=float(x['omitted_top_dry_mass_kg_m2']);ck('hydro '+x['sample']+' barometric dry masses and archived source',abs((ll+uu+om)*9.80665-p)<1e-9 and abs(ll*9.80665-.3*p)<1e-9 and abs(uu*9.80665-.6*p)<1e-9 and abs(float(x['old_annual_E_mm'])-E.reshape(4,-1)[:,k].sum())<1e-9 and abs(float(x['old_annual_P_mm'])-pr.reshape(4,-1)[:,k].sum())<1e-9)
log=rows(D/'column-seasonal-budget.csv');group=collections.defaultdict(list)
for x in log:
 group[x['scenario']].append(x);s=int(x['season']);k=int(samples[x['sample']]['coarse_index']);n=x['scenario']+' '+x['sample']+' season'+str(s);v=lambda q:float(x[q]);ck(n+' exact old forcing from independent archive',abs(v('old_P_mm')-pr.reshape(4,-1)[s,k])<1e-9 and abs(v('old_E_mm')-E.reshape(4,-1)[s,k])<1e-9 and abs(v('old_E_mm')-v('E_old_demand'))<1e-7)
 ck(n+' independent closed energy/water and finite evaporative bounds',abs(v('SW_absorbed_J')-v('OLR_J')-v('runoff_enthalpy_J')-v('energy_delta_J_m2'))<1e-4 and abs(v('whole_water_delta_mm')+v('runoff'))<1e-7 and 0<=v('E_actual')<=min(v('E_old_demand'),v('E_humidity_limit'),v('E_energy_limit'))+1e-7 and min(v('surface_water_end_mm'),v('vapor_lower_end_mm'),v('vapor_upper_end_mm'))>=0)
for k,v in j['scenarios'].items():
 if 'failed' in v:ck('hydro actual incomplete comparison '+k,False,{'scope':'rejected actual isolated column temperature out of validated domain; not accepted','reason':v['failed']});continue
 g=group.get(k,[]);ck('hydro '+k+' complete 27x4 seasonal ledger',len(g)==108 and len(set((x['sample'],x['season']) for x in g))==108 and v['external_temperature_cap_used'] is False and max(abs(float(x['water_residual_mm'])) for x in g)<1e-7 and max(abs(float(x['energy_residual_J_m2'])) for x in g)<1e-4)
pending('global atmosphere, cloud/ice microphysics, horizontal momentum, calibrated fluxes and weather', 'actual column model restricted: dry mass fixed by pressure approximation, shortwave and grey longwave parameters hypothetical; no global supply or weather adoption')
if (D/'fixed-temperature-boundary-requirement.csv').exists():
 rr=rows(D/'fixed-temperature-boundary-requirement.csv');ck('hydro fixed reference 216 rows complete',len(rr)==216)
 for x in rr:
  k=int(samples[x['sample']]['coarse_index']);s=int(x['season']);day=float(x['days_per_season']);T=float(x['old_surface_T_C']);ep=float(x['old_E_mm']);pp=float(x['old_P_mm']);net=float(x['surface_net_SW_LW_sensible_W_m2']);prec=float(x['precip_sensible_W_m2']);ex=float(x['required_external_surface_heat_W_m2']);power=ep*(2.5e6+(1850-4186)*T)/(day*86400);n='hydro fixed diag '+x['sample']+' '+str(s)+' '+str(day)
  ck(n+' external heat requirement independently',abs(ep-E.reshape(4,-1)[s,k])<1e-9 and abs(pp-pr.reshape(4,-1)[s,k])<1e-9 and abs(power-float(x['old_E_latent_W_m2']))<1e-9 and abs(pp*4186*(-3)/(day*86400)-prec)<1e-9 and abs(power-net-prec-ex)<1e-9 and abs(pp-ep-float(x['required_net_column_vapor_import_mm_assuming_zero_storage']))<1e-9)
