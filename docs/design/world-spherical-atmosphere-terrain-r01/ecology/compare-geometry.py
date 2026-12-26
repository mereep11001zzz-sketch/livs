#!/usr/bin/env python3
"""Same high plateau/coast sites and road constraints for D,F,K; no final facility or climate approval."""
import pathlib,sys,json,hashlib,numpy as np
d,f,k,o,src,sites=map(pathlib.Path,sys.argv[1:]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
land=np.fromfile(d/'D-land.bin','u1').reshape(1500,3000).astype(bool)
z={n:np.fromfile(p/f'{n}-z.bin','<i2').reshape(1500,3000) for n,p in [('D',d),('F',f),('K',k)]}
for n,p in [('F',f),('K',k)]:assert np.array_equal(land,np.fromfile(p/f'{n}-land.bin','u1').reshape(1500,3000))
q=np.load(o/'frozen-land-corridor-edges.npz');a,b=q['cell_a'],q['cell_b'];dist=q['distance_m'];weight=q['visits'];cap=q['max_delta_m'];thresholds=np.array([.025,.03,.06,.12]);dp=q['D_pass_2p5_3_6_12'];roads={}
for n,v in z.items():
 delta=np.abs(v.ravel()[a].astype(np.int32)-v.ravel()[b]);passed=delta[:,None]<=dist[:,None]*thresholds+1e-9
 new=dp&~passed;recovery=~dp&passed;bad=delta>cap
 roads[n]={'native_height_sha':sha({'D':d,'F':f,'K':k}[n]/f'{n}-z.bin'),'weighted_grade_failures':(weight[:,None]*(~passed)).sum(0).tolist(),'new_unique_threshold_failures_vs_D':new.sum(0).tolist(),'new_weighted_threshold_failures_vs_D':(weight[:,None]*new).sum(0).tolist(),'recovered_unique_threshold_failures_vs_D':recovery.sum(0).tolist(),'recovered_weighted_threshold_failures_vs_D':(weight[:,None]*recovery).sum(0).tolist(),'constraint_violating_unique_edges':int(bad.sum()),'weighted_constraint_violations':int(weight[bad].sum()),'D_invalid_all_remaining':int(np.sum((~dp.any(1))&(~passed.any(1)))),'K_non_corridor_changed_cells_vs_F':None}
 assert np.all(delta>=0)
# Fixed W62 old circle locations; plateau/south and 17-region geometry summaries. No new climate threshold.
site_list=json.load(open(src/'biome-review.json'))['representative_regions'];lat=np.arcsin(1-2*(np.arange(1500)+.5)/1500)[:,None];lon=((np.arange(3000)+.5)*2*np.pi/3000-np.pi)[None,:]
regional={}
for s in site_list:
 lo,la=np.radians(s['lon_lat']);m=2500*np.arcsin(np.clip(np.sqrt(np.sin((lat-la)/2)**2+np.cos(lat)*np.cos(la)*np.sin((lon-lo)/2)**2),0,1))<=s['radius_km'];mask=m&land;assert mask.any()
 regional[s['id']]={'frozen_lonlat':s['lon_lat'],'radius_km':s['radius_km'],'cells':int(mask.sum()),'height':{n:{'min_m':int(v[mask].min()),'p05_p50_p95_m':np.percentile(v[mask],[5,50,95]).tolist(),'max_m':int(v[mask].max()),'fraction_below_300m':float((v[mask]<=300).mean()),'fraction_above_3000m':float((v[mask]>=3000).mean())} for n,v in z.items()}}
data=json.load(open(sites));ss=data['sites'];rows=[];group={}
for s in ss:
 i=s['native_cell_id'];assert land.ravel()[i]==s['D_native_land'];row={k:s[k] for k in ['id','group','role','native_cell_id','D_coastline_distance_km','D_native_land']};row.update(height_m={n:int(v.ravel()[i]) if land.ravel()[i] else None for n,v in z.items()});rows.append(row);group.setdefault(s['group'],[]).append(row)
for g,rr in group.items():
 q0={r['role']:r for r in rr};assert len(rr)==3
 group[g]={'fixed_points':rr,'geometry':{}}
 for n in z:
  coast=next((r for r in rr if r['role']=='coastal'),None);ridge=next((r for r in rr if r['role']=='highland'),None);inside=next((r for r in rr if r['role'] in ['interior','opposite_coastal']),None)
  def ht(x):return x['height_m'][n] if x else None
  c,h,i=map(ht,[coast,ridge,inside]);group[g]['geometry'][n]={'coast_lowland':c is not None and c<=300 and coast['D_coastline_distance_km']<=20,'highland_coast_delta_m':None if c is None or h is None else h-c,'highland_interior_delta_m':None if h is None or i is None else h-i,'highland_coast_ge150':c is not None and h is not None and h-c>=150,'highland_interior_ge100':h is not None and i is not None and h-i>=100}
# Broad non-road relief preservation: no artificial flat band accepted by simple road score.
mask=np.zeros(4500000,bool);mask[np.unique(np.r_[a,b])]=True;mask=mask.reshape(1500,3000)
nonroad=land&~mask;road=land&mask
for nm,v in z.items():
 roads[nm]['nonroad_changed_vs_F_cells']=int((v[nonroad]!=z['F'][nonroad]).sum());roads[nm]['nonroad_abs_change_vs_F_p50_p95_max_m']=np.percentile(np.abs(v[nonroad].astype('i4')-z['F'][nonroad]),[50,95,100]).tolist();roads[nm]['road_node_changed_vs_F_cells']=int((v[road]!=z['F'][road]).sum())
# Neighborhood relief check, distinct from centerline edge caps; avoid interpreting low route slopes as flat landscape.
from scipy import ndimage
near=ndimage.maximum_filter(mask.astype(np.uint8),size=7,mode=('nearest','wrap')).astype(bool)&land
surround=near&~mask
neighborhood={}
for name,Q in z.items():
 q=Q.astype(np.float32);dx=(2*1250000*np.arcsin(np.cos(lat)*np.sin(np.pi/3000)));dy=1250000*np.abs(np.diff(lat[:,0]));gx=np.maximum(np.where(np.roll(land,1,1),np.abs(q-np.roll(q,1,1))/dx,0),np.where(np.roll(land,-1,1),np.abs(q-np.roll(q,-1,1))/dx,0));gy=np.zeros_like(q);ns=np.abs(np.diff(q,axis=0))/dy[:,None]*(land[1:]&land[:-1]);gy[1:]=ns;gy[:-1]=np.maximum(gy[:-1],ns);slope=100*np.hypot(gx,gy)
 neighborhood[name]={key:{'cells':int(select.sum()),'slope_p50_p95_p99_pct':np.percentile(slope[select],[50,95,99]).tolist(),'fraction_over_12pct':float((slope[select]>12).mean()),'fraction_over_25pct':float((slope[select]>25).mean())} for key,select in [('nearby_nonroad_land_7x7',surround),('all_nonroad_land',nonroad),('all_land',land)]}
out={'neighborhood_relief':neighborhood,'roads':roads,'native_geography_17_fixed_sites':regional,'W114_36_point_groups':group,'source_group_SHA256':sha(sites),'old_region_source_SHA256':sha(src/'biome-review.json'),'road_edge_SHA256':sha(o/'frozen-land-corridor-edges.npz'),'adopted':False,'limits':'Fixed native center gradient and regional relief, not detailed road design, flood depths, reservoir yields or final geography. 3000m area is plateau diagnostic not a new acceptance gate.'}
(o/'K-geometry-comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'roads':roads,'plateau':regional.get('C1-P'),'south':regional.get('C1-S')},indent=2))
