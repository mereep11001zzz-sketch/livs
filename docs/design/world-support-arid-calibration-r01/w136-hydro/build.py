"""W136 offline land-budget calibration candidates, not a coupled weather model.
Run in scratch root, W109/L and W121/Hstrict retained."""
import numpy as np,csv,json,hashlib
from pathlib import Path
P=Path('w136-hydro');S=Path('w134-hydro');p=Path('w121-recovered/terrain-base');N=4500000;area=4*np.pi*1250**2/N
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prev=json.load(open(S/'validation.json'));src=S/'source/seasonal-water.npz';assert sha(src)==prev['source_sha256'];x=np.load(src)
def grid(k,t):
 f=p/('Hstrict-'+k+'.bin');assert sha(f)==prev['routing_sha256'][k];return np.fromfile(f,t)
land=grid('land','u1').astype(bool);nxt=grid('next','<i4');rank=grid('rank','<i4');out=grid('out','<i4');z=grid('z','<i2')
atlas=Path('w121-recovered/ecology-source/territorial-allocation-candidate.npz');assert sha(atlas)==prev['atlas_sha256'];at=np.load(atlas);owner=at['territorial_index_candidate'].ravel().astype(int)
det=(at['allocation_status'].ravel()==6)&land;owner[det]=0
ids=np.flatnonzero(land);edges=ids[nxt[ids]>=0];termin=ids[nxt[ids]<0];order=ids[np.argsort(rank[ids])[::-1]];ci=(ids//3000//5)*600+(ids%3000//5)
assert len(ids)==1664541 and det.sum()==697 and sum(np.count_nonzero(owner==k) for k in range(175,180))==4043
assert np.all(land[nxt[edges]]) and np.all(rank[edges]>rank[nxt[edges]]) and np.all(out[edges]==out[nxt[edges]])
lf=x['land_fraction'];assert np.array_equal(lf,land.reshape(300,5,600,5).mean((1,3)))
old={k:x[k].reshape(4,-1).T/np.maximum(lf.ravel(),1e-12)[:,None] for k in ['land_P','land_E','runoff','net_storage','snowfall','melt']}
assert np.allclose(old['land_P']-old['land_E']-old['runoff'],old['net_storage'],atol=1e-9)
lat=np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300));lon=(np.arange(600)+.5)*.6-180;X,Y=np.meshgrid(lon,lat);X=X.ravel();Y=Y.ravel()
def smooth(a,x0,x1):
 t=np.clip((a-x0)/(x1-x0),0,1);return t*t*(3-2*t)
# Analyst-chosen geographic region only, not owner-mask. Use 6° and 5° smooth transition zones.
w=smooth(X,30,36)*smooth(-X,-57,-49)*smooth(Y,9,14)*smooth(-Y,-36,-30)
w*=lf.ravel()>0
a=np.flatnonzero(w>0);ww=w[a,None]
h=np.bincount(ci,weights=z[ids],minlength=180000)/np.maximum(np.bincount(ci,minlength=180000),1)
# Monsoon southern coastal belt only: latitude, longitude, mountain relief and distance to sea.
# Coarse coast proxy: distance on sphere to any column with >50% ocean (Hstrict sea).
from scipy.spatial import cKDTree
sea=grid('land','u1')==0 # use actual sea separately, not inland nonland
sea=np.fromfile(p/'Hstrict-sea.bin','u1').astype(bool);assert not np.any(sea&land)
sa=sea.reshape(300,5,600,5).mean((1,3)).ravel()
def xyz(lo,la):
 lo=np.radians(lo);la=np.radians(la);return np.c_[np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)]
