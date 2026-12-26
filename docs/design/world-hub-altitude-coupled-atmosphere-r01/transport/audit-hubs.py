"""World120 all 397 hubs, K5 terrain source, exact old paths/direct media and first-edge test."""
import sys,json,pathlib,hashlib,numpy as np
from collections import defaultdict
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
b=pathlib.Path(sys.argv[1]);zpath=pathlib.Path(sys.argv[2]);op=pathlib.Path(sys.argv[3]);op.mkdir(exist_ok=True)
src=b/'routes-source';L=np.fromfile(b/'terrain-base/D-land.bin','u1').astype(bool);O=np.fromfile(b/'terrain-base/D-sea.bin','u1').astype(bool);z=np.fromfile(zpath,'<i2');D=np.fromfile(b/'terrain-base/D-z.bin','<i2');T=np.load(pathlib.Path('w119-transport/inputs/territorial-allocation-candidate.npz'))['territorial_index_candidate'].ravel()
N=4500000;W=3000;H=1500
def read(p):return json.load(open(p))
def km(x,y):
 x=np.asarray(x);y=np.asarray(y);r,c=np.divmod(x,W);rr,cc=np.divmod(y,W);lat=np.arcsin(1-2*(r+.5)/H);lt=np.arcsin(1-2*(rr+.5)/H)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/W)**2),0,1))
