"""Grade-screened native candidate network; service nodes not substituted for historic ID.
python network.py W121_INPUTS W121_OUTPUT HEIGHT_BIN W122_ACCESS_RECORDS OUT
"""
from pathlib import Path
import json,sys,numpy as np,hashlib
from collections import defaultdict
s=Path(sys.argv[1]);w=Path(sys.argv[2]);zf=Path(sys.argv[3]);access=Path(sys.argv[4]);out=Path(sys.argv[5]);z=np.fromfile(zf,'<i2')
p=np.load(s/'combined-land-topology.npz');L=p['landmask'].ravel();O=p['largest_ocean_4near'].ravel();h={x['hub_id']:x for x in json.load(open(s/'hubs.json'))}
def read(p):return json.load(open(p))
def km(a,b):
 a=np.asarray(a);b=np.asarray(b);r,c=np.divmod(a,3000);rr,cc=np.divmod(b,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
def exp(turn):
 p=[int(turn[0])]
 for a,b in zip(turn,turn[1:]):
  r,c=divmod(a,3000);rr,cc=divmod(b,3000)
  if c==cc:
   st=3000 if b>a else -3000;p.extend(range(a+st,b+st,st))
  elif r==rr:
   d=(cc-c+1500)%3000-1500;st=1 if d>0 else -1;p.extend(r*3000+(c+i*st)%3000 for i in range(1,abs(d)+1))
  else:raise ValueError((a,b))
 return p
def info(p,mode):
 p=np.array(p,dtype=int);rr,cc=np.divmod(p,3000);assert np.all(abs(np.diff(rr))+np.minimum(abs(np.diff(cc)),3000-abs(np.diff(cc)))==1)
 med=L if mode=='land' else O;d=km(p[:-1],p[1:]);g=abs(np.diff(z[p].astype(float)))/(10*d) if mode=='land' else np.array([])
 return {'path_cells':p.tolist(),'media_valid':bool(med[p].all()),'distance_km':float(d.sum()),'max_grade_pct':float(g.max(initial=0)) if mode=='land' else None}
def edge(id,u,v,parts,kind):
 return {'id':id,'from':u,'to':v,'kind':kind,'parts':[{'medium':m,**info(p,m)} for p,m in parts]}
def screen(e,limit):
 return all(p['media_valid'] and (p['medium']=='sea' or p['max_grade_pct']<=limit+1e-9) for p in e['parts'])
roads=read(s/'road-corridors.json');seas=read(s/'sea-corridors.json');railrefs=read(s/'rail-corridor-candidates.json');w108=read(s/'routes-all22.json')
oldroad={e['id']:exp(e['path_turn_cells']) for e in roads};base_road=[];base_sea=[];base_rail=[]
for e in roads:base_road.append(edge(e['id'],e['from_hub'],e['to_hub'],[(oldroad[e['id']],'land')],'old_road_reference'))
for e in seas:base_sea.append(edge(e['id'],e['from_hub'],e['to_hub'],[(exp(e['path_turn_cells']),'sea')]+[(exp(a),'land') for a in e['port_access_paths']],'old_sea_reference'))
for e in railrefs:base_rail.append(edge(e['id'],e['from_hub'],e['to_hub'],[(oldroad[e['road_corridor_reference']],'land')],'old_rail_candidate_reference'))
for e in w108['candidate_routes']:
 a=e['direct_land_candidate'];q=e['best_shortlisted_shore_replacement']
 if a:base_road.append(edge('W108-'+e['route_id']+'-land',e['from_hub'],e['to_hub'],[(a['cells'],'land')],'prior_land_alternative'))
 if q:base_sea.append(edge('W108-'+e['route_id']+'-sea',e['from_hub'],e['to_hub'],[(q['from_access']['cells'],'land'),(q['sea']['cells'],'sea'),(q['to_access']['cells'],'land')],'prior_sea_alternative'))
for e in read(s/'routes.json')['candidate_routes']:
 a=e['land_candidates']['any_border'];base_road.append(edge('W107-'+e['hub_id']+'-land',e['hub_id'],a['target'],[(a['cells'],'land')],'prior_land_alternative'))
 if e['sea_feeder']:
  q=e['sea_feeder'];base_sea.append(edge('W107-'+e['hub_id']+'-sea',e['hub_id'],q['target'],[(q['source_land']['cells'],'land'),(q['sea']['cells'],'sea'),(q['target_land']['cells'],'land')],'prior_local_sea_alternative'))
# All candidate edges retained, regardless grade diagnostic. Only graph filter changes.
def groups(nodes,edges):
 a=defaultdict(set)
 for e in edges:u,v=e['from'],e['to'];a[u].add(v);a[v].add(u)
 seen=set();c=[]
 for x in nodes:
  if x in seen:continue
  q=[x];seen.add(x)
  for u in q:
   for v in a[u]:
    if v not in seen:seen.add(v);q.append(v)
  c.append(q)
 return sorted(c,key=lambda x:-len(x))
accessrows={a['hub_id']:a for a in read(access)};assert set(accessrows)==set(h)
result={};alladded={}
for sc,source in [('historic','fixed'),('multi50','local'),('target10multi','target10')]:
 nodes=list(h);added=[];service_selected=[]
 for hid,a in accessrows.items():
  selected=(source=='local' and a['has_candidate_service_site']) or (source=='target10' and a['target10_site'])
  if not selected:continue
  sn=hid+':LOCAL';nodes.append(sn);service_selected.append(hid)
  for th in [2.5,6,12]:
   p=a['historic_to_site'][str(th)]
   if p:added.append(edge('W122-local-'+hid+'-'+str(th),hid,sn,[(p['path_cells'],'land')],'local_historic_service_link'))
 # Old path alternate pilot endpoints physically identified, no substitutions in historical network.
 # Fixed mode uses same geometric old-center reroutes from W121 site-pilot files.
 tf=w/('Hstrict-site-pilots.json' if source!='target10' else 'Hstrict-target10-site-pilots.json')
 if 'K5' in zf.name:tf=w/'K5-site-pilots.json' # K5 target10 isn't supplied; omit alternate site pilots that mismatch selected sites.
 for r in read(tf)['rows']:
  for typ in ['historic','local_service']:
   if typ=='local_service' and source=='fixed':continue
   u,v=next((x['from_hub'],x['to_hub']) for x in roads if x['id']==r['old_route_id'])
   coordinates=r['historic_endpoints'] if typ=='historic' else r['candidate_service_endpoints']
   if typ=='local_service':
    if coordinates[0]!=h[u]['cell_id']:
     if u not in service_selected:continue
     u=u+':LOCAL'
    if coordinates[1]!=h[v]['cell_id']:
     if v not in service_selected:continue
     v=v+':LOCAL'
   for th in ['6','12']:
    a=r['candidates'][typ][th]
    if a:added.append(edge('W121-'+r['old_route_id']+'-'+typ+'-'+th,u,v,[(a['path_cells'],'land')],'pilot_actual_candidate'))
 # service station current geometry; station-to-old reference connector with actual terrain, but existing line remainder checked separately.
 # Keep rail connectors as mixed mode candidates (local road access plus rail geometry, no station operation assumption)
 if 'K5' in zf.name:
  pre='K5-fixed' if source=='fixed' else 'K5-local'
 else:pre='Hstrict-'+source
 rf=read(w/(pre+'-rail-connectors.json'));fac={r['hub_id']:r for r in read(w/(pre+'-facilities.json'))['rows']}
 reference={e['id']:e for e in railrefs}
 for r in rf['rows']:
  hid=r['hub_id'];c=r['candidate_local_rail_connector']
  if not c:continue
  if source=='fixed':continue
  if hid not in service_selected:continue
  station=fac[hid]['rail_station']['local_alternatives']['40km_6pct'];assert station['cell_id']==r['candidate_station_cell']
  ref=reference[c['reference_rail_id']];old=oldroad[ref['road_corridor_reference']];i=old.index(c['reference_rail_cell'])
  for side,path in [(ref['from_hub'],old[:i+1][::-1]),(ref['to_hub'],old[i:])]:
   a=edge('W122-local-rail-'+hid+'-'+side,hid+':LOCAL',side,[(station['access']['path_cells'],'land'),(c['path_cells'],'land'),(path,'land')],'local_road_plus_rail_reference')
   # access6, rail2.5 separately. A single all-edge 2.5 filter would conflate road and rail.
   a['mixed_rail_pass']=screen({'parts':[a['parts'][0]]},6) and screen({'parts':a['parts'][1:]},2.5)
   added.append(a)
 alladded[sc]=added
 q={'node_count':len(nodes),'service_nodes':len(service_selected),'grade_graphs':{}}
 for th in [6,12]:
  ground=[e for e in base_road+added if e['kind']!='local_road_plus_rail_reference' and screen(e,th)]
  sea=[e for e in base_sea if screen(e,th)]
  for mode,edges in [('road',ground),('road_and_sea_geometry',ground+sea)]:
   comps=groups(nodes,edges);membership={x:i for i,c in enumerate(comps) for x in c};results={'candidate_edge_records':len(edges),'component_sizes':list(map(len,comps)),'historic_nodes_in_largest_component':sum(x in h for x in comps[0]),'service_nodes_in_largest_component':sum(x.endswith(':LOCAL') for x in comps[0]),'service_nodes_reconnected_to_paired_historic_id_via_any_candidate_path_count':sum(membership[x]==membership[x+':LOCAL'] for x in service_selected),'service_nodes_separate_from_paired_historic_id':[x for x in service_selected if membership[x]!=membership[x+':LOCAL']]}
   q['grade_graphs'][f'{mode}_{th}pct']=results
 rt=[e for e in base_rail if screen(e,2.5)];mixed=[e for e in added if e.get('mixed_rail_pass')]
 comps=groups(nodes,rt+mixed);mem={x:i for i,c in enumerate(comps) for x in c}
 q['rail_reference_geometry']={'old_rail_reference_count':len(base_rail),'old_whole_reference_grade2p5_count':len(rt),'new_service_station_connector_to_historic_endpoint_count':len(mixed),'service_nodes_with_candidate_road_plus_rail_reference':len({e['from'] for e in mixed}),'component_sizes':list(map(len,comps)),'paired_historic_connected_via_reference_geometry':sum(mem[x]==mem[x+':LOCAL'] for x in service_selected)}
 # Standalone local walk link only. No walkability or exact time from coarse terrain.
 q['local_walk5km_grade12_candidate_count']=sum(accessrows[x]['historic_to_site']['12'] is not None and accessrows[x]['historic_to_site']['12']['distance_km']<=5 for x in service_selected)
 result[sc]=q
summary={'height_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'source_commit': '6f4ca5f0856b9aecc6c367f8e7c54584ddeea9a0','historic_nodes_preserved':397,'old_road_count':len(roads),'old_rail_reference_count':len(railrefs),'old_sea_count':len(seas),'scenarios':result,'scope':'Grade-screened native candidate path graph only. Service nodes are distinct; no network change persisted. Sea candidate means connected ocean plus grade-screened land approach, not seaworthiness. Rail is old candidate reference terrain with local hypothetical connection. No actual modes, timetables, rights, construction, capacity, safe operation. Repeated candidate edges are path alternatives.'}
out.write_text(json.dumps({'summary':summary,'base_road_candidate_edges':base_road,'base_sea_candidate_edges':base_sea,'base_rail_candidate_edges':base_rail,'added_local_and_pilot_candidates':alladded},ensure_ascii=False,separators=(',',':')))
print(json.dumps(summary,indent=2))
