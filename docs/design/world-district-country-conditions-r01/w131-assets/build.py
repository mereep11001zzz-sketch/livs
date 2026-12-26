import json, pathlib, csv, subprocess, hashlib, math, copy
P=pathlib.Path(__file__).parent
BASE='ee9915224f9f28dfdd195f54ce4dc89c84675bfe'
root='docs/design/world-production-inputs-r01/'
files=['w130-assets/reference-examples.csv','w130-assets/production-inputs.csv','w130-human/scene-catalog.csv','w130-root/district-fixture.json','w130-assets/brand-ledger-224.csv']
provenance={}
for rel in files:
    b=(P.parent/rel).read_bytes()
    expected=subprocess.check_output(['git','-C',str(P.parent/'livs-geo-cache'),'ls-tree',BASE,root+rel]).decode().split()[2]
    provenance[rel]={'commit':BASE,'path':root+rel,'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest(),'sha256':hashlib.sha256(b).hexdigest()}
    assert provenance[rel]['git_blob']==expected,rel
refs={r['target_id']:r for r in csv.DictReader((P.parent/files[0]).open())}
materials={
 'wood':{'label':'木質板候補','density_kg_m3':650,'friction_dry':0.45,'friction_wet':0.26,'finish':'matte sealed','status':'design_nominal'},
 'steel':{'label':'鋼材候補','density_kg_m3':7850,'friction_dry':0.35,'friction_wet':0.2,'finish':'powder coat','status':'design_nominal'},
 'polymer':{'label':'樹脂候補','density_kg_m3':950,'friction_dry':0.35,'friction_wet':0.22,'finish':'matte','status':'design_nominal'},
 'foam':{'label':'クッション候補','density_kg_m3':38,'friction_dry':0.55,'friction_wet':0.3,'finish':'fabric cover','status':'design_nominal'},
 'glass':{'label':'透明板候補','density_kg_m3':2500,'friction_dry':0.3,'friction_wet':0.15,'finish':'transparent','status':'design_nominal'},
 'rubber':{'label':'足裏ゴム候補','density_kg_m3':1100,'friction_dry':0.7,'friction_wet':0.45,'finish':'matte','status':'design_nominal'},
 'concrete':{'label':'舗装・基礎候補','density_kg_m3':2200,'friction_dry':0.65,'friction_wet':0.4,'finish':'rough','status':'design_nominal'}
}
def box(i,pos,size,mat,support='ground',joint='fixed',**kw):return dict(id=i,origin=pos,size=size,material=mat,support=support,joint=joint,shape='box',**kw)
def table(i,w,d,h,topmat='wood',t=.04,leg=.06,base='wood'):
    return [box('leg'+str(n),(x,y,0),(leg,leg,h-t),base) for n,(x,y) in enumerate([(0,0),(w-leg,0),(0,d-leg),(w-leg,d-leg)])]+[box('top',(0,0,h-t),(w,d,t),topmat,'leg0','bolted',supports=['leg0','leg1','leg2','leg3'])]
def chair():return table('chair',.52,.50,.45,'wood',.04,.05)+[box('back-post-left',(0,.45,.45),(.05,.05,.45),'wood','top','bolted'),box('back-post-right',(.47,.45,.45),(.05,.05,.45),'wood','top','bolted'),box('back',(0,.50,.65),(.52,.05,.25),'wood','back-post-left','bolted',supports=['back-post-left','back-post-right'],connection_axis='face')]
def shelf():
    return [box('left',(0,0,0),(.035,.45,1.8),'wood'),box('right',(.965,0,0),(.035,.45,1.8),'wood'),box('back',(.035,.425,0),(.93,.025,1.8),'wood')]+[box(f'tray{k}',(.035,0,h),(.93,.425,.035),'wood','left','dowelled',supports=['left','right'],connection_axis='face') for k,h in enumerate([.10,.53,.96,1.39])]
def bed(w,d,h):
    return table('bed',w,d,h-.12,'wood',.04,.08)+[box('pad',(0,0,h-.12),(w,d,.12),'foam','top','retained')]
def fixture(i,label,places,parts,action,clearance,capacity,refs_,**kw):
    ext=[round(max(b['origin'][k]+b['size'][k] for b in parts),5) for k in range(3)]
    return dict(id=i,label=label,places=places,parts=parts,dimensions_m=ext,interaction=action,front_clearance_m=clearance,capacity=capacity,reference_ids=refs_,status='design_fixture_not_production',**kw)
F=[]
F.append(fixture('FX01','室内開き戸',['D-HOME','D-STORE','D-WORK','D-SCHOOL','D-CLINIC','D-SERVICE','D-SPORT'],[box('frame-left',(0,0,0),(.05,.15,2.1),'wood'),box('frame-right',(1.05,0,0),(.05,.15,2.1),'wood'),box('header',(.05,0,2.05),(1,.15,.05),'wood','frame-left','screwed',supports=['frame-left','frame-right'],connection_axis='face'),box('leaf',(.05,.055,0),(.95,.04,2.02),'wood','frame-left','hinge',connection_axis='face')],'開閉・施錠・通過',1.2,{'persons_through':1,'clear_width_m':.9,'clear_height_m':2.05},[],swing_radius_m=.95,hinge_xy=[.05,.075],rotation_deg=[0,90],state_fields=['open_deg','locked','owner_id','condition'],policy='権限別; door lock, hinge sweep & body envelope separate'))
F.append(fixture('FX02','椅子',['D-HOME','D-STORE','D-WORK','D-SCHOOL','D-CLINIC','D-SERVICE','D-SPORT'],chair(),'座る/立つ/運ぶ',1.2,{'seat_count':1,'mass_limit_kg':120,'seat_height_m':.45},['D-N18'],state_fields=['occupant_id','wear','wetness']))
F.append(fixture('FX03','机',['D-HOME','D-STORE','D-WORK','D-SCHOOL','D-CLINIC','D-SERVICE'],table('desk',1.2,.6,.74),'書く・道具を置く',1.2,{'top_load_kg':40},['D-N18'],clear_knee_m=[1.08,.48,.70],state_fields=['top_items','wear','cleanliness']))
F.append(fixture('FX04','収納棚',['D-HOME','D-STORE','D-WORK','D-SCHOOL'],shelf(),'格納/取り出し',1.2,{'slot_count':4,'slot_inner_m':[.93,.425,.395],'slot_load_kg':15},['D-N18'],state_fields=['slots','anchor_condition','owner_id'],required_anchor='wall'))
F.append(fixture('FX05','寝台',['D-HOME'],bed(.95,2.0,.52),'横になる/休む',1.2,{'seat_count':1,'mass_limit_kg':120},[],state_fields=['occupant_id','linen_cleanliness','rest_state']))
F.append(fixture('FX06','調理作業台',['D-HOME'],table('counter',1.6,.7,.85,'polymer',.04,.07),'食材加工/片付け',1.2,{'top_load_kg':40},[],state_fields=['top_items','cleanliness','food_contact_state']))
F.append(fixture('FX07','レジ台',['D-STORE'],table('checkout',1.6,.7,.9,'wood',.05,.07)+[box('terminal',(.10,.38,.9),(.35,.25,.10),'polymer','top','removable')],'精算/引渡し',1.2,{'simultaneous_transactions':1,'top_load_kg':35},['G26'],state_fields=['queue','transaction_id','power','stock_version']))
F.append(fixture('FX08','作業ベンチ',['D-WORK'],table('workbench',1.6,.7,.90,'wood',.06,.09),'組立/修理',1.2,{'top_load_kg':80},['D-N18'],state_fields=['job_id','tool_items','condition']))
F.append(fixture('FX09','診察台',['D-CLINIC'],bed(.75,2.0,.72),'乗降・診察枠の予約',1.2,{'seat_count':1,'mass_limit_kg':120},['N21-clinic','N08-CLINIC'],state_fields=['patient_id','slot','cleanliness'],policy='medical service capacity only, not clinical advice'))
F.append(fixture('FX10','窓口台',['D-SERVICE'],table('service',1.6,.7,.76,'wood',.04,.06),'相談/申請/案内',1.2,{'simultaneous_transactions':1},['N08-CLINIC'],state_fields=['queue','staff_id','service_id']))
F.append(fixture('FX11','運動用ベンチ',['D-SPORT'],table('sportsbench',1.5,.55,.45,'wood',.05,.08),'休息/荷物仮置き',1.2,{'seat_count':2,'mass_limit_kg':240},[],state_fields=['occupants','wear','wetness']))
F.append(fixture('FX12','園路ベンチ',['D-NATURE'],table('gardenbench',1.5,.55,.45,'wood',.07,.09),'座る/立つ',1.2,{'seat_count':2,'mass_limit_kg':240},[],state_fields=['occupants','wear','wetness'],required_anchor='ground_bolts'))
F.append(fixture('FX13','500mL容器',['D-HOME','D-STORE','D-WORK','D-SCHOOL','D-SPORT','D-NATURE'],[box('body',(0,0,0),(.068,.068,.19),'polymer',shape_='replace'),box('cap',(.019,.019,.19),(.03,.03,.02),'polymer','body','thread')],'握る/開ける/注ぐ',.15,{'nominal_liquid_ml':500},['L01'],state_fields=['liquid_ml','cap_open','owner_id','temperature','cleanliness'],inner_cylinder={'diameter_m':.062,'usable_height_m':.170},policy='握力・手幅・滑り・温度の物理は人体基盤で検証'))
F.append(fixture('FX14','手洗い台',['D-HOME','D-CLINIC','D-WORK','D-STORE','D-SCHOOL','D-SERVICE','D-SPORT'],table('sink',.8,.55,.8,'polymer',.04,.06)+[box('basin-bottom',(.05,.05,.8),(.70,.45,.02),'polymer','top','gasket'),box('basin-left',(.05,.05,.82),(.025,.45,.04),'polymer','basin-bottom','formed'),box('basin-right',(.725,.05,.82),(.025,.45,.04),'polymer','basin-bottom','formed'),box('basin-front',(.075,.05,.82),(.65,.025,.04),'polymer','basin-bottom','formed'),box('basin-rear',(.075,.475,.82),(.65,.025,.04),'polymer','basin-bottom','formed'),box('tap',(.34,.46,.86),(.12,.06,.16),'steel','basin-rear','thread')],'手洗い/掃除',1.2,{'nominal_l_per_min':4,'basin_l':5,'basin_inner_m':[.65,.40,.04]},['G21','N18-clinic'],state_fields=['water_connected','drain_connected','tap_open','cleanliness'],ports=[{'kind':'water_in','local_m':[.4,.5,.68]},{'kind':'drain_out','local_m':[.4,.28,.55]}]))
F.append(fixture('FX15','持ち運び箱',['D-HOME','D-STORE','D-WORK'],[box('bottom',(0,0,0),(.40,.30,.005),'polymer'),box('wall-left',(0,0,.005),(.005,.30,.245),'polymer','bottom','moulded'),box('wall-right',(.395,0,.005),(.005,.30,.245),'polymer','bottom','moulded'),box('wall-front',(.005,0,.005),(.39,.005,.245),'polymer','bottom','moulded'),box('wall-back',(.005,.295,.005),(.39,.005,.245),'polymer','bottom','moulded')],'格納/持上げ/運搬',.25,{'inner_m':[.39,.29,.245],'payload_kg':12},['G26'],state_fields=['contents','owner_id','carried_by']))
# bottle is shell geometry, not solid cylinder
F[12]['parts'][0].update(shape='cylinder_shell',outer_radius=.034,inner_radius=.031,inner_height=.170);F[12]['parts'][0].pop('shape_')
F[12]['parts'][1].update(shape='cylinder',outer_radius=.015)
# faucet attachment physically overlaps basin rim in footprint
# W131 own dimensions; no exact dimensions read from external references
for f in F:
    for p in f['parts']:
        x,y,z=p['size']
        if p['shape']=='cylinder_shell': v=math.pi*(p['outer_radius']**2*z-p['inner_radius']**2*p['inner_height'])
        elif p['shape']=='cylinder':v=math.pi*p['outer_radius']**2*z
        else:v=x*y*z
        p['nominal_mass_kg']=round(v*materials[p['material']]['density_kg_m3'],4)
    f['nominal_mass_kg']=round(sum(p['nominal_mass_kg'] for p in f['parts']),4)
    f['references']=[{'id':r,'model':refs[r]['model'],'url':refs[r]['source_url'],'role':'functional comparison only; W130 source provenance, not measured dimensions'} for r in f['reference_ids']]
    f['local_frame']='x right/east, y depth/north, z up; m. At yaw=0 district EX01 (X,Y,Z) = (local x,local z,local y) + instance base (X,Y,Z); dimensions width,depth,height map to EX01 (width,height,depth). Yaw about vertical by district adapter; no global positions assigned.'
    f['front_access']='front is local negative y; clearance in front of envelope is candidate, not code certification'
    f['runtime_status']='UNTESTED'
brand=next(r for r in csv.DictReader((P.parent/files[4]).open()) if r.get('candidate_id')=='G13' or 'IKEA MICKE' in r.values())
F[2]['brand_reference']={'model':'IKEA MICKE','url':'https://www.ikea.com/jp/en/p/micke-desk-white-40354278/','role':'W130 G13 candidate function only; not shape or exact dimensions'}
output={'base':BASE,'provenance':provenance,'materials':materials,'fixtures':F,'assumptions':['Dimension and nominal load/friction/density values are authored design candidates, not measured products or certified safety values.','Parts are diagnostic primitives, not approved render assets; no external asset copied.','Actual body ability, joint forces, fit/comfort, collision and material engineering remain unverified.']}
(P/'fixtures.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