hubs=read(src/'hubs.json');terms={x['hub_id']:x for x in read(src/'transport-terminals.json')};assert len(hubs)==397
def expand(a):
 p=[int(a[0])]
 for x,y in zip(a,a[1:]):
  r,c=divmod(x,W);rr,cc=divmod(y,W)
  if c==cc:
   s=W if y>x else -W;p.extend(range(x+s,y+s,s))
  elif r==rr:
   d=(cc-c+W//2)%W-W//2;s=1 if d>0 else -1;p.extend(r*W+(c+s*k)%W for k in range(1,abs(d)+1))
  else:raise ValueError((x,y))
 return p
def adjacency(p):
 r,c=np.divmod(p,W);return np.all(abs(np.diff(r))+np.minimum(abs(np.diff(c)),W-abs(np.diff(c)))==1)
def grade(x,y,a=z):return float(abs(int(a[y])-int(a[x]))/(10*km(x,y)))
arrival=defaultdict(list);departures=[];network=[]
def pathstat(id,p,medium,u=None,v=None):
 p=np.array(p,np.int32);assert adjacency(p)
 g=abs(np.diff(z[p].astype(float)))/(10*km(p[:-1],p[1:])) if medium=='land' else np.array([])
 d=abs(np.diff(D[p].astype(float)))/(10*km(p[:-1],p[1:])) if medium=='land' else np.array([])
 m=L if medium=='land' else O
 q={'route_id':id,'medium':medium,'cells':len(p),'distance_km':round(float(km(p[:-1],p[1:]).sum()),6),'media_violations':int((~m[p]).sum()),'max_grade_pct':float(g.max(initial=0)) if medium=='land' else None,'edges_over_2p5_3_6_12':[int((g>th).sum()) for th in [2.5,3,6,12]] if medium=='land' else None,'new_over_6_12_edges':[int(((g>th)&(d<=th)).sum()) for th in [6,12]] if medium=='land' else None}
 network.append(q)
 for a,hid,side in [(p,u,'from'),(p[::-1],v,'to')]:
  if hid is not None and len(a)>1:
   cell=int(a[0]);first=int(a[1]);arrival[hid].append({'id':id,'side':side,'first_edge_cell':cell,'neighbor_cell':first,'medium':medium,'first_grade_pct':grade(cell,first) if medium=='land' else None,'first_media_violation':not bool(m[cell] and m[first])})
for e in read(src/'road-corridors.json'):
 p=expand(e['path_turn_cells']);assert len(p)==e['cell_count'] and p[0]==terms[e['from_hub']]['cell'] and p[-1]==terms[e['to_hub']]['cell'];pathstat(e['id'],p,'land',e['from_hub'],e['to_hub'])
for e in read(src/'sea-corridors.json'):
 p=expand(e['path_turn_cells']);assert len(p)==e['cell_count'] and p[0]==terms[e['from_hub']]['port_ocean_cell'] and p[-1]==terms[e['to_hub']]['port_ocean_cell'];pathstat(e['id'],p,'sea')
 for i,a in enumerate(e['port_access_paths']):
  hd=e['from_hub'] if i==0 else e['to_hub'];p=expand(a);c=terms[hd]['cell']
  if p[0]!=c:
   assert p[-1]==c;p=p[::-1]
  pathstat(e['id']+'-access'+str(i),p,'land',hd)
for e in terms.values():
 for k in ['road_connector_turn_cells','airport_connector_turn_cells']:
  if e.get(k):
   p=expand(e[k]);c=e['cell']
   if p[0]!=c:
    assert p[-1]==c;p=p[::-1]
   pathstat(e['hub_id']+'-'+k,p,'land',e['hub_id'])
for e in read(src/'routes.json')['candidate_routes']:
 for k,v in e['land_candidates'].items():
  if v:pathstat('W107-'+e['hub_id']+'-'+k,v['cells'],'land',e['hub_id'],v['target'])
 if e['sea_feeder']:
  for k in ['source_land','sea','target_land']:pathstat('W107-'+e['hub_id']+'-'+k,e['sea_feeder'][k]['cells'],'sea' if k=='sea' else 'land',e['hub_id'] if k=='source_land' else None)
for e in read(pathlib.Path('w119-transport/inputs/routes-all22.json'))['candidate_routes']:
 for k in ['old_port_reroute','same_owner_shore_replacement','best_shortlisted_shore_replacement','direct_land_candidate']:
  v=e[k]
  if not v:continue
  if k=='direct_land_candidate':pathstat('W108-'+e['route_id']+'-'+k,v['cells'],'land',e['from_hub'],e['to_hub'])
  else:
   pathstat('W108-'+e['route_id']+'-'+k+'-from_access',v['from_access']['cells'],'land',e['from_hub'])
   pathstat('W108-'+e['route_id']+'-'+k+'-sea',v['sea']['cells'],'sea')
   pathstat('W108-'+e['route_id']+'-'+k+'-to_access',v['to_access']['cells'],'land',None,e['to_hub'])
assert len(network)==1828
results=[]
def n4(c):
 r,x=divmod(c,W);return [rr*W+xx%W for rr,xx in [(r-1,x),(r+1,x),(r,x-1),(r,x+1)] if 0<=rr<H]
for h in hubs:
 cid=h['cell_id'];hid=h['hub_id'];assert L[cid];r,c=divmod(cid,W);neigh=[i for i in n4(cid) if L[i]];own=T[cid];ownnei=[i for i in neigh if T[i]==own]
 exits=[{'neighbor_cell':i,'height_m':int(z[i]),'same_owner':bool(T[i]==own),'grade_pct':grade(cid,i),'D_grade_pct':grade(cid,i,D)} for i in neigh]
 records=arrival[hid];rec={'hub_id':hid,'country_id':h['country_id'],'cell_id':cid,'height_m':int(z[cid]),'D_height_m':int(D[cid]),'land_neighbor_count':len(neigh),'same_owner_land_neighbor_count':len(ownnei),'land_exits':exits,'old_and_candidate_first_edges':records,
      'any_land_6_12_counts':[sum(grade(cid,i)<=k for i in neigh) for k in [6,12]],
      'same_owner_land_6_12_counts':[sum(grade(cid,i)<=k for i in ownnei) for k in [6,12]],
      'old_candidate_land_first_edge_6_12_pass':[sum(a['first_grade_pct']<=k for a in records if a['first_grade_pct'] is not None) for k in [6,12]],
      'old_candidate_land_first_edge_total':sum(a['first_grade_pct'] is not None for a in records),
      'coast_context':h.get('coast_context'),'water_context':h.get('water_context')}
 for radius in [2,3]:
  cells=np.array([rr*W+cc%W for rr in range(max(0,r-radius),min(H,r+radius+1)) for cc in range(c-radius,c+radius+1)]);a=cells[L[cells]];mask=set(map(int,a));u=np.array([i for i in a for j in n4(i) if j in mask and j>i]);v=np.array([j for i in a for j in n4(i) if j in mask and j>i])
  gg=np.abs(z[u].astype(float)-z[v])/(10*km(u,v)) if len(u) else np.array([])
  rec[f'land_local_{radius*2+1}x{radius*2+1}']={'land_cells':len(a),'relief_m':int(np.ptp(z[a].astype(np.int32))),'D_relief_m':int(np.ptp(D[a].astype(np.int32))),'center_minus_neighbor_median_m':float(z[cid]-np.median(z[a[a!=cid]])) if len(a)>1 else None,'internal_land_edge_p95_grade_pct':float(np.percentile(gg,95)) if len(gg) else None,'internal_land_edges_over6_12':[int((gg>k).sum()) for k in [6,12]]}
 rec['screening_class']=('no_adjacent_land' if not neigh else 'no_same_owner_land_exit' if not ownnei else 'same_owner_6pct_exit' if rec['same_owner_land_6_12_counts'][0] else 'same_owner_12pct_only' if rec['same_owner_land_6_12_counts'][1] else 'same_owner_all_exits_over12pct')
 # Independent any-land classification avoids treating cross-border geometric paths as established domestic.
 rec['any_land_geometry_class']=('no_adjacent_land' if not neigh else 'atleast_one_6pct' if rec['any_land_6_12_counts'][0] else 'atleast_one_12pct_only' if rec['any_land_6_12_counts'][1] else 'all_land_exits_over12')
 rec['D_same_owner_exit6_12_counts']=[sum(e['D_grade_pct']<=k and e['same_owner'] for e in exits) for k in [6,12]]
 rec['D_any_land_exit6_12_counts']=[sum(e['D_grade_pct']<=k for e in exits) for k in [6,12]]
 rec['min_H_delta_one_same_owner_neighbor']={}
 for th in [6,12]:
  if ownnei:
   candidates=[(abs(d),d,i) for i in ownnei for d in [float(np.clip(int(z[cid]),int(z[i])-10*th*km(cid,i),int(z[i])+10*th*km(cid,i))-int(z[cid]))]]
   _,d,i=min(candidates);rec['min_H_delta_one_same_owner_neighbor'][str(th)]={'delta_m':d,'neighbor_cell':i,'hypothetical_hub_height_m':float(z[cid]+d)}
  else:rec['min_H_delta_one_same_owner_neighbor'][str(th)]=None
 results.append(rec)
from collections import Counter
rail=read(pathlib.Path('w119-transport/inputs/rail-corridor-candidates.json'));air=read(pathlib.Path('w119-transport/inputs/air-link-candidates.json'));nmap={r['route_id']:r for r in network}
assert len(rail)==383 and len(air)==240
for e in rail:
 r=nmap[e['road_corridor_reference']];assert r['medium']=='land'
airports=[];ports=[]
for hid,t in terms.items():
 assert t['cell']==next(h['cell_id'] for h in hubs if h['hub_id']==hid)
 if 'port_land_cell' in t:
  la,oc=t['port_land_cell'],t['port_ocean_cell'];ports.append({'hub_id':hid,'land_cell':la,'ocean_cell':oc,'land_valid':bool(L[la]),'ocean_valid':bool(O[oc])})
 if 'airport_cell' in t:
  c=t['airport_cell'];rr,cc=divmod(c,W);cells=np.array([i*W+j%W for i in range(max(0,rr-1),min(H,rr+2)) for j in range(cc-1,cc+2)]);local=cells[L[cells]];r={'hub_id':hid,'airport_cell':c,'land_valid':bool(L[c]),'height_m':int(z[c]),'D_height_m':int(D[c]),'3x3_land_count':len(local),'3x3_land_relief_m':int(np.ptp(z[local].astype(np.int32))),'D_3x3_land_relief_m':int(np.ptp(D[local].astype(np.int32))),'selected_air_terminal':bool(t['selected_air_terminal'])};airports.append(r)
for e in air:
 assert e['from_airport_cell']==terms[e['from_hub']]['airport_cell'] and e['to_airport_cell']==terms[e['to_hub']]['airport_cell'] and L[e['from_airport_cell']] and L[e['to_airport_cell']]
facility={'road_endpoint_ID_matches':510,'old_sea_endpoint_port_cell_matches':163,'rail_reference_count':383,'rail_reference_max_grade_le2p5_count':sum(nmap[e['road_corridor_reference']]['max_grade_pct']<=2.5 for e in rail),'air_links_endpoint_matches_existing_land_cells':len(air),'old_port_candidates':len(ports),'old_port_ocean_no_longer_ocean':sum(not r['ocean_valid'] for r in ports),'old_airports':len(airports),'old_airports_selected':sum(r['selected_air_terminal'] for r in airports),'old_airports_3x3_relief_gt150m':sum(r['3x3_land_relief_m']>150 for r in airports),'selected_airports_3x3_relief_gt150m':sum(r['selected_air_terminal'] and r['3x3_land_relief_m']>150 for r in airports),'limits':'Old point/cell geography; 150m coarse context and 2.5% rail reference only, not facilities.'}
summary={'source_height_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'source_commit':'8477b4bd623e8efe61834fb947301ec873b589c6','hubs':397,'hubs_height_changes_from_D':sum(r['height_m']!=r['D_height_m'] for r in results),'screening_classes':dict(Counter(r['screening_class'] for r in results)),'any_land_geometry_classes':dict(Counter(r['any_land_geometry_class'] for r in results)),'old_candidate_hubs_first_edge_6pct_all_pass':sum(r['old_candidate_land_first_edge_total'] and r['old_candidate_land_first_edge_total']==r['old_candidate_land_first_edge_6_12_pass'][0] for r in results),'old_candidate_hubs_first_edge_12pct_all_pass':sum(r['old_candidate_land_first_edge_total'] and r['old_candidate_land_first_edge_total']==r['old_candidate_land_first_edge_6_12_pass'][1] for r in results),'old_candidate_hubs_first_edge_any_over6pct':sum(r['old_candidate_land_first_edge_total']>r['old_candidate_land_first_edge_6_12_pass'][0] for r in results),'old_candidate_hubs_first_edge_any_over12pct':sum(r['old_candidate_land_first_edge_total']>r['old_candidate_land_first_edge_6_12_pass'][1] for r in results),'route_segments':len(network),'media_violations':sum(r['media_violations'] for r in network),'all_land_edges_over_2p5_3_6_12':[sum(r['edges_over_2p5_3_6_12'][i] for r in network if r['medium']=='land') for i in range(4)],'hubs_with_no_same_owner6_exit_and_land_neighbor':[r['hub_id'] for r in results if r['screening_class'] in ('same_owner_12pct_only','same_owner_all_exits_over12pct')],'all_land_exits_over12':[r['hub_id'] for r in results if r['any_land_geometry_class']=='all_land_exits_over12'],'physical_no_adjacent_land':[r['hub_id'] for r in results if not r['land_neighbor_count']],'facility_checks':facility,'scope':'Candidate land-media and native slope, not real roads. No land neighbor may be legitimate island. Same-owner scope not proof of legal border.'}
(op/'hub-audit.json').write_text(json.dumps({'summary':summary,'hubs':results,'route_records':network,'old_airports':airports,'old_port_candidates':ports},ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False,indent=2))
