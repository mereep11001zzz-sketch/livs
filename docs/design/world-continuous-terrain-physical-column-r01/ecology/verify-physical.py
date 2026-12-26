#!/usr/bin/env python3
"""Independent readback of actual SI vapor pressure/capacity and water ledgers. Not energy/momentum closure."""
import argparse,json,hashlib,pathlib,numpy as np
p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('directory');p.add_argument('native_height');p.add_argument('source');p.add_argument('output');p.add_argument('--groups',required=True);a=p.parse_args()
d=pathlib.Path(a.directory);o=pathlib.Path(a.output);j=json.load(open(d/'review.json'));z=np.load(d/'physical-column-diagnostics.npz');x=np.load(d/'climate-candidate.npz')
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest();ah=lambda v:hashlib.sha256(v.tobytes()).hexdigest();cks={}
def ck(n,v):cks[n]=bool(v);assert v,n
g=9.80665;Rd=287.05;gamma=.006;K=Rd*gamma/g;eps=.62198
ck('file_hashes',sha(d/'climate-candidate.npz')==j['output_sha256'] and sha(d/'physical-column-diagnostics.npz')==j['physical_column_sha256'])
ck('duration',j['season_steps']==56 and j['controls']['seconds_per_step']==21600 and j['model_years']==3)
arrays={k:z[k] for k in z.files};ck('all_physical_array_hashes',all(ah(v)==j['physical_diagnostic_arrays'][k]['decoded_sha256'] for k,v in arrays.items()))
ck('all_finite',all(np.isfinite(v).all() for v in arrays.values()))
ps=z['surface_pressure_Pa'];pi=z['p_interfaces_Pa'];zi=z['height_interfaces_m'];m=z['air_mass_kg_m2'];cap=z['capacity_mm'];q=z['qsat_kgkg'];Tk=z['temperature_K']
ck('shapes',ps.shape==(4,300,600) and pi.shape==(4,3,300,600) and all(v.shape==(4,2,300,600) for v in [m,cap,q,Tk,z['vapour_initial'],z['vapour_final']]))
ck('surface_and_interface_pressure_order',ps.min()>0 and ps.max()<=101325+1e-8 and np.max(abs(pi-ps[:,None]*np.array([1,.70,.30])[None,:,None,None]))<1e-8 and np.all(np.diff(zi,axis=1)>0))
ck('hydrostatic_mass_per_layer',np.max(abs(m+np.diff(pi,axis=1)/g))<1e-8 and m.min()>0)
ck('capacity_equals_qsat_mass',np.max(abs(cap-q*m))<1e-10 and cap.min()>0 and q.min()>0 and q.max()<1)
ck('water_arrays_nonnegative',all(z[k].min()>=-1e-9 for k in ['vapour_initial','vapour_final','lo_cond','hi_cond','virga','exchange_up','exchange_down']))
ck('rain_origin_per_cell',np.max(abs(z['lo_cond']+z['hi_cond']-z['virga']-x['precip']))<1e-9 and np.max(z['virga']-z['hi_cond'])<1e-9)
ck('saturation_end',np.max(z['vapour_final']/cap)<=1+1e-10)
ck('year3_season_join',np.array_equal(z['vapour_final'][:-1],z['vapour_initial'][1:]))
ck('latent_heat_diagnostic_bounds',z['latent'].min()>=-1e-6 and np.max(z['latent']-(z['lo_cond']+z['hi_cond'])*2.834e6+z['virga']*2.5e6)<1e-4)
# Verify pressure and quadrature capacities independently for every 1/31 systematic coarse point + all frozen local cells.
height=np.fromfile(a.native_height,'<i2').reshape(1500,3000);land=np.load(pathlib.Path(a.source)/'combined-land-topology.npz')['landmask'];ck('native_height_hash',ah(height)==j['native_height_sha256'])
gr=json.load(open(a.groups))['groups'];ii=np.unique(np.r_[np.arange(0,180000,31),*[np.array(v['coarse_ids']) for v in gr.values()]])
ri,ci=np.divmod(ii,600);L=x['land_fraction'];h=np.where(land,height,0).reshape(300,5,600,5).mean((1,3))/np.maximum(L,1e-12)
s0=np.zeros((4,len(ii)));c0=np.zeros((4,2,len(ii)));m0=c0.copy()
def es(T):
 logi=9.550426-5723.265/T+3.53068*np.log(T)-.00728332*T
 logl=54.842763-6763.22/T-4.210*np.log(T)+.000367*T+np.tanh(.0415*(T-218.8))*(53.878-1331.22/T-9.44523*np.log(T)+.014025*T)
 return np.exp(np.where(T<273.15,logi,logl))
