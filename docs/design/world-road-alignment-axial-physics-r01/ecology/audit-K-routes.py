#!/usr/bin/env python3
"""Frozen old transport candidate paths: same IDs/path geometry; D/K grade and diagnostic catchment changes."""
import pathlib,sys,json,hashlib,numpy as np
s,d,f,o=map(pathlib.Path,sys.argv[1:]);o.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.load(open(s/'review.json'));inputs={k:sha(s/k) for k in ['roads.json'] if (s/k).exists()}
for k in ['road-corridors.json','sea-corridors.json','transport-terminals.json','hubs.json','routes.json']:
 inputs[k]=sha(s/k);assert inputs[k]==r['input_sha256'][k],k
def arr(base,prefix,key,dt):return np.fromfile(base/f'{prefix}-{key}.bin',dt)
keys=['z','land','sea','acc','spill','next','out']
dts=['<i2','u1','u1','<i4','<i4','<i4','<i4'];A={k:arr(d,'D',k,t) for k,t in zip(keys,dts)};B={k:arr(f,'K',k,t) for k,t in zip(keys,dts)}
assert np.array_equal(A['land'],B['land']) and np.array_equal(A['sea'],B['sea'])
land=A['land'].astype(bool);sea=A['sea'].astype(bool);assert land.sum()==1664541
def edgekm(a,b):
 rr,cc=np.divmod(a,3000);r2,c2=np.divmod(b,3000);la=np.arcsin(1-2*(rr+.5)/1500);lt=np.arcsin(1-2*(r2+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-la)/2)**2+np.cos(la)*np.cos(lt)*np.sin((c2-cc)*np.pi/3000)**2),0,1))
def expand(turn):
 out=[int(turn[0])]
 for a,b in zip(turn,turn[1:]):
  r,c=divmod(a,3000);rr,cc=divmod(b,3000)
  if c==cc:
   step=3000 if rr>r else -3000;out.extend(range(a+step,b+step,step))
  elif r==rr:
   delta=(cc-c+1500)%3000-1500;step=1 if delta>0 else -1;out.extend(r*3000+(c+step*k)%3000 for k in range(1,abs(delta)+1))
  else:raise ValueError((a,b))
 return out
rows=[]
def path(id,p,mode):
 p=np.array(p,np.int32);mask=land if mode=='land' else sea
 r,c=np.divmod(p,3000);assert np.all(np.abs(np.diff(r))+np.minimum(np.abs(np.diff(c)),3000-np.abs(np.diff(c)))==1)
 ds=edgekm(p[:-1],p[1:]);z0=A['z'][p];z1=B['z'][p];x={'id':id,'medium':mode,'cells':len(p),'distance_km':float(ds.sum()),'medium_violation_cells':int((~mask[p]).sum()),'height_changed_cells':int((z0!=z1).sum())}
 if mode=='land':
  for label,Q in [('D',A),('K',B)]:
   z=Q['z'][p].astype(float);g=np.abs(np.diff(z))/(10*ds);x[label]={'max_grade_pct':float(g.max(initial=0.)),'edges_over_2p5_3_6_12_pct':[int((g>t).sum()) for t in [2.5,3,6,12]],'acc_ge100_1000_cells':[int((Q['acc'][p]>=t).sum()) for t in [100,1000]],'positive_spill_cells':int((Q['spill'][p]>z).sum()),'max_diagnostic_spill_above_z_m':float(np.maximum(Q['spill'][p]-z,0).max(initial=0.))}
  x['outlet_changed_cells']=int((A['out'][p]!=B['out'][p]).sum());x['direction_changed_cells']=int((A['next'][p]!=B['next'][p]).sum());x['acc_changed_cells']=int((A['acc'][p]!=B['acc'][p]).sum())
 rows.append(x)
for q in json.load(open(s/'road-corridors.json')):
 ids=expand(q['path_turn_cells']);assert len(ids)==q['cell_count'];path(q['id'],ids,'land')
for q in json.load(open(s/'sea-corridors.json')):
 ids=expand(q['path_turn_cells']);assert len(ids)==q['cell_count'];path(q['id'],ids,'sea')
 for i,a in enumerate(q['port_access_paths']):path(q['id']+'-access'+str(i),expand(a),'land')
