"""W121 actual path candidate comparison fixed IDs/sites vs local service points. Not facility feasibility."""
import sys,json,pathlib,numpy as np,hashlib
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
s=pathlib.Path(sys.argv[1]);zp=pathlib.Path(sys.argv[2]);o=pathlib.Path(sys.argv[3]);sitepath=pathlib.Path(sys.argv[4]) if len(sys.argv)>4 else None
z=np.fromfile(zp,'<i2');p=np.load(s/'combined-land-topology.npz');L=p['landmask'].ravel();T=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();U=np.load(s/'catchment-maps.npz')['new_hub_index'].ravel();hubs={h['hub_id']:h for h in json.load(open(s/'hubs.json'))}
sites={}
if sitepath:
 j=json.load(open(sitepath));r=j.get('rows',j) if isinstance(j,dict) else j
 if isinstance(r,list):sites={x['hub_id']:int(x['site_cell_id']) for x in r if x.get('site_cell_id') is not None}
 elif isinstance(r,dict):sites={k:int(v) for k,v in r.items() if isinstance(v,(int,float))}
 else:raise ValueError('schema')
for h,c in sites.items():assert L[c] and T[c]==T[hubs[h]['cell_id']] and U[c] in (0,hubs[h]['map_index'])
def km(a,b):
 a=np.asarray(a);b=np.asarray(b);r,c=np.divmod(a,3000);rr,cc=np.divmod(b,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
def expand(turn):
 p=[int(turn[0])]
 for x,y in zip(turn,turn[1:]):
  r,c=divmod(x,3000);rr,cc=divmod(y,3000)
  if c==cc:
   st=3000 if y>x else -3000;p.extend(range(x+st,y+st,st))
  elif r==rr:
   d=(cc-c+1500)%3000-1500;st=1 if d>0 else -1;p.extend(r*3000+(c+i*st)%3000 for i in range(1,abs(d)+1))
  else:raise ValueError((x,y))
 return np.array(p,np.int32)
def route(path,a,b,width,limits=[6,12,None],local_hub=None):
 anchors=np.r_[path,a,b];r,c=np.divmod(anchors,3000);assert c.max()-c.min()<1500
 r0=max(0,r.min()-width);r1=min(1500,r.max()+width+1);c0=max(0,c.min()-width);c1=min(3000,c.max()+width+1)
 H=r1-r0;W=c1-c0;glob=(np.arange(r0,r1)[:,None]*3000+np.arange(c0,c1)[None,:]).ravel();ids=np.arange(H*W).reshape(H,W);rr,cc=np.divmod(anchors,3000);seed=np.ones((H,W),bool);seed[rr-r0,cc-c0]=False
 permitted=np.unique(T[path]);assert T[a] in permitted and T[b] in permitted
 m=(distance_transform_edt(seed)<=width)&L[glob].reshape(H,W)&np.isin(T[glob],permitted).reshape(H,W)
 if local_hub:
  old=hubs[local_hub]['cell_id'];m &= ((U[glob]==0)|(U[glob]==hubs[local_hub]['map_index'])).reshape(H,W)&(km(old,glob)<=40+1e-9).reshape(H,W)
 def loc(c):rr,cc=divmod(int(c),3000);return (rr-r0)*W+cc-c0
 u,v=loc(a),loc(b);assert m.ravel()[u] and m.ravel()[v]
 ok=m[:,:-1]&m[:,1:];ok2=m[:-1,:]&m[1:,:];i=np.r_[ids[:,:-1][ok],ids[:-1,:][ok2]];j=np.r_[ids[:,1:][ok],ids[1:,:][ok2]]
 x,y=glob[i],glob[j];dist=km(x,y);grade=abs(z[x].astype(float)-z[y])/(10*dist);res={}
 for th in limits:
  keep=np.ones(len(i),bool) if th is None else grade<=th
  ii,jj,dd=i[keep],j[keep],dist[keep];mat=coo_matrix((np.r_[dd,dd],(np.r_[ii,jj],np.r_[jj,ii])),shape=(len(glob),len(glob))).tocsr()
  ds,pr=dijkstra(mat,indices=u,return_predecessors=True)
  if not np.isfinite(ds[v]):res[str(th)]=None;continue
  q=[v]
  while q[-1]!=u:q.append(int(pr[q[-1]]));assert q[-1]>=0 and len(q)<=len(glob)
  p=glob[q[::-1]]; assert L[p].all() and set(T[p])<=set(permitted) and p[0]==a and p[-1]==b
  d=km(p[:-1],p[1:]);g=abs(np.diff(z[p].astype(float)))/(10*d)
  res[str(th)]={'path_cells':p.tolist(),'distance_km':float(d.sum()),'max_ground_grade_pct':float(g.max(initial=0)),'territory_transition_count':int(np.count_nonzero(np.diff(T[p]))),'width_cells':width}
 return res
wanted=['ROAD-0059','ROAD-0160','ROAD-0203','ROAD-0201','ROAD-0283','ROAD-0202','ROAD-0200'];rows=[]
for e in json.load(open(s/'road-corridors.json')):
 if e['id'] not in wanted:continue
 old=expand(e['path_turn_cells']);u,v=e['from_hub'],e['to_hub'];a,b=hubs[u]['cell_id'],hubs[v]['cell_id'];assert old[0]==a and old[-1]==b
 A,B=sites.get(u,a),sites.get(v,b);d=km(old[:-1],old[1:]);g=abs(np.diff(z[old].astype(float)))/(10*d)
 r={'old_route_id':e['id'],'from_hub':u,'to_hub':v,'historic_endpoints':[a,b],'candidate_service_endpoints':[A,B],'historic_endpoints_z_m':[int(z[a]),int(z[b])],'candidate_service_endpoints_z_m':[int(z[A]),int(z[B])],'old_path_cells':old.tolist(),'old_fixed_route_max_grade_pct':float(g.max()),'old_distance_km':float(d.sum()),'candidates':{}}
 for name,S,E in [('historic',a,b),('local_service',A,B)]:
  if name=='local_service' and (a,b)==(A,B):
   r['candidates'][name]=r['candidates']['historic'];continue
  # comparison width escalation; preserve endpoint identities rather than claiming relocation
  q=route(old,S,E,30)
  if any(q[k] is None for k in ['6','12']):
   wider=route(old,S,E,90)
   q={k:q[k] if q[k] is not None else wider[k] for k in q}
  r['candidates'][name]=q
 r['local_access_historic_to_candidate_site']={}
 for h,c,C in [(u,a,A),(v,b,B)]:
  if c==C:r['local_access_historic_to_candidate_site'][h]={'same_cell':True,'6':{'path_cells':[c],'distance_km':0,'max_ground_grade_pct':0},'12':{'path_cells':[c],'distance_km':0,'max_ground_grade_pct':0}}
  else:r['local_access_historic_to_candidate_site'][h]={'same_cell':False,**route(np.array([c,C]),c,C,30,[6,12,None],h)}
 r['candidate_service_path_connects_historic_graph_6pct']=r['candidates']['local_service']['6'] is not None and all(x['6'] is not None for x in r['local_access_historic_to_candidate_site'].values())
 r['candidate_service_path_connects_historic_graph_12pct']=r['candidates']['local_service']['12'] is not None and all(x['12'] is not None for x in r['local_access_historic_to_candidate_site'].values())
 rows.append(r);print(r['old_route_id'],{k: {i:v and round(v['distance_km'],1) for i,v in q.items()} for k,q in r['candidates'].items()},r['candidate_service_path_connects_historic_graph_6pct'],r['candidate_service_path_connects_historic_graph_12pct'],flush=True)
assert len(rows)==7
o.write_text(json.dumps({'source_height_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'site_ledger_sha256':hashlib.sha256(sitepath.read_bytes()).hexdigest() if sitepath else None,'route_ids_preserved':wanted,'scope':'same historic city IDs / candidate service point separate; 30/90-cell local route width, four-neighbor actual native terrain and old allowed candidate territory labels. No physical construction, rights, rail/port connections, or capacity. Historic connection only if both local access links and intercity path pass same grade threshold.', 'rows':rows},indent=2))