q=xyz(X,Y); dist=2*1250*np.arcsin(np.clip(cKDTree(q[sa>.5]).query(q[a])[0]/2,0,1))
m=smooth(Y[a],12,15)*smooth(-Y[a],-23,-19)*smooth(X[a],37,40)*smooth(-X[a],-49,-45)*np.exp(-dist/45)
# Soft cap range, no exact national P replacement; higher terrain & southern coast can be wetter.
cap=100.+85.*m+np.minimum(np.maximum(h[a],0)*.06,180.)
P0=old['land_P'][a]; E0=old['land_E'][a]; annual=P0.sum(1)
capped=np.minimum(annual,cap)
# Northern winter-heavy vs southern monsoon shares; preserve 25% historical seasonal share.
north=np.array([.22,.06,.12,.60]);south=np.array([.16,.52,.24,.08]); target=(1-m[:,None])*north+m[:,None]*south
shares=.25*P0/np.maximum(annual[:,None],1e-12)+.75*target
Pc=capped[:,None]*shares
assert np.all(Pc>=0) and np.allclose(Pc.sum(1),capped)
# Reference high evaporation potential is not realized ET. This synthetic demand envelope
# is 1200–1800 mm/model-year, lower in maritime Khareef zone, not Qatar's measured 2200 mm pan evaporation.
PET=(1800-600*m[:,None])*np.array([.23,.38,.24,.15])
# 12 event pulses evenly spaced per season, common across all bucket controls; 128 steps total.
event=np.arange(128); wetsteps=np.linspace(4,123,12,dtype=int)
snowfrac=np.divide(old['snowfall'][a],P0,out=np.zeros_like(P0),where=P0>0).clip(0,1)
meltcap=old['melt'][a]/128
Csoil=70+30*np.exp(-np.maximum(h[a],0)/1200)
Cground=300.
# same physical step in all factorial branches, soil water, snow and groundwater reservoir.
# finite infiltration per wet step, event runoff, overflow, ET depending on soil wetness,
# drainage splits into explicit groundwater; groundwater later emits baseflow.
def bucket(prec,demand):
 soil=np.full(len(a),20.);snow=np.zeros(len(a));gw=np.zeros(len(a));check=0.;maxyear=0.;saved={}
 for yr in range(8):
  ystart=soil+snow+gw; year_soil=soil.copy();year_snow=snow.copy();year_gw=gw.copy()
  vals={k:np.zeros((len(a),4)) for k in ['land_P','land_E','runoff','net_storage','snowfall','melt','surface_runoff','baseflow','recharge','soil_end','snow_end','ground_end']}
  for s in range(4):
   start=soil+snow+gw
   for t in range(128):
    pp=prec[:,s]/len(wetsteps) if t in wetsteps else np.zeros(len(a))
    sn=pp*snowfrac[:,s];snow+=sn;ml=np.minimum(snow,meltcap[:,s]);snow-=ml
    rain=pp-sn+ml
    infiltration=np.minimum(rain,8.+8.*(1-soil/Csoil))
    sr=rain-infiltration;soil+=infiltration
    overflow=np.maximum(soil-Csoil,0);soil-=overflow;sr+=overflow
    et=np.minimum(soil,demand[:,s]/128*np.minimum(1,soil/(.35*Csoil)));soil-=et
    dr=np.minimum(soil,.012*soil*np.clip(soil/Csoil,0,1));soil-=dr;gw+=dr
    bf=gw*.0015;gw-=bf;bf+=np.maximum(gw-Cground,0);gw=np.minimum(gw,Cground)
    r=sr+bf
    for k,v in [('land_P',pp),('land_E',et),('runoff',r),('snowfall',sn),('melt',ml),('surface_runoff',sr),('baseflow',bf),('recharge',dr)]:vals[k][:,s]+=v
    assert min(soil.min(),snow.min(),gw.min())>=-1e-12
   vals['net_storage'][:,s]=soil+snow+gw-start
   vals['soil_end'][:,s]=soil;vals['snow_end'][:,s]=snow;vals['ground_end'][:,s]=gw
   check=max(check,float(np.max(np.abs(vals['land_P'][:,s]-vals['land_E'][:,s]-vals['runoff'][:,s]-vals['net_storage'][:,s]))))
  maxyear=float(np.max(np.abs(soil+snow+gw-ystart)))
  if yr==7:
   saved=vals; saved['annual_soil_drift']=soil-year_soil;saved['annual_snow_drift']=snow-year_snow;saved['annual_ground_drift']=gw-year_gw
 assert check<1e-8
 return saved,check,maxyear
