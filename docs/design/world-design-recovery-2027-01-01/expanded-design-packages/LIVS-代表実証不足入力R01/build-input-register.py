from pathlib import Path
import csv,json,collections,hashlib
r=Path(__file__).parent;s=r/'source'
def load(name):return json.loads((s/name).read_text())
def read(p,delim='\t'):
 with (r/p).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=delim))
def write(name,rows):
 with (r/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
d=load('district.json');raw=load('fixtures.json');fx={x['id']:x for x in raw['fixtures']}
life=load('life-fixture.json');people={x['id']:x for x in life['people']};places={x['id'] for x in d['buildings']}
assert len(places)==8 and len(fx)==15 and len(people)==8
types=[];parts=[]
for k,x in fx.items():
 types.append(dict(type_id=k,label=x['label'],dimension_local_xyz_m=js(x['dimensions_m']),part_count=len(x['parts']),materials=','.join(sorted({z['material'] for z in x['parts']})),capacity_candidate=js(x['capacity']),state_fields=js(x['state_fields']),interaction=x['interaction'],nominal_mass_kg=x.get('nominal_mass_kg',''),needed=dict(FX01='支点・扉掃引・開閉/施錠・通行・状態版',FX02='人体J5/J6/I15・実座面適合・支持・座席予約/実着座',FX03='天板/膝空間、支持・接触、食卓とは異型',FX04='収納内寸/個体・棚荷重/支持・権限',FX05='身体合致/寝台支持・寝姿勢と回復',FX06='食材・調理器具/接触・熱/電水・清掃',FX07='レジUI/取引・在庫権威・電源',FX08='工具/材料/成果物形状・作業能力と支持',FX09='診療予約/抽象回復・身体支持/清潔',FX10='利用権/担当者/窓口枠・実行状態',FX11='運動/支持・濡れ・実物配置',FX12='庭・座席・濡れ/支持・屋外姿勢',FX13='実内形/蓋・注水/飲用・収納/所持',FX14='給排水/容量・身長差/接触・清潔',FX15='実内寸/取手・重量/把持・配置と内容物')[k],state='型候補・実物/外観/動作未合格'))
 for z in x['parts']:parts.append(dict(type_id=k,part_id=z['id'],origin=js(z['origin']),size=js(z['size']),material=z['material'],shape=z['shape'],support=z['support'],joint=z['joint'],nominal_mass_kg=z['nominal_mass_kg'],status='型の部品候補、実個体の部品ID未発行'))
write('fixture-types.tsv',types);write('fixture-parts.tsv',parts)
rooms=[];items=[];doors=[]
for b in d['buildings']:
 for fl in b['floorplans']:
  for rm in fl['rooms']:
   rid=rm['id'];rooms.append(dict(room_id=rid,building=b['id'],floor=fl['floor'],y=fl['y'],bbox_xz_m=js(rm['bbox']),door_candidate=js(rm.get('door')),turn_candidate=js(rm.get('turn_zone')),item_count=len(rm['items']),needed='室内実座標・扉可動/身体動線・材質/外観・利用権・照明音・実人数・供給',status='予約配置候補'))
   doors.append(dict(room_id=rid,kind=rm.get('door',{}).get('kind'),type_id=rm.get('door',{}).get('fixture_type_id',''),candidate=js(rm.get('door')),status='実戸個体ID/動作/開閉状態/権限/接触未確認'))
   for i,x in enumerate(rm['items'],1):
    k=x.get('fixture_type_id');xz=x['bbox'];dim=[round(xz[2]-xz[0],5),round(xz[3]-xz[1],5),x['height']]
    if k:
     q=fx[k]['dimensions_m'];direct=max(abs(dim[j]-q[j]) for j in range(3));swap=max(abs(dim[j]-z) for j,z in enumerate([q[1],q[0],q[2]]));delta=min(direct,swap);orientation='direct' if direct<=swap else 'swap_xz';status='箱寸法候補一致' if delta<=.001 else '差あり'
    else:delta='';orientation='未割当';status='型未割当'
    items.append(dict(layout_row=f'{rid}:item-{i:02}',room_id=rid,kind=x['type'],type_id=k or '',bbox_xz=js(xz),width_depth_height_m=js(dim),service_clear=js(x.get('service_clear')),orientation_candidate=orientation,max_extent_delta_m=delta,static_result=status,remaining='実体/所有/姿勢/接触/安全な利用・原本未確認'))
assert len(rooms)==37 and len(items)==67 and len(parts)==85
assert sum(x['static_result']=='箱寸法候補一致' for x in items)==58
unbound=[x for x in items if not x['type_id']];assert len(unbound)==9
write('rooms.tsv',rooms);write('furniture-placement.tsv',items);write('unbound-placement.tsv',unbound);write('room-door-input.tsv',doors)
alt=[]
for rm in d['ordinary_home_alternative']['rooms']:
 for i,x in enumerate(rm['furn'],1):
  alt.append(dict(layout_row=f'ALT78:{rm["name"]}:item-{i:02}',type=x['type'],bbox=js(x['bbox']),height=x['height'],status='比較案別枠・既存F1に重ねない・型/実状態未割当'))
assert len(alt)==8
write('alternative-home.tsv',alt)
utilities=d['utilities']['routes'];assert len(utilities)==20
write('utility-route.tsv',[dict(route_id=x['id'],kind=x['type'],geometry=js(x['points_xz']),state='埋設候補・実設備接続/容量/使用差分/物理未確認') for x in utilities])
write('person-input.tsv',[dict(person_id=k,name=x['name'],age_candidate=x['age_y'],household=x['household_id'],start_place=x['start_place'],speed_candidate_m_s=x['speed_m_s'],balance_candidate_lyn=x['balance_lyn'],missing='3D身体/体格能力/姿勢・知識/性格/関係/個人持ち物・権限/住戸の実原本',state='旧人工fixture・正式個体未採用') for k,x in people.items()])
acts={x['action']:x for x in read('action-inputs.tsv')}
plans=life['plans'];assert len(plans)==41 and set(acts)=={x['action'] for x in plans}
rows=[dict(plan_row=f'W131-PLAN-{i:02}',actor=x['actor_id'],place=x['place_id'],action=x['action'],requested_world_min=x['start_min'],duration_min=x['duration_min'],args=js(x['args']),required_input=acts[x['action']]['必要原本'],missing=acts[x['action']]['不足'],state='予定候補、実行未実施') for i,x in enumerate(plans,1)]
assert all(x['actor'] in people and x['place'] in places for x in rows)
write('plan-input.tsv',rows)
events=read('source/schedule.csv',',');counts=collections.Counter(x['scenario'] for x in events)
assert len(events)==246 and len(counts)==6 and set(counts.values())=={41}
bridge=load('room-bridge.json')
assert bridge['source_sha256']['w131-assets/fixtures.json']==hashlib.sha256((s/'fixtures.json').read_bytes()).hexdigest()
assert bridge['source_sha256']['w131-district/district-input.json']==hashlib.sha256((s/'district.json').read_bytes()).hexdigest()
for x in json.loads((r/'source-index.json').read_text()):assert hashlib.sha256((r/x['file']).read_bytes()).hexdigest()==x['sha256']
gap=read('source/prior/gap-routing.tsv');delta={x['gap_id']:x for x in read('source/w131-gap.csv',',')};details={x['gap_id']:x for x in read('gap-input-details.tsv')}
assert len(gap)==len(delta)==len(details)==99 and set(delta)==set(details)
write('gap-readiness.tsv',[dict(x,source_W131_candidate=delta[x['元不足ID']]['W131_candidate_evidence'],required_package=details[x['元不足ID']]['package'],missing_input=details[x['元不足ID']]['missing'],closure=details[x['元不足ID']]['closure'],actual_gap_closed='False') for x in gap])
dag=load('prior/production-dag.json')
assert len(dag['nodes'])==22 and next(n for n in dag['nodes'] if n['id']=='AUTH')['state']=='not_authorized'
old=load('prior/pre3-audit.json')
assert old['chapter_cases']==32 and old['depth_routes']==280 and old['scope_routes']==311
assert len(read('source/prior/chapter-cases.tsv'))==32
assert all(x['formal_gap_closed']=='False' for x in delta.values())
st=dict(gate_nodes=22,chapter_cases=32,detail_routes=280,scope_routes=311,adopted_scope='EX01 + D200 candidate verification district + L01-L07 representative domains; not product authorization',buildings=7,plots=8,floors=9,rooms=37,room_doors=37,placements=67,typed_placements=58,typed_extent_candidate_match=58,untyped_placements=9,untyped_by_kind=dict(collections.Counter(x['kind'] for x in unbound)),alternative_home_placements=8,fixture_types=15,fixture_parts=85,utility_routes=20,actors=8,plans=41,action_kinds=len(acts),prior_event_rows=246,gap_rows=99,gap_closed=0,source_blob_matches=13,new_product_tests=0,AUTH=False)
(r/'audit-summary.json').write_text(json.dumps(st,ensure_ascii=False,indent=2)+'\n')
print(st)
