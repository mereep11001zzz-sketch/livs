#!/usr/bin/env python3
"""Candidate metric compact WORK floors. Existing W124 15 records preserved byte-semantically."""
from pathlib import Path
import sys, json, math, copy, hashlib, itertools
P0=Path(__file__).resolve().parent; P=P0.parent
sys.path.insert(0,str(P/'w124-facilities'))
from build import layout,site,path_hits,overlap
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
W=json.load(open(P/'w124-facilities/facility-candidates.json'))
T=json.load(open(P/'w123-terrain/pilot-network.json'))
old_path=P/'w124-access/network-candidate.json'
def load_path(p):return json.load(open(p))
def line_arrays(doc,hub):
 # W124 and anticipated W125 schema: lists of selected physical 3D path segments, not speculative candidates.
 if doc is None:return []
 pil=next((r for r in doc['pilots'] if r['hub_id']==hub and r.get('terrain')=='Hstrict'),{})
 es=pil.get('selected_edges',pil.get('added_edges',[]))
 out=[]
 for e in es:
  if not e.get('geometry_pass',True):continue
  if e.get('selected') is False:continue
  pts=e.get('points_xyz_m',e.get('points',[]))
  if pts:out.extend(zip(pts,pts[1:]))
 return out
def compact_program(c,g,floors):
 base=layout('WORK',c,g,one_row=True)
 # All functional room widths are unchanged from W124; mandatory egress/accessible core repeated each floor.
 rooms=[q for q in base['rooms'] if q['name']!='spine']
 # Accessible WC and general toilet each floor while shared utility room stays ground.
 rooms=[q for q in rooms if q['name'] not in ['accessible WC','general toilets']]
 # Each floor has double egress cores and accessible vertical circulation, washrooms; all connect to corridor.
 core=[('stair A',6.8,6.4,0),('lift/lobby',4.4,6.4,0),('accessible WC',2.6,6.4,0),('general toilets',4.8,6.4,0),('stair B',6.8,6.4,0)]
 # Ground-level reception and utility placed first; other rooms greedily distributed.
 bins=[[] for i in range(floors)]; sizes=[0.]*floors
 baseground={'reception','storage/server','utility/cleaning'}
 for r in rooms:
  if r['name'] in baseground:bins[0].append(r);sizes[0]+=r['w_m']
 for r in sorted([r for r in rooms if r['name'] not in baseground],key=lambda q:(-q['w_m'],q['name'])):
  i=min(range(floors),key=lambda j:(sizes[j],j));bins[i].append(r);sizes[i]+=r['w_m']
 # Align all vertical cores across floors. Floor gaps are labelled flexible support/expansion, not assigned capacity.
 length=max(sizes)+sum(r[1] for r in core)+.6;width=9.; y=-width/2+.3; plans=[]
 for i,b in enumerate(bins):
  rr=[]; xx=-length/2+.3
  for name,w,d,slots in core[:-1]:
   rr.append({'name':name,'x_m':xx,'y_m':y,'w_m':w,'d_m':d,'slots':slots,'door_clear_m':.9,'door_on_corridor':True,'role':'vertical_or_wash_core'}); xx+=w
  for q in b:
   z=copy.deepcopy(q);z['x_m']=xx;z['y_m']=y
   rr.append(z);xx+=q['w_m']
  end=length/2-.3-core[-1][1]
  if end-xx>1e-7:
   rr.append({'name':'flex/empty support area','x_m':xx,'y_m':y,'w_m':end-xx,'d_m':6.4,'slots':0,'door_clear_m':.9,'door_on_corridor':True});xx=end
  name,w,d,slots=core[-1]
  rr.append({'name':name,'x_m':xx,'y_m':y,'w_m':w,'d_m':d,'slots':slots,'door_clear_m':.9,'door_on_corridor':True,'role':'vertical_or_wash_core'})
  rr.append({'name':'spine','x_m':-length/2+.3,'y_m':y+6.4,'w_m':length-.6,'d_m':2.,'slots':0,'door_clear_m':1.2,'door_on_corridor':True})
  # Internal physical core subdivisions (not new rooms for overlap check).
  core_geometry={'stairA_origin_xy_m':[rr[0]['x_m'],rr[0]['y_m']],'stairB_origin_xy_m':[rr[-2]['x_m'],rr[-2]['y_m']],'stair_main_run_m':3.3,'stair_landing_m':1.5,'stair_two_flights_width_m':3.3,'stair_riser_m':.15,'stair_tread_m':.3,'stairs_per_floor':24,'lift_shaft_m':[2.8,3.1],'lift_car_m':[1.6,2.1],'lift_door_clear_m':.9,'lift_waiting_clear_m':[1.8,1.8],'lift_rated_mass_candidate_kg':630}
  plans.append({'floor_index':i,'z_offset_m':3.6*i,'rooms':rr,'work_pods':sum(q['name']=='work pod' for q in rr),'desk_slots':sum(q['slots'] for q in rr if q['name']=='work pod'),'vertical_cores':core_geometry})
 cap=sum(z['desk_slots'] for z in plans); assert cap>=c
 # Lift operating assumption: 6 passengers per completed cycle; 3min full cycle, 120 total movements/h conservatively.
 lift_cap=6*20;gate=min(g,lift_cap,base['physical_nominal_gate_h'])
 staff=base['staff_by_role'].copy();staff['vertical_facility_support']=1
 return {**base,'length_m':length,'width_m':width,'floors':floors,'floor_to_floor_m':3.6,'height_to_roof_m':3.6*floors,'gross_area_m2':length*width*floors,'footprint_area_m2':length*width,'layout_variant':'compact_single_loaded_multistorey','rooms':plans[0]['rooms'],'floor_plans':plans,'physical_nominal_concurrent':cap,'physical_nominal_gate_h':gate,'staff_by_role':staff,'staff_required_simultaneous':sum(staff.values()),'two_end_exits':True,'two_separate_vertical_stair_cores':True,'vertical_lift_throughput_h_candidate':lift_cap,'lift_cycle_s_candidate':180,'lift_passengers_per_cycle_candidate':6,'lift_service_verified':False,'protected_stairs_fire_safety_verified':False,'second_exit_ground_access_verified':False,'spine_center_local_y_m':width/2-.3-1.0,'shared_facilities_note':'One shared reception and utility: all floors use common lift, stairs and entrance. No existing adjacent school/shop/clinic moved or vertical support presumed.'}
