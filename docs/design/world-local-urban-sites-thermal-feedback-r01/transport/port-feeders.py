"""Actual marine-grid candidate access from locally relocated shore to retained selected port; no real navigation."""
import sys,pathlib,json,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
s=pathlib.Path(sys.argv[1]);facility=pathlib.Path(sys.argv[2]);z=np.fromfile(sys.argv[3],'<i2');out=pathlib.Path(sys.argv[4])
p=np.load(s/'combined-land-topology.npz');O=p['largest_ocean_4near'].ravel();L=p['landmask'].ravel();assert (z[O]<0).all()
rows=json.load(open(facility))['rows'];master={r['hub_id']:r for r in rows}
sea=json.load(open(s/'sea-corridors.json'));bad={r['route_id'] for r in json.load(open(s/'routes-all22.json'))['candidate_routes']};valid=[q for q in sea if q['id'] not in bad];active={q[k] for q in valid for k in ['from_hub','to_hub']}
def km(a,b):
 a=np.asarray(a);b=np.asarray(b);r,c=np.divmod(a,3000);rr,cc=np.divmod(b,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
eligible={h:r['port'] for h,r in master.items() if h in active and 'port'in r and r['port']['old_portal_media_valid'] and r['port']['old_site_access']['6'] is not None}
result=[]
for r in rows:
 f=r.get('port')
 if not f or f['old_portal_media_valid']:continue
 a=f['local_alternatives']['40km_6pct'];q={'hub_id':r['hub_id'],'old_invalid_portal':[f['old_site_cell'],f['old_ocean_cell']],'local_40km6_access_candidate':a,'candidate_feeder':None}
 if a:
  start=a['ocean_portal_candidates'][0]['ocean_cell'];r0,c0=divmod(start,3000)
  for hw in [180,350]:
   rr0=max(0,r0-hw);rr1=min(1500,r0+hw+1);cols=np.arange(c0-hw,c0+hw+1)%3000;H=rr1-rr0;W=len(cols);glob=(np.arange(rr0,rr1)[:,None]*3000+cols[None,:]).ravel();ids=np.arange(H*W).reshape(H,W);m=O[glob].reshape(H,W);lookup={int(x):i for i,x in enumerate(glob)}
   t=[(h,p['old_ocean_cell'],lookup[p['old_ocean_cell']]) for h,p in eligible.items() if p['old_ocean_cell'] in lookup and h!=r['hub_id']]
   if not t:continue
   k1=m[:,:-1]&m[:,1:];k2=m[:-1,:]&m[1:,:];u=np.r_[ids[:,:-1][k1],ids[:-1,:][k2]];v=np.r_[ids[:,1:][k1],ids[1:,:][k2]];d=km(glob[u],glob[v]);mat=coo_matrix((np.r_[d,d],(np.r_[u,v],np.r_[v,u])),shape=(len(glob),len(glob))).tocsr()
   ss=lookup[start];dd,pp=dijkstra(mat,indices=ss,return_predecessors=True);candidates=[(float(dd[v]),hub,cell,v) for hub,cell,v in t if np.isfinite(dd[v]) and dd[v]>0]
   if not candidates:continue
   d,hub,cell,v=min(candidates);path=[v]
   while path[-1]!=ss:path.append(int(pp[path[-1]]));assert path[-1]>=0
   path=glob[path[::-1]];assert path[0]==start and path[-1]==cell and O[path].all()
   rr,cc=np.divmod(path,3000);assert np.all(abs(np.diff(rr))+np.minimum(abs(np.diff(cc)),3000-abs(np.diff(cc)))==1)
   q['candidate_feeder']={'target_old_connected_port_hub':hub,'target_access_path':eligible[hub]['old_site_access']['6'],'start_ocean_cell':start,'target_ocean_cell':cell,'sea_path_cells':path.tolist(),'sea_distance_km':float(km(path[:-1],path[1:]).sum()),'coarse_depth_range_m':[int(-z[path].max()),int(-z[path].min())],'crop_halfwidth_cells':hw,'only_candidate_graph_connection':True}
   break
 result.append(q);print(q['hub_id'],bool(a),None if not q['candidate_feeder'] else (q['candidate_feeder']['target_old_connected_port_hub'],round(q['candidate_feeder']['sea_distance_km'],2)),flush=True)
out.write_text(json.dumps({'status':'candidate geometry not navigation, no real facilities, legal rights, depth adequacy or operations','old_invalid_port_count':len(result),'local_40km6_count':sum(r['local_40km6_access_candidate'] is not None for r in result),'local_marine_feeder_count':sum(r['candidate_feeder'] is not None for r in result),'rows':result},ensure_ascii=False,indent=2))
