#!/usr/bin/env python3
"""Independent route/pilot readback on exact K4 D8; profile is hypothetical geometry, not constructed infrastructure."""
import pathlib,sys,json,csv,hashlib,numpy as np
from scipy import ndimage
b,src,pil,o=map(pathlib.Path,sys.argv[1:]);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
z=np.fromfile(b/'Hstrict-z.bin','<i2');acc=np.fromfile(b/'Hstrict-acc.bin','<i4');spill=np.fromfile(b/'Hstrict-spill.bin','<i4');L=np.fromfile(b/'D-land.bin','u1').astype(bool);assert h(b/'Hstrict-z.bin')=='64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b'
near=ndimage.maximum_filter(acc.reshape(1500,3000),size=7,mode=('nearest','wrap')).ravel()
hubs={r['hub_id']:r['cell_id'] for r in json.load(open(src/'hubs.json'))};old={r['id']:r for r in json.load(open(src/'road-corridors.json'))}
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
def stats(p):
 p=np.array(p,np.int32);assert len(p)>1 and L[p].all();r,c=np.divmod(p,3000);dr=np.diff(r);dc=np.diff(c);assert np.all(abs(dr)+np.minimum(abs(dc),3000-abs(dc))==1)
 lat=np.arcsin(1-2*(r+.5)/1500);lon=(c+.5)*2*np.pi/3000-np.pi
 ds=2500*np.arcsin(np.clip(np.sqrt(np.sin(np.diff(lat)/2)**2+np.cos(lat[:-1])*np.cos(lat[1:])*np.sin(np.diff(lon)/2)**2),0,1));g=abs(np.diff(z[p].astype(float)))/(10*ds)
 f=(spill[p]-z[p]).astype('i4');a=acc[p];n=near[p]
 return p,ds,{'cells':len(p),'distance_km':float(ds.sum()),'grade_max_pct':float(g.max()),'grade_above_2p5_3_6_12':[int((g>v+1e-9).sum()) for v in [2.5,3,6,12]],'acc_ge100':int((a>=100).sum()),'acc_ge1000':int((a>=1000).sum()),'near_acc_ge1000':int((n>=1000).sum()),'spill_positive_cells':int((f>0).sum()),'spill_proxy_max_m':int(f.max(initial=0)),'spill_positive_per100km':float((f>0).sum()*100/ds.sum()),'acc1000_per100km':float((a>=1000).sum()*100/ds.sum()),'no_physical_discharge':True}
def profile(p,ds,q):
 if not q.get('feasible_mathematical_profile'):return {'mathematical_feasibility_reported':False,'facility_verified':False}
 x=np.asarray(q['cell_center_deck_m'],dtype=float);assert x.shape==p.shape and np.isfinite(x).all()
 maxg=float((abs(np.diff(x))/(10*ds)).max());limit=q['grade_limit_pct'];offset=x-z[p];under=int(((spill[p]>x+1e-7)&(spill[p]>z[p])).sum())
 assert maxg<=limit+1e-8 and abs(maxg-q['max_profile_grade_pct'])<1e-8
 assert abs(float(offset.max(initial=0))-q['max_positive_offset_m'])<1e-8 and abs(float((-offset).max(initial=0))-q['max_negative_offset_m'])<1e-8
 assert under==q['profile_below_diagnostic_spill_cells'],(under,q['profile_below_diagnostic_spill_cells'])
 return {'mathematical_feasibility_reported':True,'grade_limit_pct':limit,'mathematical_grade_max_pct':maxg,'offset_above_ground_max_m':float(offset.max(initial=0)),'offset_below_ground_max_m':float((-offset).max(initial=0)),'profile_below_diagnostic_spill_cells':under,'profile_below_ground_cells':int((offset<-1e-8).sum()),'profile_above_ground_cells':int((offset>1e-8).sum()),'endpoint_offsets_m':[float(offset[0]),float(offset[-1])],'facility_verified':False,'limits':'Mathematical grade path only. Offsets are not designed fill/cut/bridge/tunnel. Below diagnostic spill is flag for separate engineering, not flood depth.'}
