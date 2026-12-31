from pathlib import Path
import csv,numpy as np,math,json,collections as C,hashlib,subprocess
P=Path(__file__).resolve().parent;B=P.parent
def t(p):return list(csv.DictReader((P/p).open(encoding='utf8'),delimiter='\t'))
def ext(p):return list(csv.DictReader((B/p).open(encoding='utf-8-sig'),delimiter='\t'))
f=np.load(B/'livs-modern-geography-r01/Hstrict-exact-geography.npz');g=np.load(B/'livs-history-society-r05/geo-source/territory.npz')
z=f['z'].ravel().astype(np.int32);own=g['territorial_index_candidate'].ravel();land=f['land'].ravel().astype(bool);sea=f['sea'].ravel().astype(bool)
H,W=1500,3000;R=1250;lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat))
anchor={};idn={}
for line in (P/'anchors.txt').read_text().splitlines():n,c,u=line.split();anchor[c]=int(u);idn[c]=int(n)
assert len(anchor)==177
def adj(x,y):
 x0,x1=x//W,x%W;y0,y1=y//W,y%W
 return ((x0==y0)&(((x1-y1)%W==1)|((y1-x1)%W==1)))|((x1==y1)&(np.abs(x0-y0)==1))
def geom(cells):
 a=np.asarray(cells,dtype=np.int64);assert len(a)>0
 if len(a)==1:return 0.,0.
 u,v=a[:-1],a[1:];assert np.all(adj(u,v)),list(zip(u[~adj(u,v)][:3],v[~adj(u,v)][:3]))
 uy=u//W;vy=v//W;distance=np.where(uy==vy,ew[uy],ns[np.minimum(np.minimum(uy,vy),H-2)])
 return float(distance.sum()),float(np.max(np.abs(z[u]-z[v])/(distance*1000)))
def pathfile(p):
 out=C.defaultdict(list)
 for x in t(p):
  key=(x['edge_id'],x['segment']);assert len(out[key])==int(x['sequence']);out[key].append(int(x['cell_id']))
 return out