def run(current_access=None,tag=''):
 out=copy.deepcopy(W);frozen=[r for r in out['facilities'] if r['pass']]
 old=load_path(old_path);new=load_path(current_access) if current_access else None
 changed=[]
 for r in out['facilities']:
  if r['pass']:continue
  hub=r['hub_id'];f=r['original_budget'];p=next(q for q in T['pilots'] if q['hub_id']==hub);n=next(q for q in p['nodes'] if q['id']==r['node_id'])
  used=[box for q in frozen if q['hub_id']==hub for box in (q['placement']['bbox_m'],q['placement']['approach_bbox_m'])]
  lines=line_arrays(old,hub)+line_arrays(new,hub)
  opts=[];chosen=None
  for floors in [2,3,4,5]:
   lay=compact_program(f['concurrent'],f['persons_h'],floors)
   s,rej=site(p,n,lay,used,lines)
   opts.append({'floors':floors,'footprint_area_m2':lay['footprint_area_m2'],'gross_area_m2':lay['gross_area_m2'],'length_m':lay['length_m'],'width_m':lay['width_m'],'height_to_roof_m':lay['height_to_roof_m'],'nominal_desks':lay['physical_nominal_concurrent'],'lift_gate_h':lay['physical_nominal_gate_h'],'geometry_pass':bool(s),'rejections':rej,'layout':lay,'placement':s})
   if s and lay['physical_nominal_gate_h']>=f['persons_h'] and chosen is None:chosen=(lay,s)
  r['W124_rejected_layout_preserved']=copy.deepcopy(r['layout']);r['W125_variant_options']=opts
  if chosen:
   lay,s=chosen;r['layout']=lay;r['placement']=s;r['pass']=r['geometry_screen_pass']=True;r['conditional_capacity']=f.copy();r['persons_h']=f['persons_h'];r['concurrent']=f['concurrent'];r['unresolved_reason']=None;r['operational_assumption']='conditional replay assumes lift/egress/ground structural capacity and staffed utility service. Second grade-level exit, fire protection, permit, utility, actual operating staff and structural safety NOT verified.'
   req=r['service_requirements'];req['staff_by_role']=lay['staff_by_role'];req['staff_required_simultaneous']=lay['staff_required_simultaneous'];req['peak_connected_electric_kw_design']=round(lay['gross_area_m2']*.055+8,2);req['potable_water_l_day_sizing']=(f['concurrent']+lay['staff_required_simultaneous'])*25;req['utility_basis']='same W124 55W/m² planning +8kW candidate lift connected load; 25 L/person/day nominal; not verified potential utility supply'
   req['vertical_lift_power_and_maintenance_verified']=False
   frozen.append(r)
  else:r['unresolved_reason']='no same-node compact multi-storey option under combined corridor/formation/access geometry, preserve zero W124 capacity'
  changed.append({'hub_id':hub,'facility_id':r['facility_id'],'geometry_pass':r['pass'],'selected_floors':r['layout'].get('floors') if r['pass'] else None,'selected_footprint_m2':r['layout'].get('footprint_area_m2') if r['pass'] else None,'options':[{k:v for k,v in o.items() if k not in ['layout','placement','rejections']} for o in opts]})
  print(changed[-1],flush=True)
 out['W125_compact_changes']=changed;out['status']='W125 NEW COMPACT WORK geometry candidate only; 15 W124 passing records frozen. Multiple floors, lift, staffing/utility and egress candidate unverified. No residence/place ID change.'
 out['source_sha256']['W124_facilities']=sha(P/'w124-facilities/facility-candidates.json');out['source_sha256']['W124_access']=sha(old_path)
 if current_access:out['source_sha256']['W125_access']=sha(current_access)
 fs=out['facilities'];out['summary'].update({'screen_pass_count':sum(q['pass'] for q in fs),'conditional_gate_h':sum(q['persons_h'] for q in fs),'conditional_concurrent':sum(q['concurrent'] for q in fs)})
 out['W125_compact_transport_reservation_status']='W124 + W125 selected path reservation screens' if current_access else 'W124 reservation only; W125 path integration pending'
 (P0/f'facility-candidates{tag}.json').write_text(json.dumps(out,indent=2)); print(out['summary'],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else None,sys.argv[2] if len(sys.argv)>2 else '')
