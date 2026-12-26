#!/usr/bin/env python3
"""W109 W59/W61 candidate seasonal ledgers. All runoff is potential and no water source capacity implied."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy import ndimage
p=argparse.ArgumentParser();p.add_argument('--route-dir',type=Path,required=True);p.add_argument('--prefix',required=True);p.add_argument('--climate',type=Path,required=True);p.add_argument('--atlas',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--old-water',type=Path);p.add_argument('--conditional',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
H,W=1500,3000;N=H*W;R=1250;AREA=4*np.pi*R**2/N;A=AREA/1e6;CH,CW=H//5,W//5
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def grid(k,dtype):return np.fromfile(a.route_dir/(a.prefix+'-'+k+'.bin'),dtype=dtype).reshape(H,W)
land=grid('land','u1').astype(bool);sea=grid('sea','u1').astype(bool);lake=grid('lake','i4');out=grid('out','i4');z=grid('z','i2')
assert np.all(~(land&sea));assert np.array_equal(lake>0,~(land|sea))
ids=np.flatnonzero(land.ravel());K,count=np.unique(out.ravel()[ids],return_counts=True);ci=(ids//W//5)*CW+(ids%W//5)
coarse=land.reshape(CH,5,CW,5).mean((1,3));ocean=sea.reshape(CH,5,CW,5).mean((1,3));inland=1-coarse-ocean
checks=[]
def ck(k,v):
 checks.append({'check':k,'pass':bool(v)});assert v,k
ck('coarse fractions',np.allclose(coarse+ocean+inland,1,atol=1e-12))
ck('all cells have terminal',len(K)>0 and np.all(K>0) and count.sum()==len(ids))
ck('all inland outlet ids valid',set(K[K>N]).issubset(set(np.unique(lake[lake>0]))))
keys=['land_P','land_E','runoff','snowfall','melt'];C=np.load(a.climate)
T=np.asarray(C['temperature'],dtype=np.float64);P=np.asarray(C['precip'],dtype=np.float64)
assert T.shape==P.shape==(4,CH,CW)
if a.conditional:
 old=np.load(a.old_water);oldL=old['land_fraction'].astype(float);ck('old W59 fraction matches old W58',np.array_equal(oldL,C['land_fraction']))
 # For conditional comparison only: use previous old land depths on same coarse column, borrow nearest old land depths where new land occupies former ocean-only columns.
 # Match new fine fractions to new mask, without recalculating atmospheric state, temperature or hydrology.
 oldgood=oldL>0
 # Nearest coarse donor with longitude wrap by triple tile; rows not periodic.
 tiled=np.tile(oldgood,(1,3)); nearest=ndimage.distance_transform_edt(~tiled,return_distances=False,return_indices=True)[:,:,CW:2*CW]; y,x=nearest[0],nearest[1]%CW
 donors=(coarse>0)&(~oldgood)
 fields={}
 for k in keys:
  depth=old[k].astype(float)/np.maximum(oldL,1e-12);depth[:,donors]=depth[:,y[donors],x[donors]]
  fields[k]=depth*coarse
 meta={'source':'W59 old seasonal land depths on new land fraction; W58 old P/T fixed open water; nearest old land donor for all-ocean old columns, not new atmospheric run','new_old_ocean_only_coarse_columns':int(donors.sum()),'land_area_of_borrowed_columns_km2':float(coarse[donors].sum()*25*AREA)}
else:
 ck('new climate land fraction',np.allclose(C['land_fraction'],coarse,atol=1e-12,rtol=0));ck('new climate ocean fraction',np.allclose(C['ocean_fraction'],ocean,atol=1e-12,rtol=0));ck('new climate inland fraction',np.allclose(C['inland_fraction'],inland,atol=1e-12,rtol=0))
 fields={k:np.asarray(C[k],dtype=np.float64) for k in keys};meta={'source':'new W109 atmospheric seasonal land budgets on exact final topology'}
for k,v in fields.items():
 ck(k+' shape finite',v.shape==(4,CH,CW) and np.all(np.isfinite(v)))
 ck(k+' nonnegative',v.min()>=-1e-10)
 ck(k+' zero outside land',np.allclose(v[:,coarse==0],0,atol=1e-10,rtol=0))
fields['net_storage']=fields['land_P']-fields['land_E']-fields['runoff']
np.savez_compressed(a.output/'seasonal-water.npz',**fields,land_fraction=coarse)
den=coarse.ravel()[ci];inv=np.searchsorted(K,out.ravel()[ids]);ck('all land maps to coarse and outlet',np.all(den>0) and np.array_equal(K[inv],out.ravel()[ids]))
sums={};values={};total={};sea_total={};inland_total={}
for k,v in fields.items():
 fine=v.reshape(4,-1)[:,ci]/den*A
 agg=np.stack([np.bincount(inv,weights=x,minlength=len(K)) for x in fine])
 expected=v.sum((1,2))*25*A
 ck(k+' coarse→fine→terminal conserved',np.allclose(agg.sum(1),expected,atol=1e-8,rtol=1e-11))
 sums[k]=agg;values[k]=fine;total[k]=expected.tolist();sea_total[k]=agg[:,K<=N].sum(1).tolist();inland_total[k]=agg[:,K>N].sum(1).tolist()
ck('W59 land seasonal mass conserved basin-wise',np.allclose(sums['land_P']-sums['land_E']-sums['runoff'],sums['net_storage'],atol=1e-8,rtol=1e-10))
ck('W59 sea/inland partition conserved',all(np.allclose(np.array(sea_total[k])+inland_total[k],total[k],atol=1e-8,rtol=1e-11) for k in fields))
np.savez_compressed(a.output/'outlet-water-budget.npz',outlet_id=K,land_cells=count,**sums)
at=np.load(a.atlas);terr=at['territorial_index_candidate'];ck('atlas shape and stable five',terr.shape==(H,W) and np.all(land[terr>=175]) if np.all(terr<=179) else terr.shape==(H,W))
names={175:'サーヴェル',176:'ラデーヴァ',177:'タルミール',178:'カディーム',179:'テルマリス'};regions=[]
for code,name in names.items():
 mask=terr.ravel()[ids]==code;area=int(mask.sum())*AREA
 ck(name+' new territorial sizes',int(mask.sum())=={175:2954,176:780,177:137,178:125,179:47}[code])
 ov=out.ravel()[ids][mask];dk=np.unique(ov);v={k:x[:,mask].sum(1).tolist() for k,x in values.items()}
 # external sea terminal land index; inland terminal ID is component label, derive min footprint cell to identify physical owner.
 terminals={int(x):int(terr.ravel()[int(x)-1]) if x<=N else int(terr.ravel()[np.flatnonzero(lake.ravel()==x)[0]]) for x in dk}
 cross=int(sum(1 for x in dk if terminals[int(x)]!=code));internal=np.isin(ov,dk[dk>N])
 region={'id':code,'name':name,'land_cells':int(mask.sum()),'area_km2':area,'seasonal_generation_km3':v,'runoff_origin_and_destination':{'to_sea_km3':values['runoff'][:,mask][:,~internal].sum(1).tolist(),'to_inland_km3':values['runoff'][:,mask][:,internal].sum(1).tolist(),'outlets':len(dk),'outside_territory_terminal_count':cross,'terminal_ids':dk.tolist()},'actual_supply_L':None,'transportable_water_L':None};regions.append(region)
 ck(name+' outlet partition',np.allclose(np.asarray(region['runoff_origin_and_destination']['to_sea_km3'])+region['runoff_origin_and_destination']['to_inland_km3'],v['runoff'],atol=1e-9))
# W61 fixed inland-water footprint; no bed/stage curve direct. Evaluate all 22 components, new two singled out.
pos={int(x):i for i,x in enumerate(K)};rows=[];waterids=np.unique(lake[lake>0]);isol=[1327825,1914778]
for w in waterids:
 cell=np.flatnonzero(lake.ravel()==w);cy=cell//W//5;cx=cell%W//5
 tt=T[:,cy,cx];rain=P[:,cy,cx].sum(1)*A
 ev_proxy=1.25*128*np.clip(.65+.12*np.maximum(tt,0),.15,4.2)*np.clip((tt+2)/4,.1,1)
 ev=ev_proxy.sum(1)*A;runoff=sums['runoff'][:,pos[int(w)]] if int(w) in pos else np.zeros(4);cnt=int(count[pos[int(w)]]) if int(w) in pos else 0
 scenarios=[]
 # Unlike W61 lake-bed scenarios, here potential inflow delivery range addresses unresolved upstream storage; fixed footprint only.
 for label,delivery,em,seep in [('low_loss_full_delivery',1,.75,0),('reference_half_delivery',.5,1,20),('high_loss_no_delivery',0,1.25,60)]:
  s=seep*len(cell)*A;e=ev*em;net=rain+runoff*delivery-e-s
  scenarios.append({'name':label,'runoff_delivery_assumption':delivery,'evap_multiplier':em,'seepage_mm_per_season':seep,'potential_delivered_km3':(runoff*delivery).tolist(),'surface_precip_km3':rain.tolist(),'surface_evap_potential_km3':e.tolist(),'seepage_potential_km3':[s]*4,'signed_net_before_storage_or_overflow_km3':net.tolist(),'annual_signed_net_km3':float(net.sum()),'actual_storage':None,'actual_overflow':None})
 rows.append({'terminal_id':int(w),'water_cells':cell.tolist() if len(cell)<30 else None,'new_isolated_cell':any(i in cell for i in isol),'water_area_km2':len(cell)*AREA,'catchment_cells':cnt,'catchment_area_km2':cnt*AREA,'potential_seasonal_land_runoff_km3':runoff.tolist(),'mean_surface_air_temperature_C':tt.mean(1).tolist(),'scenarios':scenarios,'actual_depth':None,'actual_stage':None,'waterbody_type':None,'potable_water':None,'unresolved_upstream_storage':True})
new=[x for x in rows if x['new_isolated_cell']]
ck('new isolated 2 retained unknown bed',len(new)==2 and all(q['water_cells'] in [[i] for i in isol] for q in new) and all(z.ravel()[i]==-32768 for i in isol))
ck('W61 fixed footprint budget all water cells',np.isclose(sum(x['water_area_km2'] for x in rows),np.count_nonzero(lake)*AREA))
rep={'schema':'WORLD109-W59-W61-water-balance','candidate_only':True,'conditioned_on_old_climate':a.conditional,'input':{'climate':sha(a.climate),'atlas':sha(a.atlas),'routing_prefix':a.prefix,'routing_hashes':{k:sha(a.route_dir/(a.prefix+'-'+k+'.bin')) for k in ['land','sea','lake','out','z']}},'projection':meta,'units':'4 model comparison seasons north spring/summer/autumn/winter, coarse mm-column lands; km3 per season potential. No conversion to game 14 world-day water demand. No measured potable supply.','fine_cell_area_km2':AREA,'land_cells':len(ids),'sea_outlet_count':int((K<=N).sum()),'inland_outlet_count':int((K>N).sum()),'global_land_seasonal_budget_km3':total,'to_sea_land_budget_km3':sea_total,'to_inland_land_budget_km3':inland_total,'five_regions':regions,'fixed_water_footprint_all':rows,'new_isolated_water_sites':new,'W61_limit':'fixed mask only; no bed or storage curve for new water, upstream lake storage not recalculated. W61 earlier stage results cannot be copied; delivery/loss bracket only, not permanent/seasonal classification.','checks':checks,'passed':sum(q['pass'] for q in checks)}
(a.output/'water-review.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n')
print('checks',len(checks),'land',len(ids),'outlets',len(K),'water footprints',len(rows),'isolated',[(q['water_cells'],q['catchment_cells'],sum(q['potential_seasonal_land_runoff_km3']),[s['annual_signed_net_km3'] for s in q['scenarios']]) for q in new])
for x in regions:print(x['name'],sum(x['seasonal_generation_km3']['runoff']),x['runoff_origin_and_destination']['outlets'],x['runoff_origin_and_destination']['outside_territory_terminal_count'])

