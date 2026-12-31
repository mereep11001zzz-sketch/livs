from pathlib import Path
import csv,numpy as np,math,json,collections as C,hashlib,subprocess
P=Path(__file__).resolve().parent;B=P.parent
def t(p):return list(csv.DictReader((P/p).open(encoding='utf8'),delimiter='\t'))
def ex(p):return list(csv.DictReader((B/p).open(encoding='utf-8-sig'),delimiter='\t'))
f=np.load(B/'livs-modern-geography-r01/Hstrict-exact-geography.npz');g=np.load(B/'livs-history-society-r05/geo-source/territory.npz')
z=f['z'].ravel().astype(np.int32);own=g['territorial_index_candidate'].ravel();land=f['land'].ravel().astype(bool);sea=f['sea'].ravel().astype(bool);H,W=1500,3000;R=1250
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat))
anchor={};ids={}
for q in (P/'8-country-logistics-anchors.txt').read_text().splitlines():
 i,c,u=q.split();ids[c]=int(i);anchor[c]=int(u)
def adj(a,b):
 x,y=a//W,a%W;xx,yy=b//W,b%W
 return ((x==xx)&(((y-yy)%W==1)|((yy-y)%W==1)))|((y==yy)&(np.abs(x-xx)==1))
def geom(a):
 a=np.asarray(a,dtype=np.int64);assert len(a)>0
 if len(a)==1:return 0.,0.
 u,v=a[:-1],a[1:];assert np.all(adj(u,v));uy=u//W;vy=v//W
 d=np.where(uy==vy,ew[uy],ns[np.minimum(np.minimum(uy,vy),H-2)])
 return float(d.sum()),float(np.max(np.abs(z[u]-z[v])/(1000*d)))
def paths(p,key='edge_id'):
 d=C.defaultdict(list)
 for q in t(p):
  k=(q[key],q.get('segment',q.get('mode','')));assert len(d[k])==int(q['sequence']);d[k].append(int(q['cell_id']))
 return d
r=t('overlay-grade12-borders.tsv');prior=ex('livs-production-logistics-r01/grade12-borders.tsv')
assert {(x['country_a'],x['country_b']):x['contact_faces'] for x in r}=={(x['country_a'],x['country_b']):x['contact_faces'] for x in prior}
p=paths('overlay-grade12-paths.tsv');checks=0;cellcount=0
for x in r:
 if x['path_found']!='1':continue
 a,b=x['country_a'],x['country_b'];q=p['L-'+a+'-'+b,'land'];d,h=geom(q);cellcount+=len(q)
 assert q[0]==anchor[a] and q[-1]==anchor[b] and h<=.12+1e-12 and abs(d-float(x['distance_km']))<2e-5
 cells=np.asarray(q);assert np.all(land[cells]) and set(own[cells])=={ids[a],ids[b]};n=np.nonzero(own[cells[:-1]]!=own[cells[1:]])[0];assert len(n)==1 and q[n[0]]==int(x['border_a']) and q[n[0]+1]==int(x['border_b'])
 checks+=1
for depth in (0,30):
 p=paths(f'overlay-grade12-sea{depth}-paths.tsv')
 for x in t(f'overlay-grade12-sea{depth}.tsv'):
  a,b=x['country_a'],x['country_b'];key=f'S{depth}-{a}-{b}';aa=p[key,'land_a'];bb=p[key,'land_b'];ss=p[key,'ocean'];cellcount+=len(aa)+len(bb)+len(ss)
  assert aa[0]==anchor[a] and bb[0]==anchor[b] and aa[-1]==int(x['land_a']) and bb[-1]==int(x['land_b'])
  assert ss[0]==int(x['water_a']) and ss[-1]==int(x['water_b']) and adj(aa[-1],ss[0]) and adj(bb[-1],ss[-1])
  assert np.all(land[aa]) and np.all(own[aa]==ids[a]) and np.all(land[bb]) and np.all(own[bb]==ids[b]) and np.all(sea[ss]) and int(np.min(-z[ss]))>=depth
  da,ga=geom(aa);db,gb=geom(bb);ds,gg=geom(ss);assert max(ga,gb)<=.12+1e-12 and abs(da-float(x['land_feeder_a_km']))<2e-5 and abs(db-float(x['land_feeder_b_km']))<2e-5 and abs(ds-float(x['sea_distance_km']))<2e-5
  checks+=1
lp=paths('local-path-cells.tsv','route_id')
for x in t('local-path-shapes.tsv'):
 q=lp[x['route_id'],x['mode']];d,h=geom(q);assert abs(d-float(x['distance_km']))<2e-5
 if x['mode']=='sea':assert np.all(sea[q]) and min(-z[q])>=30
 else:
  assert np.all(land[q]) and len(set(own[q]))==1
  if x['grade_condition']=='12%':assert h<=.12+1e-12
