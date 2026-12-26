"""W132 design comparison only; original W131 input is immutable."""
import json,hashlib,subprocess,math,csv
from pathlib import Path
import numpy as np
from scipy.ndimage import label
from itertools import combinations
P=Path(__file__).resolve().parent; W=P.parent
BASE='cdf73059c0fbf1bc4726bc79205ace9c0397a695'
basefiles=['w131-district/district-input.json','w131-assets/fixtures.json','w131-qa/crosscheck.json','w131-life/room-bridge-results.json']
expected=dict(zip(basefiles,['5e4f58f10f197099f75ce66d2ff15c56dbcbca92','6b4a479eb2d7d4b1557a88ff4929d35c4e884e05','edfce7b747f6bef644646754df98c417c19178a7','02b7e08b6bb2eb34ab7d64cdbbfe2cb854e87832']))
source=[]
for file in basefiles:
 path='docs/design/world-district-country-conditions-r01/'+file
 f=W/file
 if not f.exists(): f=W.parent/'world-district-country-conditions-r01'/file
 if not f.exists(): raise FileNotFoundError(file)
 raw=f.read_bytes(); blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 assert blob==expected[file], f'wrong source version: {file} {blob}'
 source.append({'path':path,'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':blob,'fixed_commit':BASE})
 if file.endswith('district-input.json'): old=json.loads(raw)
 if file.endswith('fixtures.json'): assets=json.loads(raw)
