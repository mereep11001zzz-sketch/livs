import json, subprocess, hashlib, math, copy, csv
from pathlib import Path
P=Path(__file__).resolve().parent
SHA='ee9915224f9f28dfdd195f54ce4dc89c84675bfe'
root=P.parent/'livs-geo-cache'
def source(path):
    b=subprocess.check_output(['git','-C',str(root),'show',f'{SHA}:{path}'])
    return b,{'path':path,'commit':SHA,'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),'sha256':hashlib.sha256(b).hexdigest()}
base,src1=source('docs/design/world-production-inputs-r01/w130-root/district-fixture.json')
ex,src2=source('docs/design/first-experience-r01/README.md')
src=json.loads(base)
D={'status':'DESIGN_CANDIDATE_NOT_GAME','source':[src1,src2],'frame':'EX01 X east, Z north, Y up; m; district origin unchanged','extent':src['extent_m'],'road':src['road_bound_m'],'footpaths':src['paths'],'nodes':src['nodes'],'buildings':[]}
# room coordinates global; bbox [xmin,zmin,xmax,zmax]; floor level Y=3.2*(f-1).
def rect(x,z,w,d):return [round(x,4),round(z,4),round(x+w,4),round(z+d,4)]
def dims(r):return (r[2]-r[0],r[3]-r[1])
def inside(a,b,t=1e-7):return a[0]>=b[0]-t and a[1]>=b[1]-t and a[2]<=b[2]+t and a[3]<=b[3]+t
def overlap(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-7 and min(a[3],b[3])-max(a[1],b[1])>1e-7
def item(t,x,z,w,d,h,access=None):
    return {'type':t,'bbox':rect(x,z,w,d),'height':h,'support':'floor','service_clear':access}
# Data types and exact envelopes portable.
types={'chair':(.52,.55,.9),'desk':(1.2,.6,.74),'shelf':(1,.45,1.8),'exam_couch':(2,.75,.72),
       'counter':(1.6,.7,1.0),'garden_bench':(1.5,.55,.45),'bed':(2.0,.95,.52),'kitchen':(1.6,.7,.85),
       'sink':(.8,.55,1.02),'toilet':(.7,.75,.8),'locker':(1.2,.5,1.8),'workbench':(1.6,.7,.9),
       'table':(1.4,.8,.75),'display':(1.2,.55,1.2)}
program={
'D-HOME':[[['EX01','bedroom'],['living_kitchen','bath','core']],[['bedroom_A','bedroom_B'],['bedroom_C','study','core']]],
'D-STORE':[[['retail','stock'],['checkout','staff']]],
'D-WORK':[[['workshop','materials'],['office','staff']]],
'D-SCHOOL':[[['classroom_A','classroom_B'],['hall','toilets','core']],[['study_A','study_B'],['library','staff','core']]],
'D-CLINIC':[[['exam','treatment'],['waiting','staff']]],
'D-SERVICE':[[['desk','office'],['waiting','staff']]]}
room_items={'bedroom':['bed','chair'],'bedroom_A':['bed','chair'],'bedroom_B':['bed','desk'],'bedroom_C':['bed','desk'],
'living_kitchen':['kitchen','table','chair'],'bath':['sink','toilet'],'study':['desk','shelf'],'retail':['shelf','shelf','display'],
'stock':['shelf','shelf'],'checkout':['counter','chair'],'staff':['desk','locker'],'workshop':['workbench','shelf'],
'materials':['shelf','shelf'],'office':['desk','chair'],'classroom_A':['desk','desk','desk'],'classroom_B':['desk','desk','desk'],
'hall':['chair','chair'],'toilets':['sink','toilet'],'study_A':['desk','desk'],'study_B':['desk','desk'],'library':['shelf','shelf','desk'],
'exam':['exam_couch','desk'],'treatment':['exam_couch','sink'],'waiting':['chair','chair'],'desk':['counter','desk']}
def split(a,b,n,custom=None):
    if custom:return [a]+custom+[b]
    return [a+(b-a)*i/n for i in range(n+1)]
def furniture(R,side):
    a,b,c,d=R['bbox']; items=[]
    # furniture along outer wall, inward-facing access strips separated from 1.5m door zone
    z=b+.65
    for t in room_items.get(R['name'],[]):
        w,dep,h=types[t]
        if t=='counter' and R['name']=='desk':h=.76
        # orient frontage along z, depth x
        x=a+.4 if side=='W' else c-.4-dep
        approach=rect(x+dep,z,1.2,w) if side=='W' else rect(x-1.2,z,1.2,w)
        obj=item(t,x,z,dep,w,h,approach)
        obj['fixture_type_id']={'chair':'FX02','desk':'FX03','shelf':'FX04','bed':'FX05','kitchen':'FX06','counter':'FX10' if R['name']=='desk' else 'FX07','workbench':'FX08','exam_couch':'FX09','sink':'FX14'}.get(t)
        items.append(obj);z+=w+.35
    return items
def make_room(b,f,side,name,box,doorz,hallx):
    a,z,c,d=box
    turn=rect(c-1.5,doorz-.75,1.5,1.5) if side=='W' else rect(a,doorz-.75,1.5,1.5)
    door={'fixture_type_id':'FX01','frame_width':1.10,'wall_depth':.15,'clear_width':.9,'clear_height':2.05,'center':[hallx,doorz],'kind':'inward_swing','radius':.95,'opening_z':[round(doorz-.45,4),round(doorz+.45,4)],'door_zone':turn}
    R={'id':f"{b['id']}:F{f}:{name}",'name':name,'bbox':box,'door':door,'turn_zone':turn,'items':[]}
    R['side']=side
    R['items']=furniture(R,side)
    return R
for b in src['buildings']:
    B={**b,'bbox':[b['xmin'],b['zmin'],b['xmax'],b['zmax']],'wall_external':.2,'partition':.15,'floor_to_floor':3.2,'typical_clear_height':2.7,'floorplans':[]}
    X,Z=b['xmin'],b['zmin']; X1,Z1=b['xmax'],b['zmax']; M=(X+X1)/2
    if b['id'] in program:
      for f,rows in enumerate(program[b['id']],1):
        hall=rect(M-1.2,Z+.2,2.4,Z1-Z-.4)
        F={'floor':f,'y':(f-1)*3.2,'hall':hall,'rooms':[],'exits':[]}
        for side,names in zip(('W','E'),rows):
          xs=(X+.2,M-1.35) if side=='W' else (M+1.35,X1-.2)
          custom=[Z+12] if b['id']=='D-HOME' and side=='W' else None
          cuts=split(Z+.2,Z1-.2,len(names),custom)
          for i,name in enumerate(names):
            za=cuts[i]+(.075 if i else 0);zb=cuts[i+1]-(.075 if i<len(names)-1 else 0)
            room=rect(xs[0],za,xs[1]-xs[0],zb-za);doorz=(za+zb)/2
            R=make_room(b,f,side,name,room,doorz,M-1.2 if side=='W' else M+1.2)
            if name=='EX01':
              R['items']=[]
              R['EX01']={'bbox':[15,112,21,117],'outside_wall_bbox':[14.85,111.85,21.15,117.15],'height':2.7,
                'partitions_x_local':[[1.9,2.1],[3.9,4.1]],'openings_z_local':{'G1':[.8,1.66],'G2':[.8,1.7],'D1':[3.2,3.78],'D2':[3.2,3.78]},
                'box_initial_xz_local':[1.8,.8,2.2,1.28],'box_normal_xz_local':[2.7,2.25,3.1,2.73],'box_wrong_xz_local':[3.8,.8,4.2,1.28],'box_height':.48,'box_mass_kg':4,
                'table_xz_local':[4.7,2.3,5.3,2.9],'table_height':.75,
                'start_A_xyz_local':[.8,0,1.2],'start_B_xyz_local':[.8,0,3.49],'goal_xyz_local':[5.2,0,1.2],
                'physical_access':'original closed outer wall retained; initial state loaded independently for tests, not an accessible ordinary room; outer alcove connects to hall'}
            if name=='core':
              a,z,c,d=room
              R['vertical_core']={'stairs':rect(c-4.7,z+.45,4.3,2.5),'lift_shaft':rect(c-2.2,d-2.2,1.8,1.8),
                'stair_rise':3.2,'risers':20,'riser_height':.16,'treads_per_flight':9,'tread_depth':.28,'flight_width':1.1,'landing_depth':1.4,
                'lift_car_clear':[1.1,1.4],'landing_clear':1.5,'state':'reserved geometry only, structure/fire/door motion not checked'}
            F['rooms'].append(R)
        if f==1:
          F['exits']=[{'center':[M,Z],'clear_width':1.5,'clear_height':2.1,'kind':'sliding','primary':src['nodes'][b['entry']]==[M,Z]},
                     {'center':[M,Z1],'clear_width':1.5,'clear_height':2.1,'kind':'sliding','primary':src['nodes'][b['entry']]==[M,Z1]}]
        B['floorplans'].append(F)
    elif b['id']=='D-SPORT':
      # Keep exact 24x14 movement fixture plus north vestibule and transverse hall.
      hall=rect(X+.2,Z+16.6,X1-X-.4,2.4)
      approach=rect(M-1.2,Z+19,2.4,Z1-(Z+19)-.2)
      R={'id':'D-SPORT:F1:movement','name':'movement','bbox':rect(X+2,Z+2,24,14),'door':{'center':[M,Z+16.6],'clear_width':1.5,'clear_height':2.1,'kind':'open_portal'},'turn_zone':rect(M-.75,Z+14.5,1.5,1.5),'items':[],'movement_zones':{'flat':rect(X+3,Z+3,5,12),'slope':rect(X+9,Z+3,8,5),'steps':rect(X+9,Z+9,8,5),'contact':rect(X+18,Z+3,7,12)}}
      F={'floor':1,'y':0,'hall':hall,'approach':approach,'portal_connector':rect(M-.75,Z+16,1.5,.6),'rooms':[R],'exits':[{'center':[M,Z1],'clear_width':1.5,'clear_height':2.1,'kind':'sliding','primary':True}], 'reserved_service':rect(X+28,Z+2,5,14)}
      B['floorplans'].append(F)
    else:
      B['garden']={'path_boxes':[rect(168.8,32,2.4,23),rect(155,30.8,29,2.4)],'pond':rect(155,22,10,7),'planting':rect(174,23,10,6),
       'bench':item('garden_bench',155,34,1.5,.55,.45,rect(155,32.8,1.5,1.2)), 'ramp':{'bbox':src['ramp_bound_rise_m'][:4],'rise':.4,'slope':.04,'status':'preserved separate pad, link unresolved; no claim of access'}}
    # per-building inlet offsets on public entry side; separate from door width
    if b['floors']:
        n=src['nodes'][b['entry']]
        B['utility_inlet']={'water':[n[0]+2,n[1],-.8],'power':[n[0]+3,n[1],-.6],'status':'buried routes candidate'}
    D['buildings'].append(B)

# Alternate contained ordinary household in the oversized F1 living_kitchen test room.
# Independent design alternative; do not superpose on test room generic furniture.
D['ordinary_home_alternative']={
 'status':'comparison candidate replacing only F1 living_kitchen interior; not superposed',
 'parent_room':'D-HOME:F1:living_kitchen','bbox':[25.65,108.45,35.45,116.45],
 'gross_m2':78.4,'y':0,'clear_height':2.7,'household_nominal_people':3,
 'wall_outer':.15,'partition':.15,'corridor':[25.65,111.8,35.3,113.3],
 'entry_connector':[25.35,111.9792,25.65,112.8792],
 'rooms':[
   {'name':'bedroom_1','bbox':[25.8,108.6,30.55,111.65],'door_center':[28.35,111.8],'door_width':.9,
    'furn':[item('double_bed',26.1,108.8,1.4,2,.52,rect(27.5,108.8,1.2,2)),item('shelf',29.75,108.8,.45,1,1.8,rect(28.55,108.8,1.2,1))]},
   {'name':'bedroom_2','bbox':[30.7,108.6,35.3,111.65],'door_center':[33,111.8],'door_width':.9,
    'furn':[item('bed',34.1,108.8,.95,2,.52,rect(32.9,108.8,1.2,2)),item('desk',30.9,108.8,.6,1.2,.74,rect(31.5,108.8,1.2,1.2))]},
   {'name':'living_kitchen','bbox':[25.8,113.45,32.0,116.3],'door_center':[28.8,113.3],'door_width':.9,
    'furn':[item('kitchen',26.1,115.4,1.6,.7,.85,rect(26.1,114.2,1.6,1.2)),item('table',30.1,115.05,1.4,.8,.75,rect(30.1,113.85,1.4,1.2))]},
   {'name':'bath','bbox':[32.15,113.45,35.3,116.3],'door_center':[33.6,113.3],'door_width':.9,
    'furn':[item('sink',32.35,115.55,.8,.55,1.02,rect(32.35,114.35,.8,1.2)),item('toilet',34.35,115.35,.7,.75,.8,rect(34.35,114.15,.7,1.2))]}
 ],
 'unverified':['double bed + single bed nominal three sleepers; no occupancy certification','bath wet area, plumbing/ventilation, windows, access to exterior, evacuation, durability','clearance AABB only; not swing/reach/normal domestic life proof']}

# route trunk below ground; water and power intentionally offset 1m.
D['utilities']={'depths_y_m':{'water':-.8,'power':-.6},'crossing_x':{'water':4,'power':6},'routes':[],'status':'geometric routing only; hydraulic/electrical capacities and separation standards not certified'}
for k,xtr,zu,zs in [('water',4,93,67),('power',6,94,66)]:
 for z in (zu,zs):D['utilities']['routes'].append({'type':k,'id':f'{k}_trunk_{z}','points_xz':[[xtr,z],[191,z]]})
 D['utilities']['routes'].append({'type':k,'id':f'{k}_cross','points_xz':[[xtr,zs],[xtr,zu]]})
 for B in D['buildings']:
  if 'utility_inlet' not in B:continue
  x,z,y=B['utility_inlet'][k]
  D['utilities']['routes'].append({'type':k,'id':B['id']+'_'+k,'points_xz':[[x,zu if z>84 else zs],[x,z]]})
(P/'district-input.json').write_text(json.dumps(D,indent=2,ensure_ascii=False)+'\n')
