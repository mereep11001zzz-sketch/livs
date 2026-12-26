import json,math,pathlib,hashlib,collections,itertools
import numpy as np
P=pathlib.Path(__file__).resolve().parent.parent
T=json.load(open(P/'w123-terrain/pilot-network.json'))
A=json.load(open(P/'w123-transport/additional-Hstrict-summary.json'))
L=json.load(open(P/'w123-common/local-service-alternatives.json'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def layout(role,c,g,one_row=False):
  # 2m circulation spine; each row line rooms with doors opening on spine.
  if role=='WORK':
   n=math.ceil(c/12); units=[('work pod',6.4,6.4,12,'desk grid 4×3; 1.2m furniture bay with 1.2m internal circulation')]*n
   staff=math.ceil(c/25)+math.ceil(g/60)+2; service=math.ceil(g/60); equip={'work_desks':n*12,'gate_lanes':service,'support_desks':staff}
   nw=math.ceil(staff/6); units += [('support office',5,6.4,6,'6 support staff desks')]*nw
   units += [('reception',5,6.4,0,'gate lanes'),('meeting/training',5,6.4,0,'shared'),('storage/server',4,6.4,0,'services')]
   hrate=service*60; active=n*12; dep=6.4
  elif role=='SCHOOL':
   n=math.ceil(c/24); service=math.ceil(g/60); staff=n+3+service
   units=[('classroom',8,7.2,24,'24 student desks; teaching position and circulation')]*n + [('staff/admin',6,7.2,0,'staff work'),('learning/resource',6,7.2,0,'shared learning materials'),('storage/utility',4,7.2,0,'teaching supplies')]
   equip={'classrooms':n,'student_desks':n*24,'teacher_positions':n,'gate_lanes':service};hrate=service*60;active=n*24;dep=7.2
  elif role=='SHOP':
   n=math.ceil(c/20); service=math.ceil(g/20); staff=service+math.ceil(c/20)+2
   units=[('sales bay',7.2,6,20,'aisles 1.5m; 1.2m checkout circulation')]*n
   units += [('checkout/reception',6,6,0,'till lanes')] * math.ceil(service/2) + [('stock/loading',6,6,0,'stocks/delivery'),('staff',4,6,0,'break/admin')]
   equip={'sales_customer_slots':n*20,'cash_registers':service,'shelf_bays':n*4};hrate=service*20;active=n*20;dep=6
  elif role=='CLINIC':
   n=max(1,math.ceil(g/4));service=n;staff=2*n+2
   units=[('consult/exam',4.8,5,1,'exam table 2×0.8m; privacy; handwash')]*n + [('waiting/reception',max(3.6,1.4*max(1,c-n)/5),5,max(0,c-n),'seated wait') ,('clean store',3.6,5,0,'supplies'),('dirty/clinical waste',3.6,5,0,'separate waste'),('staff/utility',4,5,0,'staff and utility')]
   equip={'consult_rooms':n,'exam_tables':n,'wait_seats':max(0,c-n),'clinical_handwash_points':n};hrate=n*4;active=n+max(0,c-n);dep=5
  units += [('accessible WC',2.6,dep,0,'accessible 2.2×2.2m room; 1.5m turn clear'),('general toilets',4.8,dep,0,'WC and wash'),('utility/cleaning',3.6,dep,0,'utility and janitor')]
  # Length-minimizing greedy 2 rows, all room depths equal. Explicit non-overlap.
  rows=[[],[]]; ll=[0.,0.]
  for u in sorted(units,key=lambda u:-u[1]):
   j=0 if one_row or ll[0]<=ll[1] else 1; rows[j].append(u);ll[j]+=u[1]
  ln=max(ll)+.6; wd=dep+2+.6 if one_row else 2*dep+2+.6
  rooms=[]
  for j,rr in enumerate(rows):
   off=.3
   for label,x,y,slots,note in rr:
    rooms.append({'name':label,'x_m':off-ln/2,'y_m':(-wd/2+.3 if j==0 else 1),'w_m':x,'d_m':dep,'slots':slots,'door_clear_m':.9,'door_on_corridor':True,'note':note});off+=x
  rooms.append({'name':'spine','x_m':.3-ln/2,'y_m':wd/2-.3-2 if one_row else -1,'w_m':ln-.6,'d_m':2.,'slots':0,'door_clear_m':1.2,'door_on_corridor':True})
  staffmap={'WORK':{'gate_staff':service,'work_support':math.ceil(c/25),'admin_supervisor':2},'SCHOOL':{'teachers':n,'gate_staff':service,'administration_cleaning':3},'SHOP':{'checkout_staff':service,'floor_assistants':math.ceil(c/20),'stock_supervisor':2},'CLINIC':{'licensed_clinicians':n,'clinical_assistants':n,'reception_cleaning':2}}[role]
  assert sum(staffmap.values())==staff
  return {'staff_by_role':staffmap,'length_m':ln,'width_m':wd,'floors':1,'gross_area_m2':ln*wd,'rooms':rooms,'door_clear_m':1.2,'room_door_clear_m':.9,'corridor_clear_m':2.,'turn_clear_m':1.5,'two_end_exits':True,'spine_center_local_y_m':wd/2-.3-1 if one_row else 0.,'layout_variant':'single_loaded' if one_row else 'double_loaded','physical_nominal_concurrent':active,'physical_nominal_gate_h':hrate,'staff_required_simultaneous':staff,'staff_shift_plan_required':True,'equipment_minimum':equip}
def inside_bbox(points):
 return [float(np.min(points[:,0])),float(np.min(points[:,1])),float(np.max(points[:,0])),float(np.max(points[:,1]))]
def overlap(a,b):return a[0]<b[2]+2 and a[2]>b[0]-2 and a[1]<b[3]+2 and a[3]>b[1]-2
def clip(p,q,bb):
 x,y=p[:2];dx=q[0]-x;dy=q[1]-y;lo=0.;hi=1.
 for a,b,u,v in [(x,dx,bb[0],bb[2]),(y,dy,bb[1],bb[3])]:
  if abs(b)<1e-12:
   if a<u or a>v:return False
  else:
   l,r=sorted([(u-a)/b,(v-a)/b]);lo=max(lo,l);hi=min(hi,r)
   if lo>hi:return False
 return True
def path_hits(box,lines):
 b=[box[0]-1.2,box[1]-1.2,box[2]+1.2,box[3]+1.2]
 return any(clip(q,r,b) for q,r in lines)
def site(p,n,lay,used,path_lines=()):
 nodes={ (round(x['x_m']),round(x['y_m'])):x for x in p['nodes'] if x['role']!='ALT' and x['role']!='ALT_ROUTE'}
 x0,y0=round(n['x_m']),round(n['y_m'])
 def z(x,y):
  if not (-600<=x<=600 and -600<=y<=600):return None
  ax=min(500,math.floor(x/100)*100);ay=min(500,math.floor(y/100)*100)
  pts=[nodes.get((ax,ay)),nodes.get((ax+100,ay)),nodes.get((ax,ay+100)),nodes.get((ax+100,ay+100))]
  if any(q is None or not q['valid_land_territory_catchment'] or q['z_m'] is None for q in pts):return None
  u=(x-ax)/100;v=(y-ay)/100
  return sum(w*q['z_m'] for w,q in zip([(1-u)*(1-v),u*(1-v),(1-u)*v,u*v],pts))
 L,W=lay['length_m'],lay['width_m']
 localcorn=np.array([[-L/2,-W/2],[L/2,-W/2],[L/2,W/2],[-L/2,W/2]])
 opts=[];reject=collections.Counter()
 for theta in range(0,180,15):
  c=math.cos(math.radians(theta));s=math.sin(math.radians(theta));M=np.array([[c,-s],[s,c]])
  rc=localcorn@M.T;b=inside_bbox(rc)
  for sx,sy in itertools.product([-1,1],repeat=2):
   xmin,xmax=sorted([x0+sx*6,x0+sx*94]);ymin,ymax=sorted([y0+sy*6,y0+sy*94])
   if b[2]-b[0]>xmax-xmin or b[3]-b[1]>ymax-ymin:reject['parcel_fit']+=1;continue
   for fx,fy in itertools.product([0.,.5,1.],repeat=2):
    xc=xmin-b[0]+fx*(xmax-xmin-(b[2]-b[0]));yc=ymin-b[1]+fy*(ymax-ymin-(b[3]-b[1]))
    center=np.array([xc,yc]);corn=rc+center;box=inside_bbox(corn)
    if path_lines and path_hits(box,path_lines):reject['reserved_ramp_stair_corridor']+=1;continue
    if any(overlap(box,b2) for b2 in used):reject['overlap_reserved_envelopes']+=1;continue
    coords=np.array(list(itertools.product(np.linspace(-L/2,L/2,max(3,math.ceil(L/5)+1)),np.linspace(-W/2,W/2,max(3,math.ceil(W/5)+1)))))@M.T+center
    zz=[z(*q) for q in coords]
    if any(q is None for q in zz):reject['land_support_or_district_bounds']+=1;continue
    floor=(min(zz)+max(zz))/2;cut=max(zz)-floor;fill=floor-min(zz)
    if max(cut,fill)>1.5:reject['formation_cut_fill_1p5m']+=1;continue
    for side in [-1,1]:
     door=np.array([side*L/2,lay.get('spine_center_local_y_m',0)])@M.T+center
     dx,dy=door-[x0,y0]; dist=math.hypot(dx,dy)
     if dist<4:reject['front_path_short']+=1;continue
     # Door approach cannot cross building footprint in local coordinates.
     loc=(np.array([x0,y0])-center)@M
     if side*loc[0]<L/2:reject['approach_crosses_room']+=1;continue
     rise=floor-n['z_m'];req=abs(rise)*12+1.5*(2+max(0,math.ceil(abs(rise)/.75)-1))
     if req>dist:reject['ramp_length']+=1;continue
     arr=np.array([np.array([x0,y0])+f*(door-[x0,y0]) for f in np.linspace(0,1,max(3,math.ceil(dist/3)+1))]); zz2=[z(*q) for q in arr]
     if any(q is None for q in zz2):reject['approach_land']+=1;continue
     # First and last 1.5m level landings + intermediates at ≤0.75m rise.
     # Piecewise run with constant slope on remaining length; screen actual deck formation offsets.
     count=max(1,math.ceil(abs(rise)/.75));run=(dist-1.5*(count+1))/count
     if run<=0:reject['ramp_length']+=1;continue
     grade=abs(rise)/count/run
     if grade>1/12+1e-10:reject['ramp_grade']+=1;continue
     profile=[[0.,n['z_m']],[1.5,n['z_m']]];ss=1.5;h=n['z_m']
     for j in range(count):
      ss+=run;h=n['z_m']+rise*(j+1)/count;profile.append([ss,h]);ss+=1.5;profile.append([ss,h])
     zs=np.interp(np.linspace(0,dist,len(zz2)),[q[0] for q in profile],[q[1] for q in profile])
     offset=max(abs(np.array(zz2)-zs))
     if offset>1.5:reject['approach_formation_1p5m']+=1;continue
     # Ramps 1.8m and landings 1.8m×1.5m; envelope vs other site's buildings only.
     corridorbox=[min(x0,float(door[0]))-.9,min(y0,float(door[1]))-.9,max(x0,float(door[0]))+.9,max(y0,float(door[1]))+.9]
     if any(overlap(corridorbox,b2) for b2 in used):reject['approach_overlap']+=1;continue
     opt={'polygon_m':corn.tolist(),'bbox_m':box,'rotation_deg':theta,'floor_z_m':floor,'center_xy_m':center.tolist(),'pad_height_range_m':[min(zz),max(zz)],'max_cut_m':cut,'max_fill_m':fill,'sample_count':len(zz),'entry_xy_m':door.tolist(),'approach_from_node_m':dist,'approach_rise_m':rise,'approach_max_grade_pct':grade*100,'approach_clear_width_m':1.8,'approach_landings':count+1,'approach_profile_distance_height_m':profile,'approach_max_abs_formation_m':float(offset),'approach_bbox_m':corridorbox,'geometry_status':'candidate_screen_only','land_ownership_title_unknown':True}
     opts.append(opt)
 if not opts:return None,dict(reject)
 return min(opts,key=lambda o:(round(max(o['max_cut_m'],o['max_fill_m']),6),round(o['approach_from_node_m'],6),o['rotation_deg'])),dict(reject)
def main():
 out=[];reports=[]
 for x in T['pilots']:
  if x['hub_id'] not in ['N18-U04','N21-U05']:continue
  aa=next(r for r in A if r['hub_id']==x['hub_id']); nn={n['id']:n for n in x['nodes']};used=[]
  for f in sorted([r for r in aa['facility_allocations'] if '@' in r['id']],key=lambda f:(-f['concurrent'],f['id'])):
   c=f['concurrent'];g=f['persons_h'];role=f['role'];lay=layout(role,c,g);s,rej=site(x,nn[f['node']],lay,used)
   if s:used += [s['bbox_m'],s['approach_bbox_m']]
   cap={'persons_h':min(g,lay['physical_nominal_gate_h']),'concurrent':min(c,lay['physical_nominal_concurrent'])} if s else {'persons_h':0,'concurrent':0}
   staff=lay['staff_required_simultaneous']
   # Explicit provisional planning intensities: neither utility network, staff sourcing nor pricing exists.
   demand={'peak_connected_electric_kw_design':round(lay['gross_area_m2']*.055+(3 if role=='CLINIC' else 0),2),'potable_water_l_day_sizing':(c+staff)*25+(g*5 if role=='CLINIC' else 0),'water_basis':'scenario 25 L per potential on-site person, clinic +5 L per gate-capacity unit (screen only, not visits measured)','staff_required_simultaneous':staff,'staff_verified_available':False,'hours':f['opening_min'],'power_water_waste_connections_verified':False,'utilities_load_and_evacuation_recheck_required':True}
   out.append({'hub_id':x['hub_id'],'terrain':'Hstrict','facility_id':f['id'],'node_id':f['node'],'role':role,'original_budget':{'persons_h':g,'concurrent':c},'persons_h':cap['persons_h'],'concurrent':cap['concurrent'],'conditional_capacity':cap,'opening_min':f['opening_min'],'pass':bool(s),'geometry_screen_pass':bool(s),'operating_capacity_verified':False,'actual_certified_capacity':None,'operational_assumption':'conditional replay requires staffing, utilities, land ownership, wider access and built facility; no verified operation','layout':lay,'placement':s,'service_requirements':demand,'rejection_counts':rej,'unresolved_reason':None if s else 'no candidate under matched parcel footprint/formation/ramp screen'})
  print(x['hub_id'],len([r for r in out if r['hub_id']==x['hub_id']]),[(r['facility_id'],r['pass']) for r in out if r['hub_id']==x['hub_id']],flush=True)
 d={'status':'W124 synthetic metric site/building candidate; tool capacities hypothetical. Geometry screen pass does not establish structural safety/land title/staff/supply/physical implementation. No existing residents or anchors altered. Only 17 W123 additional roles, unchanged original role capacities outside scope.','source_sha256':{k:sha(P/k) for k in ['w123-terrain/pilot-network.json','w123-transport/additional-Hstrict-summary.json','w123-common/local-service-alternatives.json']},'screen':{'formation_cut_fill_limit_m':1.5,'local_grid_interpolation':'piecewise bilinear between W123 valid nodes; no new native cells','parcel_quadrant':'6m reserve each side within 100m blocks; no actual cadastral data','building_ramp_grade_limit':'1:12 with 1.5m landings and ≤0.75m rise between','max_ramp_formation_offset_m':1.5,'capacity_assumptions':'worker 12 seats/pod; student 24/classroom; 20 shopping per sales floor bay; 4 consultation/h per exam room; gate planning service not measured','ownership_staff_utilities_verified':False},'facilities':out,'summary':{'count':len(out),'screen_pass_count':sum(r['pass'] for r in out),'conditional_gate_h':sum(r['persons_h'] for r in out),'conditional_concurrent':sum(r['concurrent'] for r in out),'prior_gate_h':sum(r['original_budget']['persons_h'] for r in out),'prior_concurrent':sum(r['original_budget']['concurrent'] for r in out)}}
 pathlib.Path(__file__).with_name('facility-candidates.json').write_text(json.dumps(d,indent=2))
 print(d['summary'])

if __name__=='__main__':main()
