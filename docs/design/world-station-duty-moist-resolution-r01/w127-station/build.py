from pathlib import Path
import json, copy, math, hashlib, collections, itertools,numpy as np
P=Path(__file__).resolve().parent.parent; O=P/'w127-station'
exec(compile((P/'w126-access/build.py').read_text().split('def construct(')[0],'w126','exec'))
OUT=Path(__file__).resolve().parent; P=OUT.parent
sourcefile=P/'w126-access/station-network.json'; base=json.load(open(sourcefile))
sourcepilot={p['hub_id']:p for p in old['pilots']}
def sig(x):return [(p['hub_id'],p['terrain'],[(e['id'],e['from'],e['to']) for e in p['added_edges']],[(n['id'],n['x_m'],n['y_m'],n['z_m']) for n in p['new_nodes']]) for p in x['pilots']]
def area(q):
 a,b,c,d=np.array(q);return abs(np.cross(b-a,d-a))
def build():
 result=copy.deepcopy(base); rows=[]; reject=collections.Counter(); tests=collections.Counter()
 for p in result['pilots']:
  h,t=p['hub_id'],p['terrain'];s=sampler(sourcepilot[h],t); nodes={n['id']:n for n in p['new_nodes']}
  fixed=[]; qparts=[]; em=[]
  for ed in p['added_edges']:
   if not ed['geometry_pass']:continue
   if ed.get('geometry_class')=='station_connector_candidate':continue
   width=1.5 if ed['kind']=='inclined_lift' else ed.get('footprint_halfwidth_m',1.2)
   for a,b in zip(ed['points_xyz_m'],ed['points_xyz_m'][1:]):
    st=strip(a,b,width)
    if st:fixed.append((ed['id'],'track_or_path',st))
   if ed['kind']=='inclined_lift':
    er=ed['parameters']['emergency_egress'];pts=er['points_xyz_m']
    # straight strip enclosing the side stair, and its two access connectors
    for a,b in [(pts[0],pts[-1])]+list(er['platform_connectors_xyz_m']):
     st=strip(a,b,1.2)
     if st:fixed.append((ed['id'],'egress',st))
  for sta in p['terminal_nodes']:
   fixed.append((sta['node_id'],'common',sta['common_circulation_polygon_xy_m']))
   for d in sta['docks']:
    qparts.append((sta,d))
    for name,poly in d['polygons_xy_m'].items():
     if name not in ['common_circulation','queue']:fixed.append((d['dock_node_id'],name,poly))
  queues={d['dock_node_id']:d['polygons_xy_m']['queue'] for sta,d in qparts}
  for sta,d in sorted(qparts,key=lambda q:(not any(v in q[1]["dock_node_id"] for v in ["E00155_3","E00063_3"]),q[1]["dock_node_id"])):
   did=d['dock_node_id']; oldq=np.array(queues[did]); vx=(oldq[1]-oldq[0])/2; vy=(oldq[3]-oldq[0])/1.5; z=nodes[did]['z_m']
   # Identify which lateral side touches transfer arm based on distance to shared center.
   center=np.mean(sta['common_circulation_polygon_xy_m'],axis=0)
   edge0=(oldq[0]+oldq[1])/2;edge1=(oldq[2]+oldq[3])/2
   origin=oldq[0] if np.linalg.norm(edge0-center)<np.linalg.norm(edge1-center) else oldq[3]
   vout=vy if np.allclose(origin,oldq[0]) else -vy
   # Maintain exact existing queue, add upstream towards common and outward.
   opts=[]
   maxup=max(0,np.dot(origin-center,vx)-1.2)
   for add in sorted(set([0.0,*[.25*i for i in range(1,math.floor(maxup*4)+1)]])):
    for w in np.arange(1.5,6.01,.25):
     ar=(2+add)*w;slots=math.floor((ar+1e-8)/1.5)
     if slots<=2 or slots>8:continue
     a=origin-add*vx;b=origin+2*vx
     poly=[q.tolist() for q in (a,b,b+w*vout,a+w*vout)]
     opts.append((slots,ar,add,w,poly))
   opts.sort(key=lambda a:(-a[0],a[1],a[2],a[3]))
   selected=None
   for slots,ar,add,w,poly in opts:
    tests['candidate_polygons']+=1
    rs=checks(poly,z,s,polys[h],3.0)
    if not rs:
     for oid,kind,f in fixed:
      if bounds_conf(poly,f):
       tests['SAT_fixed']+=1
       if hit(poly,f):rs='overlap_'+kind;break
    if not rs:
     for oid,q in queues.items():
      if oid!=did and bounds_conf(poly,q):
       tests['SAT_queue']+=1
       if hit(poly,q):rs='overlap_queue';break
    if rs:reject[rs]+=1;continue
    selected=(slots,ar,add,w,poly);break
   if selected:
    cap,ar,add,w,q=selected;queues[did]=q;d['queue_capacity_persons']=cap;d['queue_area_m2']=ar;d['polygons_xy_m']['queue']=q
   else:cap,ar=2,3
   rows.append(dict(hub=h,terrain=t,dock=did,lift=d['lift_edge_id'],terminal=sta['node_id'],slots_before=2,slots_after=cap,area_before_m2=3,area_after_m2=ar,queue_geometry_changed=selected is not None))
 result['status']='WORLD127 conditional queue capacity; W126 inherited 3m formation (not certified). Expanded queue polygons screened at 3m and against facility, original tracks, egress, shared core, dock, arms, other queue.'; result['w127']={'source_sha256':digest(sourcefile),'capacity_per_m2':1/1.5,'queue_slots_cap':8,'demand_change':False,'single_cabin':True,'rows':rows,'counts':dict(tests),'rejections':dict(reject)}
 assert sig(result)==sig(base)
 return result