# independent fine-array parent mean check (saved float32 data, not measured microterrain).
fine=np.load(P/'8-site-fine-terrain-candidate.npz');sites=t('8-site-proposals.tsv');maxerr=0.;fine_n=0
for x in sites:
 c=x['country_id'];y,j=divmod(int(x['proposed_life_site']),W);a=fine[c]
 for dy in range(-2,3):
  for dx in range(-2,3):
   cell=(y+dy)*W+(j+dx)%W;q=a[(dy+2)*32:(dy+3)*32,(dx+2)*32:(dx+3)*32]
   if own[cell]==ids[c] and land[cell]:
    err=abs(float(q.astype(float).mean())-int(z[cell]));maxerr=max(maxerr,err);assert err<.001;fine_n+=1
   else:assert np.isnan(q).all()
# independently verify candidate delta is in old unowned ocean, no current protected path, no actual application.
d=t('N08-southern-island-expansion-delta.tsv');cells={int(x['cell_id']) for x in d};assert len(cells)==32 and all(own[u]==0 and sea[u] and -z[u]<=300 for u in cells)
protect=set()
for file in ['livs-production-logistics-r01/grade06-sea30-paths.tsv','livs-production-logistics-r01/grade12-sea30-paths.tsv']:
 for x in ex(file):
  if x['segment']=='ocean':protect.add(int(x['cell_id']))
for x in ex('livs-modern-geography-r01/sea-paths.tsv'):
 if x['id'].startswith('ISL-N08'):protect.add(int(x['cell_id']))
assert not cells&protect
islets=t('N08-fine-islet-survey-candidates.tsv');assert all(sea[int(x['ocean_parent_cell'])] and int(x['ocean_parent_cell']) not in cells|protect for x in islets)
# flow conservation independently check all 177 outcomes and edge capacity.
f=t('overlay-food-flows.tsv');e=t('overlay-route-capacity.tsv');ends=t('177-country-overlay-food-outcomes.tsv');a=C.Counter();inc=C.Counter();out=C.Counter();nr=C.Counter()
for q in f:
 n=int(q['shipment_t']);s,k=q['scenario'],q['commodity'];a[s,q['edge_id']]+=n;inc[s,k,q['to_country']]+=n;out[s,k,q['from_country']]+=n
for q in e:
 n=a[q['scenario'],q['edge_id']];assert n==int(q['used_t']) and n+int(q['remaining_t'])==int(q['capacity_t'])
for q in ends:
 s,k,c=q['scenario'],q['commodity'],q['country_id'];inj,arr,delivery,loss,unmet=map(int,[q['export_t'],q['gross_arrival_t'],q['net_arrival_t'],q['transfer_loss_t'],q['unmet_t']])
 assert inc[s,k,c]+inj==out[s,k,c]+arr and arr==delivery+loss and max(0,int(q['local_demand_t'])-int(q['operating_local_output_proxy_t']))==delivery+unmet
 assert max(0,int(q['operating_local_output_proxy_t'])-int(q['local_demand_t']))==inj+int(q['unshipped_exportable_t'])
 nr[s,c]+=int(q['terminal_used_t'])
for x in t('overlay-terminal-throughput.tsv'):
 assert nr[x['scenario'],x['country_id']]==int(x['used_t']) and int(x['used_t'])+int(x['remaining_t'])==int(x['capacity_t'])
assert sum(int(x['unmet_t']) for x in ends if x['scenario']=='CONDITIONAL_OPEN_TARGET')==0
assert all(x['passed']=='True' for x in t('design-guard-checks.tsv'))
# Deterministic replay of design outputs/flow (network shapes independently verified, separate rerun possible).
files=[x for x in P.iterdir() if x.suffix in ('.tsv','.json','.npz','.txt') and x.name not in ('plan.json','verification.json')]
hashes=lambda:{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in files}
before=hashes();subprocess.run(['python',str(P/'build.py')],check=True,stdout=subprocess.DEVNULL);subprocess.run(['python',str(P/'flow-overlay.py')],check=True,stdout=subprocess.DEVNULL);after=hashes();assert before==after,[k for k in before if before[k]!=after[k]]
r={'overlay_route_shapes_independent':checks,'overlay_route_path_cells':cellcount,'local_route_shapes_independent':len(t('local-path-shapes.tsv')),'fine_parent_means_checked':fine_n,'fine_saved_mean_max_error_m':maxerr,'N08_candidate_delta_no_protected_route_overlap':True,'N08_applied_change':False,'overlay_food_outcomes_independent':len(ends),'overlay_edge_capacity_records_independent':len(e),'design_and_flow_replay_exact':True,'output_hashes_unchanged':len(before),'actual_settlements_verified':0,'actual_food_deliveries_verified':0}
(P/'verification.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
