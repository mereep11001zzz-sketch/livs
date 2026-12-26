"""Native candidate station to existing reference corridor, not actual track; 2.5% comparison."""
import pathlib,sys,json,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
s=pathlib.Path(sys.argv[1]);f=pathlib.Path(sys.argv[2]);z=np.fromfile(sys.argv[3],'<i2');out=pathlib.Path(sys.argv[4])
L=np.load(s/'combined-land-topology.npz')['landmask'].ravel();T=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();U=np.load(s/'catchment-maps.npz')['new_hub_index'].ravel();hubs={x['hub_id']:x for x in json.load(open(s/'hubs.json'))}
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
road={e['id']:exp(e['path_turn_cells']) for e in json.load(open(s/'road-corridors.json'))};refs={};from collections import defaultdict
refs=defaultdict(dict)
for e in json.load(open(s/'rail-corridor-candidates.json')):
 p=road[e['road_corridor_reference']]
 for h in (e['from_hub'],e['to_hub']):
  for c in p:refs[h].setdefault(c,e['id'])
result=[]
for r in json.load(open(f))['rows']:
 f0=r.get('rail_station')
 if not f0:continue
 h=r['hub_id'];a=f0['local_alternatives']['40km_6pct'];q={'hub_id':h,'old_city_anchor_cell':r['historic_cell_id'],'candidate_station_cell':None if not a else a['cell_id'],'candidate_local_rail_connector':None}
 if a:
  start=a['cell_id'];old=r['historic_cell_id'];rr,cc=divmod(old,3000);r0=max(0,rr-30);r1=min(1500,rr+31);pole=max(abs(np.arcsin(1-2*(r0+.5)/1500)),abs(np.arcsin(1-2*(r1-.5)/1500)));half=min(1499,int(np.ceil(40/(2.618*np.cos(pole))))+4);cols=np.arange(cc-half,cc+half+1)%3000;H=r1-r0;W=len(cols);glob=(np.arange(r0,r1)[:,None]*3000+cols[None,:]).ravel();ids=np.arange(H*W).reshape(H,W)
  m=(L[glob]&(T[glob]==T[old])&((U[glob]==0)|(U[glob]==hubs[h]['map_index']))&(km(old,glob)<=40+1e-9)).reshape(H,W)
  lookup={int(x):i for i,x in enumerate(glob)};ss=lookup[start];assert m.ravel()[ss];ts=[(c,lookup[c],id) for c,id in refs[h].items() if c in lookup and m.ravel()[lookup[c]]]
  if ts:
   k1=m[:,:-1]&m[:,1:];k2=m[:-1,:]&m[1:,:];u=np.r_[ids[:,:-1][k1],ids[:-1,:][k2]];v=np.r_[ids[:,1:][k1],ids[1:,:][k2]];g1,g2=glob[u],glob[v];d=km(g1,g2);g=abs(z[g1].astype(float)-z[g2])/(10*d);sel=g<=2.5;u,v,d=u[sel],v[sel],d[sel]
   mat=coo_matrix((np.r_[d,d],(np.r_[u,v],np.r_[v,u])),shape=(len(glob),len(glob))).tocsr();dd,pp=dijkstra(mat,indices=ss,return_predecessors=True);can=[(float(dd[v]),c,v,id) for c,v,id in ts if np.isfinite(dd[v])]
   if can:
    d,c,t,id=min(can);path=[t]
    while path[-1]!=ss:path.append(int(pp[path[-1]]));assert path[-1]>=0
    path=glob[path[::-1]];dist=km(path[:-1],path[1:]);g=abs(np.diff(z[path].astype(float)))/(10*dist)
    assert path[0]==start and path[-1]==c and L[path].all() and g.max(initial=0)<=2.5+1e-10
    q['candidate_local_rail_connector']={'reference_rail_id':id,'reference_rail_cell':int(c),'path_cells':path.tolist(),'distance_km':float(dist.sum()),'maximum_coarse_grade_pct':float(g.max(initial=0)),'native_already_on_reference_corridor':start==c}
 result.append(q)
out.write_text(json.dumps({'scope':'Candidate station site and existing old rail reference corridor geometry only. Track itself or corridor may not be valid, and no rail operations, construction or right established.','old_rail_endpoint_count':len(result),'local_station_40km6_count':sum(r['candidate_station_cell'] is not None for r in result),'candidate_2p5_connector_count':sum(r['candidate_local_rail_connector'] is not None for r in result),'station_already_on_reference_count':sum(r['candidate_local_rail_connector'] is not None and r['candidate_local_rail_connector']['native_already_on_reference_corridor'] for r in result),'rows':result},ensure_ascii=False,indent=2))