if __name__=='__main__':
 result=build()
 def write(name,x):(OUT/name).write_text(json.dumps(x,indent=2)+'\n')
 write('queue-expanded.json',result)
 flow=copy.deepcopy(result)
 for p in flow['pilots']:
  for st in p['terminal_nodes']:st['shared_passage_persons_per_hour']=720
  for e in p['added_edges']:
   if e.get('geometry_class')=='station_connector_candidate':e['provisional_persons_per_hour']=720
 flow['w127']['passage_assumption']={'persons_per_hour':720,'persons_per_5s_tick':1,'transfer_arm_width_m':1.8,'specific_flow_people_m_s':720/3600/1.8,'not_measured':True}
 flow['status']+=' Counterflow rate increased provisionally from 360 to 720 person/h, no geometry alteration beyond screened queue. Nominal 25s dwell unchanged.'
 write('flow-expanded.json',flow);write('station-network.json',flow)
 head=copy.deepcopy(flow)
 for p in head['pilots']:
  for e in p['added_edges']:
   if e['kind']!='inclined_lift':continue
   c=e['cycle']; tr=c['travel_seconds_one_way']; dt=35; cy=2*(tr+dt)
   c.update(dwell_seconds_each_terminal=dt,roundtrip_cycle_seconds=cy,headway_seconds_per_direction=cy,shared_persons_per_hour=16*3600/cy)
   e['provisional_persons_per_hour']=c['shared_persons_per_hour']
 head['w127']['dwell_assumption']={'seconds':35,'nominal_door_width_m':1.0,'boarding_alighting_people_max':16,'hypothetical_single_file_service_people_s':.6,'fixed_overhead_s':8,'note':'35 s is 16/.6+8≈34.7; empirical mixed-profile throughput unverified'}
 write('dwell35.json',head)
 for x in [result,flow,head]:
  r=[a for a in x['w127']['rows'] if a['terrain']=='Hstrict']; print(len(r),sum(a['slots_after'] for a in r),sum(a['area_after_m2'] for a in r),collections.Counter(a['slots_after'] for a in r),flush=True)
 print(result['w127']['counts'],result['w127']['rejections'])
