from pathlib import Path
import numpy as np, csv, json, sys, subprocess, tempfile, hashlib
P=Path(__file__).resolve().parent; B=P.parent
G=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz'); D=np.load(B/'livs-climate-food-365-r01/revised-drainage-topology.npz')
land=G['land'].ravel(); sea=G['sea'].ravel(); lake=G['lake'].ravel(); z=G['z'].ravel(); own=G['territory'].ravel(); ne=D['next'].ravel(); out=D['out'].ravel(); N=land.size; A=4*np.pi*1250**2/N
LID=np.flatnonzero(land); lid=LID
Y=lid//3000; X=lid%3000; coarse=Y//10*300+X//10; elev=z[lid]; ids=own[lid].astype(int)
def read(path):return list(csv.DictReader((B/path).open(encoding='utf-8-sig'),delimiter='\t'))
def wr(name,rs):
 with (P/name).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
cs=read('livs-history-society-r05/geo-177-crosswalk.tsv'); C={k['country_id']:int(k['stable_grid_index']) for k in cs}; names={k['country_id']:k['LIVS_name'] for k in cs}
kvec=np.array(list(C.values())); cc=np.bincount(ids,minlength=400); assert len(C)==177 and np.min(cc[kvec])>0
prior=read('livs-climate-food-365-r01/country-month-climate.tsv')
prior={(r['country_id'],int(r['month'])):r for r in prior if r['scenario']=='NORMAL'}
previous=read('livs-agri-redesign-r01/monthly-fresh-optimized/monthly-land-water-feed-plan.tsv'); previous={(r['country_id'],int(r['month'])):r for r in previous if r['scenario']=='NORMAL'}
priorp=read('livs-priority-protein-r01/regional-target/priority-monthly-land-water-animal.tsv'); priorp={(r['country_id'],int(r['month'])):r for r in priorp if r['case']=='FEED_TRADE_25'}
export_plan=read('livs-priority-protein-r01/regional-feed-export-field-plan.tsv')
feed_export={c:sum(float(r['water_m3']) for r in export_plan if r['case']=='FEED_TRADE_25' and r['country_id']==c) for c in C}
isle=read('livs-minashiro-south-r02/island-drainage-design.tsv'); isles={r['island']:[] for r in isle}
for r in isle:isles[r['island']].append(int(r['cell']))
intakes=read('livs-priority-protein-r01/priority-water-source-candidates.tsv')
intakes=[r for r in intakes if r['candidate_intake_cell'] not in ('','None','-1')]
fp=B/'livs-protein-supply-r01/water-resource-survey-partition.npz'
fish=np.load(fp); print('fish fields',fish.files,flush=True)
# graph outlet ids 1-based land terminal, or encoded internal lakes; no new sovereignty implied
ids_out, invout=np.unique(out[lid],return_inverse=True)
term=lid[ne[lid]<0]; toid=out[term]
assert all(np.isin(ids_out,toid))
# exact routing, independently intersect all land-cell source contributions with 177 country boundaries
def run(label):
 data=np.load(P/f'{label}-monthly.npz'); a=data['fields'].astype(float)
 lc=data['land'].ravel().astype(float); sc=data['sea'].ravel().astype(float); zz=data['height'].ravel().astype(float)
 days=[31,28,31,30,31,30,31,31,30,31,30,31]
 # weighted per land-area cell. Floats NPZ float32 => small quantization differences, recorded separately.
 frac=lc[coarse]; assert frac.min()>0.
 def field(m,k):return a[m,k].ravel()[coarse]
 def intensive(m,k):return field(m,k)/frac
 def country(vals):return np.bincount(ids,weights=vals,minlength=400)
 rec=[]; ib=[]; bs=[]; ir=[]; ws=[]; eco=[]; monthly_Q=[]; temp_stack=[]; soil_stack=[]; rain_stack=[]
 with tempfile.TemporaryDirectory(dir='/tmp') as p:
  p=Path(p)
  with (p/'graph.bin').open('wb') as f:
   np.array([N],np.int32).tofile(f);land.astype(np.uint8).tofile(f);ne.astype(np.int32).tofile(f);out.astype(np.int32).tofile(f)
  with (p/'inputs.bin').open('wb') as outf:
   for m in range(12):
    # air reference adjusted at fine cell elevation; P/ET/runoff no further statistical downscaling
    T=field(m,0)-.006*elev; Pmm=intensive(m,4); Rmm=intensive(m,5); E=intensive(m,6); snow=intensive(m,7); soil=intensive(m,8)
    temp_stack.append(T.astype(np.float32)); soil_stack.append(soil.astype(np.float32)); rain_stack.append(Pmm.astype(np.float32))
    Q=Rmm*A*1000.; src=np.zeros(N);src[lid]=Q;src.tofile(outf);monthly_Q.append(float(Q.sum()))
    total=np.bincount(invout,weights=Q,minlength=len(ids_out)); 
    for o,v in zip(ids_out,total):
      # monthly water volume at outlet, not peak or actual discharge; includes lake terminal water
      bs.append({'scenario':label,'month':m+1,'outlet_id':int(o),'terminal_kind':'lake' if o>N else 'land_outlet','generated_runoff_m3':round(float(v),4)})
    vals=[country(v) for v in (T,Pmm,Rmm,E,snow,soil)]
    for c,k in C.items():
      tc,prec,rn,et,sn,so=[float(v[k]/cc[k]) for v in vals]; old=prior[c,m+1]; pr=previous[c,m+1]
      cap=rn*cc[k]*A*1000*.30 # theoretical local capture; not legal entitlement or a water source
      need=float(pr['domestic_required_m3'])+float(pr['irrigation_m3'])
      rankp=priorp.get((c,m+1))
      if rankp:
        need=float(rankp['domestic_industry_served_m3'])+float(rankp['human_herd_feed_water_m3'])
      rec.append(dict(scenario=label,country_id=c,name=names[c],month=m+1,area_km2=round(cc[k]*A,4),air_C=round(tc,4),rain_mm=round(prec,4),runoff_mm=round(rn,4),evapotranspiration_mm=round(et,4),snow_avg_mm=round(sn,4),soil_avg_mm=round(so,4),prior_proxy_air_C=float(old['country_air_C']),prior_proxy_rain_mm=float(old['precip_mm']),theoretical_capture30_m3=round(cap,3),prior_crop_or_priority_fixed_need_m3=round(need,3),fixed_need_less_local_capture_m3=round(max(0,need-cap),3),actual_climate_or_supply=False))
    for name,ii in isles.items():
      ji=np.searchsorted(lid,ii); assert np.all(lid[ji]==ii)
      ib.append(dict(scenario=label,island=name,month=m+1,air_C=round(float(T[ji].mean()),4),rain_mm=round(float(Pmm[ji].mean()),4),runoff_mm=round(float(Rmm[ji].mean()),4),site_calibrated=False))
  rr=subprocess.run([str(P/'route'),str(p/'graph.bin'),str(p/'inputs.bin'),str(p/'routed.bin')],capture_output=True,text=True,check=True)
  routed=np.memmap(p/'routed.bin',dtype=np.float64,mode='r',shape=(12,N))
  for m in range(12):
   for r in intakes:
    i=int(r['candidate_intake_cell'])
    ir.append(dict(scenario=label,month=m+1,country_id=r['country_id'],hub_id=r['hub_id'],intake_cell=i,runoff_upstream_m3=round(float(routed[m,i]),3),mean_m3_per_world_second=round(float(routed[m,i])/(days[m]*86400),5),withdrawal_qualified=False))
  del routed
 # Land habitat thermal/water stress gates: candidate labels only, no species match.
 t=np.stack(temp_stack); s=np.stack(soil_stack); rain=np.stack(rain_stack).sum(0); tw=np.average(t,axis=0,weights=days)
 # growing window approx month-scale; plant root water access is not resolved.
 grow=np.sum((t>5)*np.asarray(days)[:,None],axis=0); drydays=np.sum((s<25)*np.asarray(days)[:,None],axis=0)
 hab=np.where(grow<75,0,np.where(drydays>=180,1,np.where(tw>=20,2,np.where(grow>=240,3,4))))
 for c,k in C.items():
  m=ids==k
  for h,n in enumerate(['cold_short_season','dry_soil_stress','warm_moist_candidate','temperate_long_season','cool_season_candidate']):
   eco.append(dict(scenario=label,country_id=c,habitat_screen=n,cells=int(np.sum(hab[m]==h)),area_km2=round(float(np.sum(hab[m]==h))*A,4),species_or_carrying_capacity_qualified=False))
 for c in C:
  a1=[r for r in rec if r['country_id']==c]; oldrain=sum(r['prior_proxy_rain_mm'] for r in a1); newrain=sum(r['rain_mm'] for r in a1)
  cap=sum(r['theoretical_capture30_m3'] for r in a1); need=sum(r['prior_crop_or_priority_fixed_need_m3'] for r in a1)
  ws.append(dict(scenario=label,country_id=c,name=names[c],air_annual_C=round(sum(r['air_C']*d for r,d in zip(a1,days))/365,4),rain_annual_mm=round(newrain,4),previous_proxy_rain_annual_mm=round(oldrain,4),runoff_annual_mm=round(sum(r['runoff_mm'] for r in a1),4),annual_local_capture30_m3=round(cap,3),annual_fixed_need_m3=round(need,3),annual_regional_feed_export_water_m3=round(feed_export[c],3),annual_gap_no_storage_transfer_m3=round(sum(r['fixed_need_less_local_capture_m3'] for r in a1),3),annual_net_gap_even_with_perfect_storage_m3=round(max(0,need+feed_export[c]-cap),3),months_below_need=sum(r['fixed_need_less_local_capture_m3']>0 for r in a1),actual_supply=False))
 # Fisheries survey cells partitioned from previous design; no legal boundaries or fish stocks.
 fishrows=[]
 for kind,key in [('marine','marine_candidate'),('lake','lake_candidate')]:
  v=fish[key].ravel(); ci=np.flatnonzero(v>0); ck=(ci//3000)//10*300+(ci%3000)//10; who=v[ci]; 
  tt=a[:,2].reshape(12,-1)[:,ck]; ice=a[:,3].reshape(12,-1)[:,ck]
  # Broad temperature and open-water candidate window, months only. No biological stock estimates.
  for c,k in C.items():
   sel=who==k
   if not sel.any():continue
   for m in range(12):
    tc=tt[m,sel]; ic=ice[m,sel]
    fishrows.append(dict(scenario=label,kind=kind,country_id=c,month=m+1,survey_cells=int(sel.sum()),surface_C=round(float(tc.mean()),4),ice_equiv_m=round(float(ic.mean()),4),open_temperate_window_cells=int(np.sum((ic<.05)&(tc>=5)&(tc<=30))),window_only_no_stock=True))
 wr(label+'-water-habitat.tsv',fishrows)
 wr(label+'-country-month.tsv',rec);wr(label+'-country-annual.tsv',ws);wr(label+'-island-month.tsv',ib);wr(label+'-basin-month.tsv',bs);wr(label+'-intake-month.tsv',ir);wr(label+'-terrestrial-habitat.tsv',eco)
 vals=[float(l.split()[-1]) for l in rr.stdout.splitlines()]
 result={'country_month_rows':len(rec),'land_cells':int(land.sum()),'country_cells':int(cc[kvec].sum()),'outlet_count':len(ids_out),'outlet_month_rows':len(bs),'lake_terminal_outlets':int(np.sum(ids_out>N)),'intake_rows':len(ir),'island_month_rows':len(ib),'habitat_rows':len(eco),'water_habitat_rows':len(fishrows),'annual_land_runoff_m3':sum(monthly_Q),'max_month_routing_residual_m3':max(abs(x) for x in vals),'relative_routing_residual':max(abs(x)/max(1,v) for x,v in zip(vals,monthly_Q)),'countries_annual_net_gap':sum(r['annual_net_gap_even_with_perfect_storage_m3']>0 for r in ws),'countries_any_month_gap':sum(r['months_below_need']>0 for r in ws),'annual_net_gap_m3':sum(r['annual_net_gap_even_with_perfect_storage_m3'] for r in ws),'routing_log':rr.stdout+rr.stderr,'qualified':False}
 (P/f'{label}-routing-audit.json').write_text(json.dumps(result,indent=2,default=lambda x:x.item()))
 print(label,result,flush=True)
if __name__=='__main__':
 for arg in sys.argv[1:]:run(arg)