nodes,weights=np.polynomial.legendre.leggauss(5)
for a0 in range(5):
 for b in range(5):
  mask=land[ri*5+a0,ci*5+b];elev=np.where(mask,height[ri*5+a0,ci*5+b],0.)
  T=np.where(mask[None],x['land_temperature'][:,ri,ci]+gamma*(h[ri,ci]-elev),x['sea_temperature'][:,ri,ci])+273.15
  localp=101325*(T/(T+gamma*elev))**(1/K);s0+=localp/25
  for k,(lo,hi) in enumerate([(1.,.7),(.7,.3)]):
   mass=(lo-hi)*localp/g;m0[:,k]+=mass/25
   qc=np.zeros_like(localp)
   for n,w in zip(nodes,weights):
    f=(lo+hi)/2+n*(lo-hi)/2;pn=localp*f;tn=T*f**K;v=es(tn);qc+=w/2*eps*v/(pn-(1-eps)*v)
   c0[:,k]+=mass*qc/25
ck('sample_recalculated_pressure',np.max(abs(s0-ps[:,ri,ci]))<1e-8)
ck('sample_recalculated_air_mass',np.max(abs(m0-m[:,:,ri,ci]))<1e-8)
ck('sample_recalculated_capacity_quadrature',np.max(abs(c0-cap[:,:,ri,ci]))<1e-9)
# Separate combined water, land storage and rain balances, no false per-layer closure (unprovided step states).
rows=[];prev=None
for t in j['mass_checks']:
 s=t['sums'];q0=t['initial_water_mm_cell'];q1=t['final_water_mm_cell'];l0=t['initial_land_water_mm_cell'];l1=t['final_land_water_mm_cell']
 res={'air':q0+s['ocean_E']+s['land_E']-s['P']-q1,'land':l0+s['land_P']-s['land_E']-s['runoff']-l1,'partition':s['P']-s['land_P']-s['ocean_P']-s['inland_P'],'rain':s['P']-s['lo_cond']-s['hi_cond']+s['virga']}
 tests={'season_mass':max(map(abs,res.values()))<1e-6,'ledger_continuity':prev==(q0,l0) if prev else abs(q0-.5*cap[0].sum())<1e-6,'nonnegative':min(q0,q1,l0,l1,*[v for k,v in s.items() if k!='latent'])>=-1e-9,'step_mass_producer':max(t[k] for k in ['max_per_step_atmosphere_residual','max_per_step_horizontal_mass_residual','max_per_step_land_residual'])<1e-5 and t['min_storage']>=-1e-9,'step_saturation_producer':t['max_relative_saturation']<=1+1e-10}
 prev=(q1,l1);detail=None
 if t['year']==3:
  i=t['season'];ad={k:float(z[k][i].sum()) for k in ['lo_cond','hi_cond','virga','exchange_up','exchange_down','latent']};ad.update({k:float(x[k][i].sum()) for k in ['land_P','ocean_P','inland_P','land_E','ocean_E','snowfall','melt','runoff']});ad['P']=float(x['precip'][i].sum());ad0=float(z['vapour_initial'][i].sum());ad1=float(z['vapour_final'][i].sum())
  dif=max(abs(v-s[k]) for k,v in ad.items() if k!='latent');detail={'aggregate_difference':dif,'air':ad0+ad['land_E']+ad['ocean_E']-ad['P']-ad1,'initial_water_diff':ad0-q0,'final_water_diff':ad1-q1}
  tests['year3_saved_arrays']=max(map(abs,detail.values()))<1e-6
 rows.append(dict(year=t['year'],season=t['season'],residual=res,tests=tests,year3_arrays=detail))
ck('12_season_order',[(v['year'],v['season']) for v in rows]==[(i,j)for i in (1,2,3)for j in range(4)])
ck('12_season_water_balance',all(all(v['tests'].values()) for v in rows))
ck('final_soil_snow_ledger',abs(float(x['final_soil_mm_cell'].sum()+x['final_snow_mm_cell'].sum())-j['mass_checks'][-1]['final_land_water_mm_cell'])<1e-6)
resid=z['prescribed_air_mass_residual_kg_m2'];rel=abs(resid)/m.sum(1)
report={'case':a.case,'checks':cks,'all_checked_pass':all(cks.values()),'coarse_sample_count_independent_capacity':len(ii),'sample_pressure_max_abs_Pa':float(np.max(abs(s0-ps[:,ri,ci]))),'sample_capacity_max_abs_mm':float(np.max(abs(c0-cap[:,:,ri,ci]))),'global_saturation_final_max':float(np.max(z['vapour_final']/cap)),'water_rows':rows,'dry_air_continuity_not_closed':{'relative_abs_p50_p95_p99_max':[np.percentile(v,[50,95,99,100]).tolist() for v in rel],'global_remap_residual_kg_m2':[float(v.sum()) for v in resid]},'limitations':'No independent per-step vapor trajectories, individual layer 12-season ledger or latent heat feedback saved/solved. Dry mass continuity and momentum/energy not closed. Physical 56-day annual water not interchangeable with old design steps. No ecological adoption.'}
o.write_text(json.dumps(report,indent=2,default=lambda v:v.item() if isinstance(v,np.generic) else str(v))+'\n');print(a.case,len(cks),'checks',report['coarse_sample_count_independent_capacity'],report['dry_air_continuity_not_closed'])