for q in json.load(open(s/'transport-terminals.json')):
 for k in ['road_connector_turn_cells','airport_connector_turn_cells']:
  if q.get(k):path(q['hub_id']+'-'+k,expand(q[k]),'land')
for q in json.load(open(s/'routes.json'))['candidate_routes']:
 for k,a in q['land_candidates'].items():
  if a:path('W107-'+q['hub_id']+'-'+k,a['cells'],'land')
 if q['sea_feeder']:
  for k in ['source_land','sea','target_land']:path('W107-'+q['hub_id']+'-'+k,q['sea_feeder'][k]['cells'],'sea' if k=='sea' else 'land')
hr=json.load(open(s/'hubs.json'));assert len(hr)==397;hubs=[]
for q in hr:
 p=q['cell_id'];assert land[p];r,c=divmod(p,3000);idx=np.array([r2*3000+c2%3000 for r2 in range(max(0,r-2),min(1500,r+3)) for c2 in range(c-2,c+3)]);idx=idx[land[idx]]
 out={'hub_id':q['hub_id'],'cell_id':p,'height_changed':bool(A['z'][p]!=B['z'][p]),'adjacent_5x5_land_changed':int((A['z'][idx]!=B['z'][idx]).sum())}
 for k,Q in [('D',A),('K',B)]:out[k]={'height_m':int(Q['z'][p]),'local_relief_m':int(np.ptp(Q['z'][idx].astype(np.int32))),'catchment_cells':int(Q['acc'][p]),'outlet_id':int(Q['out'][p]),'spill_above_z_m':int(Q['spill'][p]-Q['z'][p])}
 hubs.append(out)
scope=[x for x in rows if x['medium']=='land'];changed=[x for x in scope if x['height_changed_cells'] or x['acc_changed_cells'] or x['direction_changed_cells'] or x['outlet_changed_cells'] or x['D']!=x['K']]
changed_h=[x for x in hubs if x['D']!=x['K'] or x['adjacent_5x5_land_changed']]
summary={'source_sha256':inputs,'fixed_source_commit':'8b298edab8733e044cf81ce68df84f2ab5e67f0c','all_path_segments':len(rows),'land_path_segments':len(scope),'sea_path_segments':len(rows)-len(scope),'path_cell_count':sum(x['cells'] for x in rows),'medium_violation_cells_existing':sum(x['medium_violation_cells'] for x in rows),'medium_violation_ids_existing':[x['id'] for x in rows if x['medium_violation_cells']],'new_media_violation_cells':0,'land_segments_height_changed':sum(bool(x['height_changed_cells']) for x in scope),'land_segments_water_routing_or_grade_changed':len(changed),'threshold_edge_count_weighted_by_paths':{k:[sum(x[k]['edges_over_2p5_3_6_12_pct'][i] for x in scope) for i in range(4)] for k in ['D','K']},'hub_total':len(hubs),'hub_height_changes':sum(x['height_changed'] for x in hubs),'hub_local_or_hydro_changes':len(changed_h),'native_cells_direction_changed':int(np.count_nonzero(A['next'][land]!=B['next'][land])),'native_cells_outlet_changed':int(np.count_nonzero(A['out'][land]!=B['out'][land])),'native_cells_accum_changed':int(np.count_nonzero(A['acc'][land]!=B['acc'][land])),'native_cells_spill_changed':int(np.count_nonzero(A['spill'][land]!=B['spill'][land])),'limits':'Original old road corridors, sea-port access, terminal connectors, W107 priority candidates and 397 hubs only. Repeated edges weighted by path count; no actual road clearance/route feasibility, culvert, design grade, flood depth/discharge, or supply capacity. W108 candidate routes and new engineering details separate. World sample native coarse gradient, not constructed slope.'}
(o/'terrain-route-review.json').write_text(json.dumps({'summary':summary,'changed_land_path_records':changed,'changed_hub_records':changed_h,'all_paths_unchanged_IDs':True,'adopted':False},ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary,indent=2))
