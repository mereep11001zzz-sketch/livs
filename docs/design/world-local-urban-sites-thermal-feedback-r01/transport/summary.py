import pathlib,sys,json,numpy as np,hashlib
from collections import defaultdict
s=pathlib.Path(sys.argv[1]);o=pathlib.Path(sys.argv[2]);sitepath=pathlib.Path(sys.argv[3]);pp=pathlib.Path(sys.argv[4])
def read(p):return json.load(open(p))
hubs={h['hub_id']:h for h in read(s/'hubs.json')};terms={h['hub_id']:h for h in read(s/'transport-terminals.json')};roads=read(s/'road-corridors.json');sea=read(s/'sea-corridors.json');air=read(s/'air-link-candidates.json');rail=read(s/'rail-corridor-candidates.json');w=read(s/'routes-all22.json');R=read(s/'routes.json');sites=read(sitepath);assert len(sites)==50 and len({h['hub_id'] for h in sites})==50
p=np.load(pp);U=np.load(s/'catchment-maps.npz')['new_hub_index'].ravel();T=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();q=np.load(s/'combined-land-topology.npz');L=q['landmask'].ravel();O=q['largest_ocean_4near'].ravel()
def expand(turn):
 a=[int(turn[0])]
 for x,y in zip(turn,turn[1:]):
  r,c=divmod(x,3000);rr,cc=divmod(y,3000)
  if c==cc:
   st=3000 if y>x else -3000;a.extend(range(x+st,y+st,st))
  else:
   d=(cc-c+1500)%3000-1500;st=1 if d>0 else -1;a.extend(r*3000+(c+i*st)%3000 for i in range(1,abs(d)+1))
 return a
assert all(U[x['site_cell_id']]==hubs[x['hub_id']]['map_index'] and T[x['site_cell_id']]==T[hubs[x['hub_id']]['cell_id']] and p['urban_population'].ravel()[x['site_cell_id']]>0 for x in sites)
bad={r['route_id'] for r in w['candidate_routes']};badcheck=[];visits=0
for e in roads:
 a=expand(e['path_turn_cells']);assert a[0]==hubs[e['from_hub']]['cell_id'] and a[-1]==hubs[e['to_hub']]['cell_id'] and L[a].all();visits+=len(a)
for e in sea:
 a=expand(e['path_turn_cells']);assert a[0]==terms[e['from_hub']]['port_ocean_cell'] and a[-1]==terms[e['to_hub']]['port_ocean_cell'];invalid=int((~O[a]).sum());visits+=len(a)
 if invalid:badcheck.append({'route_id':e['id'],'old_sea_invalid_cell_visits':invalid})
assert {x['route_id'] for x in badcheck}==bad and sum(x['old_sea_invalid_cell_visits'] for x in badcheck)==1308
for e in rail:assert e['road_corridor_reference'] in {x['id'] for x in roads}
for e in air:assert e['from_airport_cell']==terms[e['from_hub']]['airport_cell'] and e['to_airport_cell']==terms[e['to_hub']]['airport_cell'] and L[[e['from_airport_cell'],e['to_airport_cell']]].all()
def graph(edges,nodes):
 a=defaultdict(set)
 for u,v in edges:a[u].add(v);a[v].add(u)
 done=set();res=[]
 for x in nodes:
  if x in done:continue
  p=[x];done.add(x)
  for v in p:
   for u in a[v]:
    if u not in done:done.add(u);p.append(u)
  res.append(len(p))
 return sorted(res,reverse=True)
def edge(e):return e['from_hub'],e['to_hub']
edges=[edge(x) for x in roads]+[edge(x) for x in sea if x['id'] not in bad]+[edge(x) for x in w['candidate_routes'] if x['best_shortlisted_shore_replacement'] or x['direct_land_candidate']]
priority=[(x['hub_id'],x['land_candidates']['any_border']['target']) for x in R['candidate_routes']]
graph0=graph(edges,terms);graph1=graph(edges+priority,hubs);assert graph0==[356] and graph1==[357]+[1]*40
modes={}
for k in ['K5','Hstrict']:
 for v in ['fixed','local']:
  a=read(o/f'{k}-{v}-facilities.json');b=read(o/f'{k}-{v}-rail-connectors.json');f=o/f'{k}-{v}-invalid-port-feeders.json'
  if not f.exists() and k=='Hstrict' and v=='fixed':f=o/'Hstrict-invalid-port-feeders.json'
  c=read(f);assert len(a['rows'])==397 and {r['hub_id'] for r in a['rows']}==set(hubs)
  assert all(r['historic_cell_id']==hubs[r['hub_id']]['cell_id'] and r['urban_catchment_population_unchanged']==hubs[r['hub_id']]['land_connected_catchment_urban'] for r in a['rows'])
  modes[f'{k}-{v}']={**a['summary'],'rail_connectors':{k:x for k,x in b.items() if k not in ('rows','scope')},'invalid_port_feeders':{k:x for k,x in c.items() if k not in ('rows','status')}}
a=read(o/'Hstrict-target10-facilities.json');b=read(o/'Hstrict-target10-rail-connectors.json');c=read(o/'Hstrict-target10-invalid-port-feeders.json')
assert len(a['rows'])==397 and sum(r['service_site_candidate_cell']!=r['historic_cell_id'] for r in a['rows'])==10
assert all(r['historic_cell_id']==hubs[r['hub_id']]['cell_id'] and r['urban_catchment_population_unchanged']==hubs[r['hub_id']]['land_connected_catchment_urban'] for r in a['rows'])
modes['Hstrict-target10']={**a['summary'],'rail_connectors':{k:x for k,x in b.items() if k not in ('rows','scope')},'invalid_port_feeders':{k:x for k,x in c.items() if k not in ('rows','status')}}
pilot={}
for k in ['K5','Hstrict','Hstrict-target10']:
 j=read(o/f'{k}-site-pilots.json')
 pilot[k]=[{'road_id':r['old_route_id'],'historic_endpoints':r['historic_endpoints'],'service_endpoints':r['candidate_service_endpoints'],'historic_path_6_12':[r['candidates']['historic'][str(th)] is not None for th in [6,12]],'service_path_6_12':[r['candidates']['local_service'][str(th)] is not None for th in [6,12]],'full_historic_link_6_12':[r['candidate_service_path_connects_historic_graph_6pct'],r['candidate_service_path_connects_historic_graph_12pct']]} for r in j['rows']]
summary={'historic_identity_city_count':397,'old_urban_assigned_catchment_total':sum(x['land_connected_catchment_urban'] for x in hubs.values()),'urban_total':int(p['urban_population'].sum()),'rural_total':int(p['rural_population'].sum()),'site_count':len(sites),'all_site_same_owner_and_assigned_urban_index_positive_population':True,'population_input_sha256':hashlib.sha256(pp.read_bytes()).hexdigest(),'candidate_mapping_sha256':hashlib.sha256(sitepath.read_bytes()).hexdigest(),'network_fixed':{'road_count':len(roads),'sea_count':len(sea),'rail_reference_count':len(rail),'air_count':len(air),'old_road_and_sea_cell_visits':visits,'old_bad_sea':badcheck,'old356_road_sea_candidate_components':graph0,'all397_with_W107_candidate_components':graph1},'comparisons':modes,'pilot_summary':pilot}
(o/'comparison-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