rows=[];paths=[];route_count=0;ran=0;missing=0;prof_count=0
for r in json.load(open(pil)):
 rid=r['route_id'];a=old[rid];assert a['from_hub']==r['from_hub'] and a['to_hub']==r['to_hub']
 op=r['original_path_cells'];assert op==expand(a['path_turn_cells']);assert op[0]==hubs[r['from_hub']] and op[-1]==hubs[r['to_hub']]
 p,ds,u=stats(op);ref=r['original_path_stats']['variants']['H'];assert u['acc_ge100']==ref['acc_ge100_ge1000'][0] and u['acc_ge1000']==ref['acc_ge100_ge1000'][1] and u['spill_positive_cells']==ref['spill_positive_cells'] and u['spill_proxy_max_m']==ref['max_diagnostic_spill_above_z_m']
 base={'route_id':rid,'from_hub':r['from_hub'],'to_hub':r['to_hub'],'legacy':u,'candidate':{}}
 k=r['comparisons']['H'];base['fixed_profile']={}
 for label in ['fixed_deck_6pct','fixed_deck_12pct']:
  base['fixed_profile'][label]=profile(p,ds,k[label]);prof_count+=1
 for name,v in k['reroutes'].items():
  if v is None:base['candidate'][name]={'path_found':False,'scope':'No path in particular bounded candidate search, not global impossibility'};missing+=1;continue
  pp,d2,w=stats(v['path_cells']);assert pp[0]==p[0] and pp[-1]==p[-1]
  assert abs(w['distance_km']-v['distance_km'])<2e-6
  assert v['medium_violations']==0 and w['cells']==v['cells']
  ref=v['variants']['H'];assert w['acc_ge100']==ref['acc_ge100_ge1000'][0] and w['acc_ge1000']==ref['acc_ge100_ge1000'][1] and w['spill_positive_cells']==ref['spill_positive_cells'] and w['spill_proxy_max_m']==ref['max_diagnostic_spill_above_z_m']
  lim=v['grade_limit_pct'];assert lim is None or w['grade_max_pct']<=lim+1e-8
  delta={i:w[i]-u[i] for i in ['distance_km','acc_ge100','acc_ge1000','near_acc_ge1000','spill_positive_cells','spill_proxy_max_m','spill_positive_per100km','acc1000_per100km']}
  e={'path_found':True,'actual_native_geometry_metrics':w,'change_vs_legacy_Hstrict':delta,'grade_limit_pct':lim,'water_penalty_diagnostic':v['water_penalty_diagnostic'],'profile':None,'adoption':False}
  if 'profile_6pct' in v:e['profile']=profile(pp,d2,v['profile_6pct']);prof_count+=1
  base['candidate'][name]=e;rows.append({'route':rid,'candidate':name,**{n:w[n] for n in ['cells','distance_km','grade_max_pct','acc_ge100','acc_ge1000','near_acc_ge1000','spill_positive_cells','spill_proxy_max_m']},**{n+'_change':x for n,x in delta.items()},'facility_verified':False});paths.append((rid,name,pp));ran+=1
 # Compare water-penalty intervention within same grade cap; no change in candidate definition.
 base['water_penalty_matched_comparison']={}
 for n in ['6','12','None']:
  x,y=base['candidate'][n+'_water0'],base['candidate'][n+'_water1']
  if x['path_found'] and y['path_found']:
   a0,a1=x['actual_native_geometry_metrics'],y['actual_native_geometry_metrics'];base['water_penalty_matched_comparison'][n]={k:a1[k]-a0[k]for k in ['distance_km','acc_ge100','acc_ge1000','near_acc_ge1000','spill_positive_cells','spill_proxy_max_m','spill_positive_per100km','acc1000_per100km']}
 route_count+=1
 # Keep original IDs and ordered paths existing from source, summary does not duplicate array list.
 r0=locals().setdefault if False else None
 if route_count==1:receipt=[]
 receipt.append(base)
report={'pilot_source_sha256':h(pil),'fixed_hub_source_sha256':h(src/'hubs.json'),'fixed_legacy_road_source_sha256':h(src/'road-corridors.json'),'terrain_AND_drainage_SHA':{k:h(b/f'Hstrict-{k}.bin') for k in ['z','land','acc','spill','next','out']},'seven_pilot_routes':route_count,'candidate_paths_independently_verified':ran,'candidate_paths_no_result':missing,'profile_math_checks':prof_count,'records':receipt,'actual_candidate_path_contact_metrics':True,'final_facility_or_build_verified':False,'limits':'Exact Hstrict native geometry and D8 screening; contact counts and diagnostic spill proxy only. Route search gave candidates, not permission, road works, flow or flood model. Seven pilot records not universal confirmation.'}
(o/'pilot-engineering-audit.json').write_text(json.dumps(report,indent=2)+'\n')
with open(o/'pilot-route-contact-comparison.csv','w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('routes',route_count,'path checks',ran,'no path',missing,'profile checks',prof_count)