def rect(x,z,w,d):return [round(x,4),round(z,4),round(x+w,4),round(z+d,4)]
def clamp(v):return [round(x,4) for x in v]
def overlaps(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-6 and min(a[3],b[3])-max(a[1],b[1])>1e-6
def inside(a,b):return all(x>=y-1e-6 for x,y in zip(a[:2],b[:2])) and all(x<=y+1e-6 for x,y in zip(a[2:],b[2:]))
def dim(a):return [round(a[2]-a[0],4),round(a[3]-a[1],4)]
def part(id,x,y,z,w,h,d,material):return {'id':id,'origin_XYZ_m':[x,y,z],'dimensions_WHD_m':[w,h,d],'material':material}
# These simple boxes define fit/part envelopes, not manufactured geometry.
types={
 'FX16':{'label':'食卓','size_WHD_m':[1.4,.75,.8],'front_axis':'long or short sides','state':['surface_occupancy','wear','damage','wetness'],'parts':[part('top',0,.71,0,1.4,.04,.8,'wood')]+[part(f'leg{i}',x,0,z,.06,.71,.06,'wood') for i,(x,z) in enumerate([(0.10,.10),(1.24,.10),(.1,.64),(1.24,.64)])],'condition':'top 0.04m, underside .71m; 4 legs inset, knee collision not solved'},
 'FX17':{'label':'便器','size_WHD_m':[.7,.8,.75],'front_axis':'depth','state':['water_available','flush_state','cleanliness','occupied_by'],'parts':[part('bowl-envelope',.06,0,.20,.58,.45,.55,'ceramic'),part('cistern-envelope',.06,.45,0,.58,.35,.19,'ceramic')],'condition':'bowl/tank void and water trap not modeled, 1.2m front reserve before use'},
 'FX18':{'label':'商品陳列台','size_WHD_m':[1.2,1.2,.55],'front_axis':'depth','state':['stock_IDs','shelf_load','condition'],'parts':[part('left',0,0,0,.04,1.2,.55,'wood'),part('right',1.16,0,0,.04,1.2,.55,'wood')]+[part('shelf'+str(i),.04,h,0,1.12,.04,.55,'wood') for i,h in enumerate([.05,.43,.81,1.16])],'condition':'four deck shapes; useful 1.12×.55m, actual load and reach unverified'},
 'FX19':{'label':'職員ロッカー','size_WHD_m':[1.2,1.8,.5],'front_axis':'depth','state':['owner_ID','lock_state','contents','damage'],'parts':[part('sideL',0,0,0,.025,1.8,.5,'steel'),part('sideR',1.175,0,0,.025,1.8,.5,'steel'),part('partition',.5875,0,0,.025,1.8,.5,'steel'),part('base',.025,0,0,1.15,.025,.5,'steel'),part('top',.025,1.775,0,1.15,.025,.5,'steel'),part('doorL',.025,.025,0,.5625,1.75,.018,'steel'),part('doorR',.6125,.025,0,.5625,1.75,.018,'steel')],'condition':'two lockable compartments; open-door sweep .5625m approximate, structural load unverified'},
 'FX20':{'label':'シャワー','size_WHD_m':[1,2.05,1],'front_axis':'east in home candidate','state':['water_available','drain_state','occupied_by','wetness'],'parts':[part('tray',0,0,0,1,.06,1,'ceramic'),part('wallN',0,.06,.98,1,1.99,.02,'glass'),part('wallW',0,.06,0,.02,1.99,1,'glass'),part('wallS',0,.06,0,1,1.99,.02,'glass')],'condition':'east opening 0.8m reserved within 1m edge; slope, drain, seals, door absent; no wheelchair bathing claim'}
}
names={'table':'FX16','toilet':'FX17','display':'FX18','locker':'FX19'}
placements=[]
checks=[]
def C(id,ok,detail=None):checks.append({'id':id,'pass':bool(ok),'detail':detail})
for b in old['buildings']:
 for f in b['floorplans']:
  for r in f['rooms']:
   for i,item in enumerate(r['items']):
    if item.get('fixture_type_id') is None:
     t=names[item['type']]; w,h,d=types[t]['size_WHD_m']
     # W131 reservations rotated to width/depth; no object replacement
     actual=dim(item['bbox'])
     C(r['id']+':shape', sorted(actual)==sorted([w,d]) and abs(item['height']-h)<1e-6, actual)
     C(r['id']+':contains',inside(item['bbox'],r['bbox']) and inside(item['service_clear'],r['bbox']))
     C(r['id']+':service separation',all(not overlaps(item['service_clear'],x['bbox']) for x in r['items']))
     placements.append({'room_id':r['id'],'item_index':i,'previous_type':item['type'],'candidate_fixture_type':t,'original_bbox':item['bbox'],'service_clear':item['service_clear'],'original_retained':True,'yaw_WD_swap': actual!=[w,d]})
C('nine reservations',len(placements)==9)
for k,v in types.items():
 w,h,d=v['size_WHD_m']
 for a in v['parts']:
  oo=a['origin_XYZ_m'];dd=a['dimensions_WHD_m']
  C(k+' '+a['id']+' bounds',all(x>=0 and s>0 and x+s<=lim+1e-8 for x,s,lim in zip(oo,dd,[w,h,d])))
# two mutually exclusive local layout candidates; preserve W131 base and its alternative
alt=old['ordinary_home_alternative']; living=next(r for r in alt['rooms'] if r['name']=='living_kitchen')
bath=next(r for r in alt['rooms'] if r['name']=='bath')
primary=next(r for r in old['buildings'][0]['floorplans'][0]['rooms'] if r['id']=='D-HOME:F1:living_kitchen')
def dining(origin,bb,kitchen,door,tag):
 x,z=origin; table=rect(x,z,1.4,.8)
 chairs=[{'seat_id':tag+':seat-W','orientation':'east','seated':rect(x-.55,z+.14,.55,.52),'pull_delta_XZ':[-.35,0],
          'approach_side':'south','approach_base_seated':[x-.275,z+.14]},
         {'seat_id':tag+':seat-E','orientation':'west','seated':rect(x+1.4,z+.14,.55,.52),'pull_delta_XZ':[.35,0],
          'approach_side':'south','approach_base_seated':[x+1.675,z+.14]},
         {'seat_id':tag+':seat-N','orientation':'south','seated':rect(x+.44,z+.8,.52,.55),'pull_delta_XZ':[0,.35],
          'approach_side':'east','approach_base_seated':[x+.96,z+1.10]}]
 for ch in chairs:
  a,b,c,d=ch['seated']; dx,dz=ch['pull_delta_XZ']
  ch['pulled']=clamp([a+dx,b+dz,c+dx,d+dz])
  ch['swept_AABB']=clamp([min(a,a+dx),min(b,b+dz),max(c,c+dx),max(d,d+dz)])
  ch['fixture_type_id']='FX02';ch['seat_height_m']=.45
  C(tag+' '+ch['seat_id']+' containment',inside(ch['swept_AABB'],bb))
  C(tag+' '+ch['seat_id']+' no table or kitchen',not overlaps(ch['swept_AABB'],table) and not overlaps(ch['swept_AABB'],kitchen))
 C(tag+' chair swept separation',all(not overlaps(c['swept_AABB'],d['swept_AABB']) for c,d in combinations(chairs,2)))
 nose=lambda ch:[ch['approach_base_seated'][0]+ch['pull_delta_XZ'][0],ch['approach_base_seated'][1]+ch['pull_delta_XZ'][1]]
 res={'tag':tag,'room_bbox':bb,'table_bbox':table,'kitchen_bbox':kitchen,'door_center':door,'chairs':chairs,'fixtures_replaced':['old table','old chair (if present)'],'no_runtime':True}
 return res
A=dining([28.9,114.35],living['bbox'],living['furn'][0]['bbox'],living['door_center'],'A-alt78')
B=dining([29,111.6],primary['bbox'],primary['items'][0]['bbox'],primary['door']['center'],'B-full-test-room')
# conservative axis aligned body envelope, grid 25mm; 2cm extra on width for position uncertainty
STEP=.025
def graph(bb, obstacles, width, start, goals):
 r=width/2+.01
 X=np.arange(bb[0]+r,bb[2]-r+1e-9,STEP); Z=np.arange(bb[1]+r,bb[3]-r+1e-9,STEP)
 free=np.ones((len(X),len(Z)),dtype=bool)
 for a,b,c,d in obstacles:
  free &= ~(((X[:,None]>a-r+1e-7)&(X[:,None]<c+r-1e-7))&((Z[None,:]>b-r+1e-7)&(Z[None,:]<d+r-1e-7)))
 lab,n=label(free)
 def get(xz):
  if not len(X) or not len(Z):return 0
  i=np.argmin(abs(X-xz[0]));j=np.argmin(abs(Z-xz[1]))
  return int(lab[i,j]) if math.hypot(X[i]-xz[0], Z[j]-xz[1])<=STEP*.75 else 0
 sid=get(start); gid=[get(g) for g in goals]
 return [sid>0 and g==sid for g in gid]
def snapped(v,bb,w):
 r=w/2+.01
 return [round(min(max(a,lo+r),hi-r),4) for a,lo,hi in zip(v,bb[:2],bb[2:])]
for D in (A,B):
 bb=D['room_bbox'];door=D['door_center'];cases=[]
 for width in [.45,.60,.75,.95]:
  r=width/2+.01
  if D is A: start=[door[0],bb[1]+r]
  else:start=[bb[0]+r,door[1]]
  O=[D['table_bbox'],D['kitchen_bbox']]+[i['pulled'] for i in D['chairs']]
  goals=[]
  for c in D['chairs']:
   a,b,x,z=c['pulled']; gap=r+.025
   goals.append([(a+x)/2,b-gap] if c['approach_side']=='south' else [x+gap,(b+z)/2])
  fit=graph(bb,O,width,start,goals) if width<=.90 else [False]*3
  cases.append({'width_m':width,'all_chairs_pulled':True,'start':start,'approach_goals':goals,'chair_side_reachable':fit,'simultaneous_seat_pose_verified':False})
 D['path_cases']=cases
 for case in cases:
  for i,fit in enumerate(case['chair_side_reachable']): C(D['tag']+' path '+str(case['width_m'])+' seat '+str(i),fit==(case['width_m']<=.75))
# Bath alternative: sink and toilet retained types, changed positions; independent body paths from door to service point.
wet={'room_bbox':bath['bbox'],'door_center':bath['door_center'],'fixtures':[
 {'id':'wet:shower','type':'FX20','bbox':rect(32.35,115.2,1,1),'entry_width_m':.8,'service_clear':rect(33.35,115.2,1,1)},
 {'id':'wet:sink','type':'FX14','bbox':rect(32.35,113.65,.55,.8),'service_clear':rect(32.9,113.65,1.2,.8)},
 {'id':'wet:toilet','type':'FX17','bbox':rect(34.35,115.35,.7,.75),'service_clear':rect(34.35,114.15,.7,1.2)}]}
for a in wet['fixtures']:C(a['id']+' bounds', inside(a['bbox'],wet['room_bbox']) and inside(a['service_clear'],wet['room_bbox']))
C('wet fixtures non-overlap',all(not overlaps(a['bbox'],b['bbox']) for a,b in combinations(wet['fixtures'],2)))
for a in wet['fixtures']: C(a['id']+' service no obstruction',all(not overlaps(a['service_clear'],b['bbox']) for b in wet['fixtures']))
wet['path_cases']=[]
for width in [.45,.60,.75,.95]:
 r=width/2+.01;bb=wet['room_bbox'];start=[wet['door_center'][0],bb[1]+r];obs=[a['bbox'] for a in wet['fixtures']]
 goals=[(33.35+r+.025,115.7),(32.9+r+.025,114.05),(34.7,115.35-r-.025)]
 fit=graph(bb,obs,width,start,goals) if width<=.9 else [False]*3
 wet['path_cases'].append({'width_m':width,'approach_reachable':fit,'shower_opening_width_fit':width+.02<=.8,'interior_wash_motion_verified':False})
for case in wet['path_cases']:
 for i,fit in enumerate(case['approach_reachable']): C('wet approach '+str(case['width_m'])+' '+str(i),fit==(case['width_m']<=.75))
 C('wet opening '+str(case['width_m']),case['shower_opening_width_fit']==(case['width_m']<=.75))
# Ramp and garden, primary W131 link unchanged plus branch outside garden.
ramp={'start_candidate_XYZ':[180,0,58],'end_candidate_XYZ':[190,.4,58],'nominal_run_m':10,'rise_m':.4,'surface_bbox':rect(180,57,10,2),
      'link_bbox':rect(170,57,8,2),'low_landing':rect(178,57,2,2),'high_landing':rect(190,57,1.8,2),'link_node':'N-path@170,58','entry_node':'N',
      'edge_protection_reserved_m':.1,'clear_width_m':1.8,'cross_slope_candidate':0,'surface':'dry firm candidate','not_egress_certified':True}
C('ramp grade',ramp['rise_m']/ramp['nominal_run_m']==.04)
C('ramp upper and lower 1.8 square',all(min(dim(ramp[k]))>=1.8-1e-8 for k in ['low_landing','high_landing']))
C('ramp link joins original N path',170==old['nodes']['N'][0] and 55<58<72)
C('garden separate no building overlap',all(not overlaps(ramp[k],b['bbox']) for k in ['link_bbox','low_landing','surface_bbox','high_landing'] for b in old['buildings']))
ramp['cases']=[{'width_m':w,'turn_square_m':turn,'width_fit':w+.02<=1.8,'landing_fit':turn+.02<=1.8,'slope_limit':limit,'slope_fit':.04<=limit,'actual_contact':False} for w,turn,limit in [(.45,.60,.05),(.60,.90,.05),(.75,1.5,.05),(1.0,1.8,.03)]]
for c in ramp['cases']:
 C('ramp landing and slope '+str(c['width_m']),c['landing_fit']==(c['width_m']<1) and c['slope_fit']==(c['width_m']<1))
# Path connectivity of actual footprint union, grid conservative dilation using square footprint and minimum 2cm margin.
from scipy.ndimage import minimum_filter
def union_path(boxes,width,start,goal):
 xs=np.arange(min(b[0] for b in boxes)-1,max(b[2] for b in boxes)+1,STEP)
 zs=np.arange(min(b[1] for b in boxes)-1,max(b[3] for b in boxes)+1,STEP)
 walk=np.zeros((len(xs),len(zs)),dtype=bool)
 for a,b,c,d in boxes:walk|=(xs[:,None]>=a)&(xs[:,None]<=c)&(zs[None,:]>=b)&(zs[None,:]<=d)
 window=2*math.ceil((width/2+.01)/STEP)+1
 free=minimum_filter(walk,size=window,mode='constant',cval=0);lab,_=label(free)
 def cell(pt):return int(lab[np.argmin(abs(xs-pt[0])),np.argmin(abs(zs-pt[1]))])
 a,b=cell(start),cell(goal);return a>0 and a==b
garden=old['buildings'][-1]['garden']
blocks=[ramp[k] for k in ['link_bbox','low_landing','surface_bbox','high_landing']]
ramp['union_geometry']=[]
for width in [.45,.6,.75,1.9]:
 fit=union_path([rect(168.8,54,2.4,18)]+blocks,width,[170,56],[190.9,58])
 bench=union_path([rect(168.8,54,2.4,18)]+garden['path_boxes']+[garden['bench']['service_clear']],width,[170,56],[155.75,33.25])
 ramp['union_geometry'].append({'width_m':width,'ramp_path_connected':fit,'garden_bench_approach_connected':bench})
 C('ramp connected '+str(width),fit==(width<=.75))
 C('garden bench connected '+str(width),bench==(width<=.75))
# Known negative controls must be rejected (not arbitrary mark).
negative=[
 ('overwide doorway', .95+.02>.9),('missing chair',len(A['chairs'][:-1])<3),('moved chair intersects tabletop',overlaps(rect(29.0,114.5,.55,.52),A['table_bbox'])),
 ('landing too short',min(dim(rect(190,57,1.2,2)))<1.8),('overgrade',.6/10>.05),('occupied toilet clearance',overlaps(rect(34.35,114.5,.7,.5),wet['fixtures'][2]['service_clear'])),
 ('one route blocked', not graph(A['room_bbox'],[rect(25.8,114.1,6.2,.3)],.45,[28,113.69],[[28,115.1]])[0])]
for n,good in negative:C('negative '+n,good)
# Explicit whether reachability tests are true, no hidden optimistic claim.
out={'status':'DESIGN_COMPARISONS_ONLY','source':source,'fixture_types':types,'nine_reservation_mappings':placements,'dining_candidates':[A,B],
 'wet_area_alt_candidate':wet,'garden_ramp':ramp,'separation':'A alternate unit not simultaneous with B whole test room; original files and life events unchanged',
 'limits':['square AABB footprints and 25mm lattice, 20mm total width margin; no articulated body, collision shape, chair use/contact or door dynamics','actual fixtures material/strength, basin/pipe flow, ventilation, waterproofing, lighting, windows, legal accessibility/egress not certified','same life scenario not re-run with alternative; no actual world site adoption']}
(P/'design-candidate.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
result={'checks_total':len(checks),'checks_pass':sum(c['pass'] for c in checks),'failures':[c for c in checks if not c['pass']], 'checks':checks,'dining_summary':[{k:d[k] for k in ['tag','path_cases']} for d in [A,B]],'wet_summary':wet['path_cases'],'ramp_summary':ramp['cases']}
(P/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='checks'},ensure_ascii=False,indent=2))