# independently rederive all 327 contact counts from W108 grid and reverse wrap.
valid=set(idn.values());valid_arr=np.isin(own,list(valid))&land;oa=own.reshape(H,W);va=valid_arr.reshape(H,W)
contacts=C.Counter()
for a,b,mask in [(oa,np.roll(oa,-1,axis=1),va&np.roll(va,-1,axis=1)),(oa[:-1],oa[1:],va[:-1]&va[1:])]:
 x=a[mask];y=b[mask];k=x!=y;x=x[k].astype(np.int64);y=y[k].astype(np.int64);codes=np.minimum(x,y)*256+np.maximum(x,y);u,n=np.unique(codes,return_counts=True)
 for q,v in zip(u,n):contacts[(int(q//256),int(q%256))]+=int(v)
assert len(contacts)==327 and sum(contacts.values())==28180
routechecks=[];path_cells=0
for grade,cap in [('grade06',.06),('grade12',.12)]:
 p=pathfile(grade+'-paths.tsv')
 for x in t(grade+'-borders.tsv'):
  a,b=x['country_a'],x['country_b'];assert int(x['contact_faces'])==contacts[tuple(sorted((idn[a],idn[b])))]
  if x['path_found']!='1':continue
  q=p['L-'+a+'-'+b,'land'];path_cells+=len(q);d,g0=geom(q);assert q[0]==anchor[a] and q[-1]==anchor[b] and len(q)==int(x['path_cells']) and abs(d-float(x['distance_km']))<2e-5 and g0<=cap+1e-12 and abs(g0-float(x['max_grade']))<2e-6
  cells=np.asarray(q);assert np.all(land[cells]) and set(own[cells])=={idn[a],idn[b]};n=np.nonzero(own[cells[:-1]]!=own[cells[1:]])[0];assert len(n)==1 and q[n[0]]==int(x['border_a']) and q[n[0]+1]==int(x['border_b'])
  routechecks.append((grade,'land',a,b))
 for depth in (0,30):
  p=pathfile(f'{grade}-sea{depth}-paths.tsv')
  for x in t(f'{grade}-sea{depth}.tsv'):
   a,b=x['country_a'],x['country_b'];key=f'S{depth}-{a}-{b}';aa=p[key,'land_a'];bb=p[key,'land_b'];ss=p[key,'ocean'];path_cells+=len(aa)+len(bb)+len(ss)
   assert aa[0]==anchor[a] and bb[0]==anchor[b] and aa[-1]==int(x['land_a']) and bb[-1]==int(x['land_b'])
   assert ss[0]==int(x['water_a']) and ss[-1]==int(x['water_b']) and len(ss)==int(x['sea_cells']) and adj(aa[-1],ss[0]) and adj(bb[-1],ss[-1])
   aa0=np.array(aa);bb0=np.array(bb);ss0=np.array(ss)
   assert np.all(land[aa0]) and np.all(own[aa0]==idn[a]) and np.all(land[bb0]) and np.all(own[bb0]==idn[b]) and np.all(sea[ss0]) and int(np.min(-z[ss0]))==int(x['min_depth_m'])>=depth
   da,ga=geom(aa);db,gb=geom(bb);ds,gs=geom(ss);assert ga<=cap+1e-12 and gb<=cap+1e-12 and abs(da-float(x['land_feeder_a_km']))<2e-5 and abs(db-float(x['land_feeder_b_km']))<2e-5 and abs(ds-float(x['sea_distance_km']))<2e-5
   c0=geom([aa[-1],ss[0]])[0]+geom([bb[-1],ss[-1]])[0];assert abs(c0-float(x['coast_interface_km']))<2e-5
   routechecks.append((grade,'sea'+str(depth),a,b))
# independent capacity and mass ledger checks.
e=t('trade-edge-capacity-scenarios.tsv');flow=t('food-flow-shipments.tsv');ends=t('5310-country-food-flow-outcomes.tsv');ports=t('1062-country-terminal-capacity-scenarios.tsv')
Ceq=C.Counter();incoming=C.Counter();outgoing=C.Counter();node=C.Counter()
for v in flow:
 n=int(v['shipment_t']);assert n>0 and v['actual_trade']=='False';s=v['logistics_scenario'];k=v['commodity'];Ceq[s,v['edge_id']]+=n;incoming[s,k,v['to_country']]+=n;outgoing[s,k,v['from_country']]+=n
for v in e:
 s=v['logistics_scenario'];n=Ceq[s,v['edge_id']];assert n==int(v['used_t']) and n+int(v['remaining_t'])==int(v['capacity_t_if_constructed']) and v['actual_crossing_permission']=='False'
for v in ends:
 s,k,c=v['logistics_scenario'],v['commodity'],v['country_id'];inj=int(v['export_injected_t']);arr=int(v['gross_arrival_t']);deliver=int(v['delivery_net_t']);loss=int(v['transport_loss_t']);unmet=int(v['unmet_t']);d=int(v['domestic_demand_t']);p=int(v['operating_local_supply_proxy_t'])
 assert incoming[s,k,c]+inj==outgoing[s,k,c]+arr and arr==deliver+loss and max(0,d-p)==unmet+deliver
 assert max(0,p-d)==inj+int(v['unused_exportable_t']);node[s,c]+=int(v['terminal_used_t'])
 if v['T6_unresolved']=='True':assert (inj,arr,p)==(0,0,0)
for v in ports:
 s,c=v['logistics_scenario'],v['country_id'];assert node[s,c]==int(v['used_t']) and int(v['used_t'])+int(v['remaining_t'])==int(v['food_terminal_t_if_constructed']) and int(v['food_terminal_t_if_constructed'])+int(v['nonfood_reserved_t'])==int(v['terminal_t_if_constructed'])
unresolved={x['country_id'] for x in ext('livs-region-seat-site-r01/8-unresolved-conditions.tsv')}
target_unmet={x['country_id'] for x in ends if x['logistics_scenario']=='TARGET_SHARED_FREIGHT' and int(x['unmet_t'])>0};assert target_unmet==unresolved
assert all(x['passed']=='True' for x in t('physical-production-guard-checks.tsv'))
# replay deterministic across generated files (physical solver and the independent network solver)
paths=[p for p in P.glob('*') if p.suffix in ('.tsv','.json','.txt') and p.name not in ('physical-profiles.json','replay.json','network-verification.json')]
hashes=lambda:{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before=hashes();subprocess.run(['python',str(P/'build.py')],check=True,stdout=subprocess.DEVNULL);assert before==hashes()
n={'country_contact_pairs':len(contacts),'country_contact_faces':sum(contacts.values()),'route_shapes_independently_verified':len(routechecks),'route_counts':{'/'.join(k):v for k,v in C.Counter((x[0],x[1]) for x in routechecks).items()},'path_cells_independently_verified':path_cells,'food_edge_records_independently_conserved':len(e),'food_delivery_country_records_independently_conserved':len(ends),'terminal_records_independently_conserved':len(ports),'target_remaining_unmet_country_ids':sorted(target_unmet),'physical_replay_exact':True,'output_hashes_reproduced':len(before),'network_source_sha256':{'Hstrict-exact-geography.npz':hashlib.sha256((B/'livs-modern-geography-r01/Hstrict-exact-geography.npz').read_bytes()).hexdigest(),'territory.npz':hashlib.sha256((B/'livs-history-society-r05/geo-source/territory.npz').read_bytes()).hexdigest()},'actual_operational_routes_verified':0}
(P/'network-verification.json').write_text(json.dumps(n,ensure_ascii=False,indent=2)+'\n');print(json.dumps(n,ensure_ascii=False,indent=2))