size=owner.max()+1;cross=edges[owner[edges]!=owner[nxt[edges]]]; labels,inv=np.unique(out[ids],return_inverse=True);tinv=np.searchsorted(labels,out[termin])
def agg(v,keys):return np.array([np.bincount(keys,weights=v[:,s],minlength=size) for s in range(4)]).T
pop={int(q['stable_grid_index']):q for q in csv.DictReader(open('w132-country/country-177-water-demand-and-conditions.csv'))};assert len(pop)==177
prior={(q['country_id'],q['season']):float(q['generated_m3']) for q in csv.DictReader(open(S/'country-seasonal-water.csv'))}
report={};rows=[];allrows=[]; fields={}
cases=[('L_baseline',None,None),('bucket_uncalibrated',P0,E0),('P_only',Pc,E0),('ET_only',P0,PET),('P_ET_bucket_joint',Pc,PET)]
for name,pr,ev in cases:
 F={k:old[k].copy() for k in ['land_P','land_E','runoff','net_storage','snowfall','melt']}
 if pr is not None:
  b,err,cyc=bucket(pr,ev)
  for k in F:F[k][a]=(1-ww)*F[k][a]+ww*b[k]
  fields[name+'_local_surface_runoff_mm']=b['surface_runoff'];fields[name+'_local_baseflow_mm']=b['baseflow'];fields[name+'_local_recharge_mm']=b['recharge'];fields[name+'_soil_end_mm']=b['soil_end'];fields[name+'_snow_end_mm']=b['snow_end'];fields[name+'_ground_end_mm']=b['ground_end'];fields[name+'_soil_annual_drift_mm']=b['annual_soil_drift'];fields[name+'_snow_annual_drift_mm']=b['annual_snow_drift'];fields[name+'_ground_annual_drift_mm']=b['annual_ground_drift']
 else:err=None;cyc=None
 assert np.allclose(F['land_P']-F['land_E']-F['runoff'],F['net_storage'],atol=1e-8)
 assert all(np.array_equal(F[k][w==0],old[k][w==0]) for k in F)
 flow=np.zeros((N,4));v=F['runoff'][ci]*area*1000;flow[ids]=v
 for i in order:
  j=nxt[i]
  if j>=0:flow[j]+=flow[i]
 for s in range(4):
  q1=np.bincount(inv,weights=v[:,s],minlength=len(labels));q2=np.bincount(tinv,weights=flow[termin,s],minlength=len(labels))
  assert np.allclose(q1,q2,rtol=1e-11,atol=.005)
 L={k+'_m3':agg(F[k][ci]*area*1000,owner[ids]) for k in ['land_P','land_E','net_storage','snowfall','melt']}
 L['generated_m3']=agg(v,owner[ids]);L['imports_gross_m3']=agg(flow[cross],owner[nxt[cross]]);L['exports_gross_m3']=agg(flow[cross],owner[cross])
 for col,mask in [('sea_terminal_m3',out[termin]<=N),('inland_terminal_m3',out[termin]>N)]:
  t=termin[mask];L[col]=agg(flow[t],owner[t])
 rr=L['generated_m3']+L['imports_gross_m3']-L['exports_gross_m3']-L['sea_terminal_m3']-L['inland_terminal_m3']
 assert np.max(np.abs(rr))<.1
 report[name]=dict(bucket_ledger_max_mm=err,final_year_max_inventory_drift_mm=cyc,max_owner_route_residual_m3=float(np.max(np.abs(rr))),global_m3={k:x.sum(0).tolist() for k,x in L.items()})
 for k in np.unique(owner[ids]):
  for s in range(4):allrows.append(dict(grid_index=int(k),scenario=name,season=s,**{n:float(x[k,s]) for n,x in L.items()},route_residual_m3=float(rr[k,s])))
 for k,c in pop.items():
  for s,season in enumerate(['N_spring','N_summer','N_autumn','N_winter']):
   row=dict(country_id=c['country_id'],scenario=name,season=season,**{n:float(x[k,s]) for n,x in L.items()})
   if name=='L_baseline':assert abs(row['generated_m3']-prior[(c['country_id'],season)])<.01
   net=float(c['water_net_required_L_day'])/1000
   for label,days in [('14d',14),('91_25d',91.25)]:
    demand=net*days/.75;row['gross_demand_'+label+'_m3']=demand;row['minimum_other_source_'+label+'_m3']=max(0,demand-row['generated_m3'])
   row['actual_capacity_m3']=None;rows.append(row)
 fields[name+'_regional_P_mm']=F['land_P'][a];fields[name+'_regional_E_mm']=F['land_E'][a];fields[name+'_regional_R_mm']=F['runoff'][a];fields[name+'_regional_delta_mm']=F['net_storage'][a]
 print(name,report[name]['max_owner_route_residual_m3'],err,cyc,flush=True)
def write(f,rows):
 with (P/f).open('w') as ff:
  w=csv.DictWriter(ff,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
write('country-seasonal-calibration.csv',rows);write('all-owner-closure.csv',allrows)
summary=[]
for k in range(175,180):
 code=pop[k]['country_id']; ar=np.count_nonzero(owner==k)*area
 for name,_,_ in cases:
  qq=[z for z in rows if z['country_id']==code and z['scenario']==name];v={n:sum(z[n] for z in qq) for n in ['land_P_m3','land_E_m3','generated_m3','net_storage_m3','imports_gross_m3','exports_gross_m3']}
  summary.append(dict(country_id=code,scenario=name,area_km2=ar,**{n.replace('_m3','_mm'):vv/ar/1000 for n,vv in v.items()},summer_P_fraction=qq[1]['land_P_m3']/v['land_P_m3'],winter_P_fraction=qq[3]['land_P_m3']/v['land_P_m3'],annual_other_source_14d_m3=max(0,sum(z['gross_demand_14d_m3'] for z in qq)-v['generated_m3']),annual_other_source_91_25d_m3=max(0,sum(z['gross_demand_91_25d_m3'] for z in qq)-v['generated_m3']),actual_capacity_m3=None))
write('five-country-calibration.csv',summary)
np.savez_compressed(P/'regional-bucket-arrays.npz',indices=a,weight=w[a],cap_mm=cap,coast_km=dist,monsoon=m,**fields)
(P/'validation.json').write_text(json.dumps(dict(old_source_sha256=sha(src),routing_sha256=prev['routing_sha256'],atlas_sha256=sha(atlas),land_cells=len(ids),detached_unassigned=int(det.sum()),new_five_cells=4043,active_coarse_cells=len(a),altered_support_fine_land=int(np.count_nonzero(w[ci])),outside_support_exact=True,scenarios=report,actual_climate_coupling=False,actual_water_supply=None),indent=2))
