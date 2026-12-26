"""Independent WORLD132 design QA. No game / visual adoption."""
import csv,gzip,io,json,hashlib,subprocess,collections,math,itertools,argparse
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent);p.add_argument('--repo',type=Path);p.add_argument('--baseline-only',action='store_true');a=p.parse_args()
root=a.root.resolve(); repo=(a.repo or root/'livs-geo-cache').resolve(); out=Path(__file__).resolve().parent
BASE='cdf73059c0fbf1bc4726bc79205ace9c0397a695'; G2='016a599d8882dd12ab385d0799194a40fc4fdd41'
results=[]
def check(name,ok,detail=None):results.append(dict(test=name,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def pending(name,detail):results.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
def sha(d):return hashlib.sha256(d).hexdigest()
def blob(d):return hashlib.sha1(b'blob '+str(len(d)).encode()+b'\0'+d).hexdigest()
w131='docs/design/world-district-country-conditions-r01/'
w130='docs/design/world-production-inputs-r01/'
def source(path,ref=BASE,local=None):
 if local is None and path.startswith((w131,w130)):
  local=root/path.split('/',3)[-1]
 if local and Path(local).exists():data=Path(local).read_bytes()
 else:data=subprocess.check_output(['git','-C',str(repo),'show',ref+':'+path])
 tree=subprocess.check_output(['git','-C',str(repo),'ls-tree',ref,path]).decode().split()
 check('source '+path, len(tree)>2 and blob(data)==tree[2],blob(data));return data
def jsrc(path,ref=BASE,local=None):return json.loads(source(path,ref,local))
def rsrc(path,ref=BASE,local=None):return list(csv.DictReader(source(path,ref,local).decode('utf-8-sig').splitlines()))
def rows(path):
 op=gzip.open if str(path).endswith('.gz') else open
 with op(path,'rt',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def read(path):return json.loads(Path(path).read_text())
def rect_contains(b,t):return b[0]<=t[0]<=t[2]<=b[2] and b[1]<=t[1]<=t[3]<=b[3]
def overlap(b,t):return min(b[2],t[2])-max(b[0],t[0])>1e-9 and min(b[3],t[3])-max(b[1],t[1])>1e-9
qa=jsrc(w131+'w131-qa/crosscheck.json')
unv=[x for x in qa['results'] if x['result']=='NOT_VERIFIED']
check('W131 exact QA tally',qa['summary']=={'PASS':6317,'FAIL':0,'NOT_VERIFIED':12})
check('W131 unresolved 9 placements + 3',len(unv)==12 and sum('asset not linked' in x['test'] for x in unv)==9)
fixed='docs/design/livs-skill-architecture-r01/g2a-r01/'
g2=source(fixed+'README.md',G2).decode()
g2rows=[line for line in g2.splitlines() if line.startswith('|') and len(line.split('|'))>4 and line.split('|')[1].isdigit()]
print('G2 gate rows',[(r.split('|')[1],r.split('|')[2]) for r in g2rows])
g2g=[r.split('|')[2] for r in g2rows if 1<=int(r.split('|')[1])<=12]
check('actual G2 gate tally remains',collections.Counter(g2g)=={'合格':5,'不合格':1,'未検証':6},collections.Counter(g2g))
visual=source(fixed+'stage1/review/matched-visual.md',G2).decode()
check('actual independent K/M visual reject', '## K　不合格' in visual and '## M　不合格' in visual)
hg=rsrc(w130+'w130-human/acceptance-r02.csv'); gates=rsrc(w130+'w130-chapters/chapter-acceptance.csv')
check('existing no game pass',len(hg)==115 and all(x['game_pass']=='False' for x in hg) and len(gates)==202 and all(x['game_status']=='UNTESTED' for x in gates))
country={r['country_id']:r for r in rsrc(w131+'w131-country/country-177-conditions.csv')}
check('baseline 177 country candidate',len(country)==177 and all(not x['actual_population'] and not x['actual_capacity'] for x in country.values()))
check('population budgets', [sum(int(r['migration_candidate_'+k]) for r in country.values()) for k in ('total','urban','rural')]==[500000000,350000000,150000000])
raw=source('docs/design/world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz',local=root/'w121-transport/inputs/territorial-allocation-candidate.npz')
rast=np.load(io.BytesIO(raw)); ix=rast['territorial_index_candidate']; land=rast['physical_land_candidate']; status=rast['allocation_status']
new={k:int(v['stable_grid_index']) for k,v in country.items() if k in ['P143','P144','P145','P146','P147']}
check('W108 exact detached 697 and 4043',np.count_nonzero((status==6)&land)==697 and np.count_nonzero((status==3)&land&np.isin(ix,list(new.values())))==4043)
district=jsrc(w131+'w131-district/district-input.json')
assets=jsrc(w131+'w131-assets/fixtures.json')
life=jsrc(w131+'w131-life/fixture.json')
pending('production actual recovery','G2 visual gate 12 failed; design inputs only. 0/115 runtime acceptance.')
pending('W131 life/bridge actual namespace sharing','Different original synthetic world IDs; W132 same-snapshot synthetic wrapper is a design comparison only, no unified real runtime save.')
def manifest(lane):
 d=root/lane; f=d/'integrity-sha256.txt'
 if not f.exists():pending(lane+' manifest','not frozen');return False
 for l in f.read_text().splitlines():
  h,fn=l.split(None,1); fn=fn.strip().lstrip('*'); q=d/fn
  check(lane+' manifest '+fn,q.is_file() and sha(q.read_bytes())==h,h)
 return True
def finish():
 summary=collections.Counter(x['result'] for x in results)
 (out/'crosscheck.json').write_text(json.dumps(dict(snapshot=BASE,scope='Independent design input QA only; no production, game, human visual or real capacity acceptance',summary=summary,results=results),ensure_ascii=False,indent=2)+'\n')
 print(dict(summary))
if a.baseline_only:finish();raise SystemExit
# Lane-specific checks appended.
def contact():
 d=root/'w132-contact'; manifest('w132-contact')
 if not (d/'contact-results.csv').exists():return
 f={x['id']:x for x in assets['fixtures']}
 pp={r['id']:{k:float(v) if k!='id' else v for k,v in r.items()} for r in rows(d/'profiles.csv')}
 rr=rows(d/'contact-results.csv'); lookup={(r['body'],r['case']):r for r in rr}
 check('contact unique body/case',len(rr)==len(lookup))
 def cmp(b,c,measure,limit,ok):
  r=lookup[(b,c)];check('contact '+b+' '+c,abs(float(r['measure'])-measure)<=2e-6 and abs(float(r['limit'])-limit)<=2e-6 and (r['condition_pass']=='True')==ok)
 chair=f['FX02']; seat=chair['capacity']['seat_height_m']; top=next(x for x in chair['parts'] if x['id']=='top')
 for b,v in pp.items():
  w=v['hip_width']+.05
  cmp(b,'FX02 hip clearance',w,top['size'][0],w<=top['size'][0])
  mh=abs(seat-v['popliteal']-.015)
  cmp(b,'FX02 seat height mismatch abs',mh,.05,mh<=.05)
  mw=chair['capacity']['mass_limit_kg']
  cmp(b,'FX02 nominal static mass',v['mass'],mw,v['mass']<=mw)
  for mu in [.02,.1]:
   slope=.04; vertical_force=v['mass']*9.81
   tangent=vertical_force*slope/math.sqrt(1+slope*slope)
   avail=vertical_force*mu/math.sqrt(1+slope*slope)
   cmp(b,'RAMP static mu='+str(mu),tangent,avail,tangent<=avail)
  d0=math.sqrt(.3**2+(.9-v['shoulder_h'])**2)
  cmp(b,'FX06 near reach',d0,v['arm_reach'],d0<=v['arm_reach'])
 j=read(d/'validation.json')
 check('contact scope only artificial',not j['actual_game_pass'] and not j['actual_body_physics_pass'])
 for r in read(d/'source-manifest.json'):
  raw=source(r['source_path'],r['source_commit'])
  check('contact explicit source receipt '+r['name'],sha(raw)==r['sha256'] and blob(raw)==r['git_blob'])
 pending('human physical contact','Synthetic envelope and static load constraints not human gait/force/accommodation proof.')
def body():
 d=root/'w132-body';manifest('w132-body')
 def arr(mode,name):
  path=fixed+'stage1/'+mode+'/geometry.npz'
  return np.load(io.BytesIO(source(path,G2,d/'parallel'/name)))
 if not (d/'parallel/direct.npz').exists():return
 x,y=arr('direct','direct.npz'),arr('field-local','field-local.npz')
 check('same original surface array size',x['exterior_v'].shape==y['exterior_v'].shape==(67994,3) and x['exterior_f'].shape==y['exterior_f'].shape==(135968,3))
 for part in sorted(set(x['parts'])-{'pelvis'}):
  keys=[k for k in x.files if k.startswith(str(part)+'_')]
  check('raw matched identical non-pelvis '+str(part),all(np.array_equal(x[k],y[k]) for k in keys),len(keys))
 for n,ds in [('K',x),('M',y)]:
  v=ds['exterior_v']; f=ds['exterior_f']; check('raw mesh finite indices '+n,np.isfinite(v).all() and f.min()==0 and f.max()<len(v))
  sumv=abs(np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6)
  check('raw mesh enclosed 68.118L '+n,abs(sumv-.068118217)<1e-7,sumv)
  # manifold of actual triangular exterior edge counts
  e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1)
  _,c=np.unique(e,axis=0,return_counts=True)
  check('raw mesh all exterior edges twice '+n,(c==2).all(),int((c!=2).sum()))
 pending('G2 actual visual acceptance','Original K/M still rejected. New synthetic cross-section evidence does not change actual G2 gate.')
contact();body()
def country_checks():
 d=root/'w132-country'; manifest('w132-country')
 if not (d/'new-five-cell-policy.csv.gz').exists():return
 cc=rows(d/'country-177-water-demand-and-conditions.csv')
 check('W132 all candidate IDs and budgets preserved',len(cc)==177 and set(r['country_id'] for r in cc)==set(country) and all(all(int(r['migration_candidate_'+k])==int(country[r['country_id']]['migration_candidate_'+k]) for k in ['total','urban','rural']) for r in cc))
 check('all real capacity columns stay null',all(not r[k] for r in cc for k in ['actual_population','actual_water_capacity','actual_food_capacity','actual_power_capacity','actual_road_capacity','natural25_input']))
 for r in cc:
  need=int(r['migration_candidate_urban'])*120+int(r['migration_candidate_rural'])*80
  check('water demand independently '+r['country_id'],int(r['water_net_required_L_day'])==need and int(r['water_net_required_L_14d'])==need*14)
 pol=read(d/'policy-inputs.json')
 params={r['id']:r for r in pol['scenarios']}
 cs=rows(d/'new-five-cell-policy.csv.gz'); ss=rows(d/'new-five-policy-comparison.csv')
 check('all 4043 cells * 5 distinct cases',len(cs)==4043*len(params) and len(set((r['scenario'],r['cell_id']) for r in cs))==len(cs))
 goods=collections.defaultdict(lambda:[0,0,0])
 cells=collections.Counter()
 expectedset=set(np.flatnonzero((status==3)&land&np.isin(ix,list(new.values()))))
 for scenario in params:
  subset=[r for r in cs if r['scenario']==scenario]
  check('raw W108 exact assigned cell identities '+scenario,set(int(r['cell_id']) for r in subset)==expectedset and all(ix.flat[int(r['cell_id'])]==int(r['stable_grid_index'])==new[r['country_id']] for r in subset))
  invalid=[]
  for r in subset:
   cid=r['country_id']; v=params[scenario]
   areas=sum(float(r[k]) for k in ('housing_m2','food_m2','industrial_resource_m2','protected_m2','unallocated_sliver_m2'))
   if not (abs(areas-4363323.13)<1 and int(r['urban_placed'])*v['urban_m2']+int(r['rural_placed'])*v['rural_m2']<=int(r['housing_m2']) and int(r['nominal_food_equivalent'])*1000<=int(r['food_m2']) and (int(r['food_screen']) or int(r['nominal_food_equivalent'])==0)):invalid.append(r['cell_id'])
   k=(scenario,cid);goods[k][0]+=int(r['urban_placed']);goods[k][1]+=int(r['rural_placed']);goods[k][2]+=int(r['nominal_food_equivalent'])
  check('all area/placement constraints '+scenario,not invalid,{'cell_count':len(subset),'invalid_cells':invalid})
 for r in ss:
  u,rr,f=goods[(r['scenario'],r['country_id'])]
  check('country aggregation '+r['scenario']+' '+r['country_id'],u==int(r['urban_placed']) and rr==int(r['rural_placed']) and f==int(r['food_nominal_equiv']) and int(r['housing_shortfall'])==int(r['population_candidate'])-u-rr and r['formal_adopted']=='False' and not r['actual_water_capacity'] and not r['actual_network_capacity'] and not r['actual_food_yield'])
 pending('actual 177 capacity','Land and water indicators only; food and trade/network capacity not measured.')
def face():
 d=root/'w132-face';manifest('w132-face')
 if not (d/'diagnostic-results.json').exists(): return
 j=read(d/'diagnostic-results.json')
 check('face artificial scope',j['status']=='artificial_nonhuman_only' and not j['human_visual_pass'])
 for n,c in j['cases'].items():
  t=j['thresholds']
  g=[c['trace_gap']<=t['trace_gap'],c['slope_jump']<=t['slope_jump'],c['curvature_jump']<=t['curvature_jump'],c['center_relief']>=t['crest_min']]
  check('face diagnostic independent thresholds '+n,all(g)==c['pass_all'] and c['pass_all']==(n=='connected'))
 pending('face actual source views','Reference coverage or synthetic seam evidence does not establish anatomical curvature, likeness or G4 quality.')
def recon():
 j=read(root/'w132-root/reconstruction-probe-results.json'); rr=rows(root/'w132-root/reconstruction-sections.csv')
 check('root reconstruction 2 x 3 x 13',len(rr)==78 and j['status']=='synthetic_design_diagnostic_only_no_human' and j['unit']=='mm')
 for x in j['summary']:
  v=[r for r in rr if r['shape']==x['shape'] and r['method']==x['method']]
  s=[float(r['heldout_support_max_error_mm']) for r in v]; h=[float(r['section_sampled_Hausdorff_mm']) for r in v]
  check('root reconstruction row max/mean '+x['shape']+' '+x['method'],len(v)==13 and np.allclose([max(s),np.mean(s),max(h),np.mean(h)],[x['max_support_mm'],x['mean_support_mm'],x['max_Hausdorff_mm'],x['mean_Hausdorff_mm']],rtol=0,atol=1e-9))
 check('root exact ellipse not irregular fit',next(x for x in j['summary'] if x['shape']=='ellipse' and x['method']=='C-front-side-oblique')['max_Hausdorff_mm']<.2 and next(x for x in j['summary'] if x['shape']=='irregular' and x['method']=='C-front-side-oblique')['max_Hausdorff_mm']>7)
country_checks();face();recon()
def district_checks():
 d=root/'w132-district';manifest('w132-district')
 p=d/'design-candidate.json'
 if not p.exists():return
 x=read(p)
 check('district comparison only',x['status']=='DESIGN_COMPARISONS_ONLY')
 for r in x['source']:
  raw=source(r['path'],r['fixed_commit'])
  check('district source receipt '+r['path'],sha(raw)==r['sha256'] and blob(raw)==r['git_blob'])
 rooms={r['id']:r for b in district['buildings'] for floor in b.get('floorplans',[]) for r in floor['rooms']}
 expected=set(t['test'].split(' asset not linked')[0] for t in unv if 'asset not linked' in t['test'])
 seen=set()
 for v in x['nine_reservation_mappings']:
  rid=v['room_id'];i=v['item_index']; seen.add(rid+'/'+str(i)); room=rooms[rid]; prev=room['items'][i]; bb=v['original_bbox']; sx,sy,sz=x['fixture_types'][v['candidate_fixture_type']]['size_WHD_m']
  check('mapped old placement '+rid,bb==prev['bbox'] and v['original_retained'] and v['previous_type']==prev['type'] and v['service_clear']==prev['service_clear'])
  check('new type footprint and height '+rid,np.allclose(sorted([sx,sz]),sorted([bb[2]-bb[0],bb[3]-bb[1]])) and abs(sy-prev['height'])<1e-8)
  check('new type full envelope '+rid,rect_contains(room['bbox'],bb) and rect_contains(room['bbox'],v['service_clear']))
 check('W131 all nine generic reservations mapped',seen==expected)
 for fi,f in x['fixture_types'].items():
  for part in f['parts']:
   check(fi+' part positive contained '+part['id'],all(0<=o and s>0 and o+s<=lim+1e-8 for o,s,lim in zip(part['origin_XYZ_m'],part['dimensions_WHD_m'],f['size_WHD_m'])))
 for c in x['dining_candidates']:
  cs=c['chairs']; box=c['room_bbox']; tb=c['table_bbox']
  check(c['tag']+' independent dimension', np.allclose([tb[2]-tb[0],tb[3]-tb[1]],[1.4,.8]) and len(cs)==3 and c['no_runtime'])
  check(c['tag']+' no swept overlap',all(rect_contains(box,r['swept_AABB']) and not overlap(r['swept_AABB'],tb) and not overlap(r['swept_AABB'],c['kitchen_bbox']) for r in cs) and not any(overlap(r['swept_AABB'],s['swept_AABB']) for r,s in itertools.combinations(cs,2)))
  for r in cs:
   check(c['tag']+' chair actual fixture dimensions '+r['seat_id'],np.allclose(sorted([r['seated'][2]-r['seated'][0],r['seated'][3]-r['seated'][1]]),[.52,.55]) and r['seat_height_m']==.45 and abs(math.hypot(*r['pull_delta_XZ'])-.35)<1e-8)
  check(c['tag']+' explicitly no seated pose',all(not r['simultaneous_seat_pose_verified'] for r in c['path_cases']))
 wet=x['wet_area_alt_candidate']
 check('wet no swept overlap of fixture/service boxes',all(rect_contains(wet['room_bbox'],r['bbox']) and rect_contains(wet['room_bbox'],r['service_clear']) for r in wet['fixtures']) and not any(overlap(r['bbox'],z['bbox']) for r,z in itertools.combinations(wet['fixtures'],2)))
 ramp=x['garden_ramp']
 check('ramp joins old entry approach',district['nodes']['N']==[170,55] and district['nodes']['N0']==[170,72] and ramp['link_bbox'][0]==170 and 55<=ramp['link_bbox'][1]<ramp['link_bbox'][3]<=72 and ramp['link_bbox'][2]==ramp['low_landing'][0] and ramp['low_landing'][2]==ramp['surface_bbox'][0] and ramp['surface_bbox'][2]==ramp['high_landing'][0])
 check('ramp slope actual arithmetic',abs(ramp['rise_m']/ramp['nominal_run_m']-.04)<1e-9 and ramp['not_egress_certified'])
 for c in ramp['cases']:
  check('ramp declared fit '+str(c['width_m']), c['width_fit']==(c['width_m']+.02<=ramp['clear_width_m']) and c['landing_fit']==(c['turn_square_m']+.02<=1.8) and c['slope_fit']==(.04<=c['slope_limit']) and not c['actual_contact'])
 j=root/'w132-contact/dining-integration.json'
 if j.exists():
  q=read(j); rr=rows(root/'w132-contact/dining-fit.csv')
  check('contact exact final district SHA',q['district_sha256']==sha(p.read_bytes()))
  for tag in q['counts']:
   sub=[r for r in rr if r['layout']==tag]
   expected_fit=sum(r['conditional_fit']=='True' for r in sub)
   check('contact dining integration '+tag,len(sub)==216 and len(set((r['west_profile'],r['east_profile'],r['north_profile']) for r in sub))==216 and expected_fit==q['counts'][tag]['conditional_fit'] and expected_fit==27)
 pending('W131 unresolved fixture entries','9 generic reservations linked by matching dimensions; real object mesh/load/use still not tested.')
 pending('garden / ramp','Plan link and static limitations calculated; actual ground, physical contact and egress not verified.')
 pending('dining three people','Chair positioning + approach and synthetic knee envelope tested; simultaneous actual seated posture and bodies unverified.')
district_checks()

def same_save():
 d=root/'w132-root'
 q=read(d/'same-save-fixture.json'); r=read(d/'same-save-results.json')
 refs={k:source(w131+v) for k,v in {'snapshot':'w131-life/snapshot-normal.json','life':'w131-life/fixture.json','bridge':'w131-bridge/cross-lane-results.json','old_separate_probe':'w131-bridge/save-fixture.json','district':'w131-district/district-input.json'}.items()}
 hashes={k:sha(v) for k,v in refs.items()}
 snapshot=json.loads(refs['snapshot']); l=json.loads(refs['life']); bridge=json.loads(refs['bridge']); old=json.loads(refs['old_separate_probe'])
 canonical=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
 known={x['id'] for x in l['people']}; anchors={x['place_id']:x['entry_anchor'] for x in bridge['entry_anchors']}
 def valid(w):
  try:
   p=w['payload']
   return (w['payload_sha256']==canonical(p) and p['snapshot_digest']==canonical(snapshot)==canonical(p['snapshot']) and p['original_source_sha256']==hashes and p['source_commit']==BASE and p['world_id']==snapshot['world_id']!=old['state']['world_id'] and p['branch_id']==snapshot['branch_id'] and isinstance(p['world_time_us'],str) and p['world_time_us']==snapshot['world_time_us']=='43200000000' and all(p[k] is None for k in ['country_id','tick_id','bio_time_us','actual_district_site']) and len(p['placements'])==8 and {x['person_id'] for x in p['placements']}==known and all(x['body_position_m'] is None and x['world_id']==p['world_id'] and x['branch_id']==p['branch_id'] and x['place_id']==snapshot['state'][x['person_id']]['place'] and x['door_anchor']==anchors[x['place_id']] for x in p['placements']))
  except (KeyError,TypeError):return False
 check('same save exact five hashes and original snapshot',valid(q) and r['source_sha256']==hashes and not r['actual_runtime_test'] and r['person_count']==8)
 import copy
 for name, mutate in [
 ('numberclock',lambda p:p.update(world_time_us=43200000000)),
 ('oldworld',lambda p:p.update(world_id=old['state']['world_id'])),
 ('country',lambda p:p.update(country_id='P143')),
 ('inventtick',lambda p:p.update(tick_id='1')),
 ('wrongbody',lambda p:p['placements'][0].update(body_position_m=[1,2,3])),
 ('duplicate',lambda p:p['placements'].__setitem__(1,p['placements'][0])),
 ('balance',lambda p:p['snapshot']['balances'].__setitem__('liv:w131-aya',0)),
 ('wrongsite',lambda p:p.update(actual_district_site='unknown')),
 ('flipsign',lambda p:p['placements'][0]['door_anchor']['native_m'].__setitem__(2,-p['placements'][0]['door_anchor']['native_m'][2]))]:
  z=copy.deepcopy(q); mutate(z['payload']); z['payload_sha256']=canonical(z['payload'])
  check('same save independent rehashed negative '+name,not valid(z))
same_save()

def additional():
 d=root/'w132-body'; j=read(d/'results.json'); rr=rows(d/'scalar-comparison.csv')
 z=np.array([float(r['height_m']) for r in rr]); u=np.array([float(r['piecewise_linear_m2']) for r in rr]); v=np.array([float(r['scalar_candidate_m2']) for r in rr]); i=np.argmin(abs(z-1.015));sc=j['scalar']
 integral=lambda y:float(np.sum(np.diff(z)*(y[1:]+y[:-1])/2))
 check('body scalar independent volume integral',abs(integral(u)-sc['integral_target_m3'])<1e-10 and abs(integral(v)-sc['integral_candidate_m3'])<1e-10 and abs(integral(v)-integral(u))<1e-7)
 slope=lambda y:abs((y[i]-y[i-1])/(z[i]-z[i-1])-(y[i+1]-y[i])/(z[i+1]-z[i]))
 check('body scalar independent derivative discontinuity',abs(slope(u)-sc['original_slope_jump_m2_per_m'])<1e-7 and abs(slope(v)-sc['candidate_finite_difference_slope_jump_m2_per_m'])<1e-7)
 check('body scalar preserves fixed 3 anchor values positive',np.allclose(u[[0,i,-1]],v[[0,i,-1]]) and (v>0).all())
 check('body no adoption',j['scope']=='diagnostic_only_no_human_model_no_adoption')
 d=root/'w132-face'; facepath='docs/design/human-liv-individuality-r01/vr01-vr02-reference-r01/face-axis-review.csv'
 orig=rsrc(facepath,local=d/'source'/facepath.replace('/','__'))
 now=rows(d/'face-117-crosswalk.csv'); refs=rows(d/'reference-packets.csv')
 check('117 face IDs and original evidence retained',len(orig)==len(now)==117 and len({r['axis_id'] for r in now})==117 and all(all(r[k]==o[k] for k in o) for r,o in zip(now,orig)))
 check('face 10 packet links and 0 real 3d',len(refs)==10 and all(r['status']=='NOT_RUN_REAL_3D' for r in refs) and all(r['w132_packet_gate']=='NOT_RUN_REAL_3D' and set(r['next_packet'].split('/'))<={v['packet'] for v in refs} for r in now))
 for r in read(d/'source-extra.json'):
  raw=source(r['path'],r['commit'],d/'source'/r['path'].replace('/','__'))
  check('face exact source receipt '+r['path'],sha(raw)==r['sha256'] and blob(raw)==r['blob'])
 d=root/'w132-country'
 for r in read(d/'source-manifest.json')['sources']:
  raw=source(r['repo'],local=root/r['local'])
  check('country exact source receipt '+r['repo'],sha(raw)==r['sha256'] and blob(raw)==r['git_blob'])
additional()
def limits():
 # separate archived outlet code space from W108 current territory code
 water=jsrc('docs/design/world-177-natural-review-r01/hydro/five-country-water-review.json',local=root/'w131-country/source/water.json')['records']
 for r in rows(root/'w132-country/water-catchment-boundary.csv'):
  v=water[r['reference_code']]
  check('watershed source exact '+r['country_id'],int(r['W108_old_pending_numeric_code'])==v['code'] and int(r['W108_current_grid_code'])==new[r['country_id']] and int(r['old_outlets'])==v['distinct_sea_terminal_outlets'] and int(r['old_outlets_outside_country'])==v['sea_outlet_outside_region_count'] and int(r['old_crossborder_import_edges'])==v['topology_edges_import_from_other_territories'] and int(r['old_crossborder_export_edges'])==v['topology_edges_export_to_other_territories'] and int(r['old_outlet_associated_catchment_cells'])==v['total_matching_outlet_catchment_cells_world'] and int(r['old_outlet_associated_outside_cells'])==v['matching_outlet_catchment_cells_outside_own_area'] and all(not r[k] for k in ['actual_runoff','actual_supply','actual_water_rights']))
 f=next(v for v in assets['fixtures'] if v['id']=='FX15')
 for r in rows(root/'w132-contact/carry-force-requirements.csv'):
  w=f['nominal_mass_kg']+f['capacity']['payload_kg']*float(r['fill_fraction'])
  check('carry force independent '+r['fill_fraction']+' '+r['lever_m_assumed'],abs(float(r['gross_kg'])-w)<1e-7 and abs(float(r['weight_N'])-w*9.81)<1e-6 and abs(float(r['per_hand_vertical_N_if_even'])-w*9.81/2)<1e-6 and abs(float(r['per_hand_moment_Nm_if_even'])-w*9.81/2*float(r['lever_m_assumed']))<1e-6 and not r['actual_force_capacity'] and not r['actual_grip_capacity'])
 refs=rows(root/'w132-face/primary-references.csv')
 check('face references only links with explicit limits',len(refs)>=8 and all(r['primary_source'].startswith('https://') and 'link only' in r['rights'] and r['limit'] for r in refs))
 pending('face literature anatomical transfer','Source citations are not geometry nor universal thresholds; nose lumen before/after contradiction noted, resolve original table before use.')
limits()
def section_checks():
 d=root/'w132-body'; rr=rows(d/'cross-sections.csv')
 for label,name,mode in [('K','direct.npz','direct'),('M','field-local.npz','field-local')]:
  z=np.load(io.BytesIO(source(fixed+'stage1/'+mode+'/geometry.npz',G2,d/'parallel'/name))); edge_sets=[]
  for part in ['pelvis','thigh.R','thigh.L','waist']:
   v,f=z[part+'_3_v'],z[part+'_3_f']
   e=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
   edge_sets.append(v[e])
  for h in [850.5,950.5,955.5,973.5,987.5,1014.5,1050.5,1109.5]:
   # geometric points from unique edges, independent of face orientation and per-triangle endpoint pairing
   zz=h/1000+1e-10; points=[]
   for v in edge_sets:
    e=v[(np.min(v[:,:,2],axis=1)<zz)&(np.max(v[:,:,2],axis=1)>zz)]
    t=(zz-e[:,0,2])/(e[:,1,2]-e[:,0,2])
    points.append(e[:,0,:2]+t[:,None]*(e[:,1,:2]-e[:,0,:2]))
   y=np.concatenate(points); rw,rd=np.ptp(y,axis=0)*1000
   r=next(x for x in rr if x['candidate']==label and float(x['height_mm'])==h)
   check('body independently sliced edge points '+label+' '+str(h),np.allclose([rw,rd],[float(r['width_mm']),float(r['depth_mm'])],rtol=0,atol=1e-6))
section_checks()
def remaining():
 for r in rows(root/'w132-body/fixed-sections.csv'):
  a=np.reshape(json.loads(r['axes']),(3,3)); err=max(abs(float(r['actual_width_mm'])-float(r['target_width_mm'])),abs(float(r['actual_depth_mm'])-float(r['target_depth_mm'])))
  check('fixed artificial section '+r['mode']+' '+r['part']+' '+r['section'],np.allclose(a@a.T,np.eye(3),atol=1e-10) and abs(err-float(r['max_error_mm']))<1e-9 and err<=1 and not r['biological_target'])
 for r in rows(root/'w132-body/region-gates.csv'):
  check('region target not invented '+r['region'],r['biological_target']=='未取得' and r['negative_control'] and r['pass_evidence'])
 for r in read(root/'w132-face/source-manifest.json'):
  p=root/'w132-face/source'/r['path'].replace('/','__')
  data=source(r['path'],r['commit'],p)
  check('face exact baseline receipt '+r['path'],sha(data)==r['sha256'] and blob(data)==r['blob'] and len(data)==r['size'])
remaining()
for r in read(root/'w132-body/source-manifest.json'):
 p=root/'w132-body/source'/r['path'].removeprefix(fixed).replace('/','__')
 data=source(r['path'],r['commit'],p)
 check('body exact source receipt '+r['path'],blob(data)==r['git_blob'] and sha(data)==r['sha256'] and len(data)==r['size'])
delta=rows(root/'w132-root/w131-unverified-delta.csv')
check('W131 exact 12 unresolved preserved, no formal closure',len(delta)==12 and {(r['prior_case'],r['prior_status'],r['prior_detail']) for r in delta}=={(r['test'],r['result'],r['detail']) for r in unv} and all(r['formal_closed']=='False' and r['production_or_game_remaining'] for r in delta))
b=root/'w132-body'; olddata=jsrc(fixed+'stage1/diagnosis.json',G2,b/'source/stage1__diagnosis.json')
for label,now in read(b/'results.json')['mass_moment_replay'].items():
 v=olddata['records'][label]['actual']
 check('mass moments agree original '+label,abs(v['mass_kg']-now['mass_kg'])<1e-8 and abs(v['volume_m3']*1000-now['volume_L'])<1e-8 and np.allclose(np.array(v['com_m'])*1000,now['center_mm'],rtol=0,atol=1e-7) and np.allclose(v['inertia_kg_m2'],now['inertia_kg_m2'],rtol=0,atol=1e-8))
finish()
