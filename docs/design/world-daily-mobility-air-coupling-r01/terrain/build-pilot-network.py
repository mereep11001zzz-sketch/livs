import numpy as np,json,pathlib,hashlib,math
P=pathlib.Path('../w121-recovered');H,W=1500,3000;R=1250000.
K=np.fromfile(P/'terrain-base/K5-z.bin','i2').reshape(H,W);S=np.fromfile(P/'terrain-base/Hstrict-z.bin','i2').reshape(H,W);L=np.fromfile(P/'terrain-base/D-land.bin','u1').reshape(H,W).astype(bool);O=np.load(P/'ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'];C=np.load(P/'population/catchment-maps.npz')['new_hub_index']
hubs={x['hub_id']:x for x in json.load(open(P/'routes-source/hubs.json'))};pop=np.load(P/'population/population-candidate.npz');U=pop['urban_population'];T=pop['rural_population'];sites={x['hub_id']:x for x in json.load(open('../w121-sites/site-candidate-ledger.json'))}
tr={n:{x['hub_id']:x for x in json.load(open(f'../w122-center-transport/{n}/hub-access-records.json'))} for n in ['K5','Hstrict']}
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();assert sha(K)=='238cb9e2882a2feaa06c53fcf885c29c79fdea224fc66924c4414d3dc3fd6cc0' and sha(S)=='64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b'
pilots=['N08-U01','N15-U01','N18-U04','N21-U05','N25-U02','N02-U05']
# Fixed local design probes, not inferred historical building positions.
roles={(0,0):'HISTORIC',(-400,-400):'R1',(400,-400):'R2',(-400,400):'R3',(400,400):'R4',(300,100):'WORK',(-200,300):'SCHOOL',(100,-100):'SHOP',(-100,0):'CLINIC',(0,-300):'TRANSIT'}
def xyz(lon,lat):return np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
def lonlat(u):return math.atan2(u[1],u[0]),math.asin(float(np.clip(u[2],-1,1)))
def center(i):
 r,c=divmod(i,W);return xyz((c+.5)*2*np.pi/W-np.pi,np.arcsin(1-2*(r+.5)/H))
def gdist(a,b):return R*2*np.arcsin(min(1,float(np.linalg.norm(a-b))/2))
def slerp(a,b,t):
 d=gdist(a,b)/R
 if d<1e-12:return a.copy()
 v=(np.sin((1-t)*d)*a+np.sin(t*d)*b)/np.sin(d);return v/np.linalg.norm(v)
out=[]
for hid in pilots:
 h=hubs[hid];i=h['cell_id'];rr,cc=divmod(i,W);owner=int(O[rr,cc]);cid=int(C[rr,cc]);u=center(i);lo,la=lonlat(u);east=np.array([-np.sin(lo),np.cos(lo),0]);north=np.cross(u,east)
 assert L[rr,cc] and cid==h['map_index']
 def point(x,y):
  d=math.hypot(x,y)/R
  if d==0:return u.copy()
  v=(x*east+y*north)/math.hypot(x,y);return np.cos(d)*u+np.sin(d)*v
 def local(v):
  d=gdist(u,v)
  if d<1e-7:return 0.,0.
  w=v-np.dot(v,u)*u;w/=np.linalg.norm(w);return float(d*np.dot(w,east)),float(d*np.dot(w,north))
 def sample(v):
  lon,lat=lonlat(v);r=(1-np.sin(lat))*H/2-.5;c=(lon+np.pi)*W/(2*np.pi)-.5;r0=int(np.floor(r));c0=int(np.floor(c));dr=r-r0;dc=c-c0
  rn=int(np.clip(np.rint(r),0,H-1));cn=int(np.rint(c))%W;valid=bool(L[rn,cn] and O[rn,cn]==owner and C[rn,cn]==cid)
  weights=[];ks=[];ss=[]
  for a,b,w in [(r0,c0,(1-dr)*(1-dc)),(r0,c0+1,(1-dr)*dc),(r0+1,c0,dr*(1-dc)),(r0+1,c0+1,dr*dc)]:
   if 0<=a<H and L[a,b%W] and O[a,b%W]==owner and C[a,b%W]==cid and w>1e-10:weights.append(w);ks.append(K[a,b%W]);ss.append(S[a,b%W])
  if not weights:return None,None,False,0,rn*W+cn
  return float(np.average(ks,weights=weights)),float(np.average(ss,weights=weights)),valid,len(weights),rn*W+cn
 nodes={};vec={};edges=[]
 def add_node(name,v,role='GRID'):
  x,y=local(v);k,s,ok,n,c=sample(v);nodes[name]={'id':name,'x_m':x,'y_m':y,'z_m':s,'z_K5_m':k,'z_Hstrict_m':s,'role':role,'valid_land_territory_catchment':ok,'interpolation_support_count':n,'nearest_native_cell_id':c};vec[name]=v
 def add_edge(a,b,kind='district',native_permission=None):
  v,w=vec[a],vec[b];horizontal=gdist(v,w);n=5;points=[slerp(v,w,t) for t in np.linspace(0,1,n)];q=[sample(p) for p in points];valid=all(x[2] for x in q);edge_valid=valid and all(x[0] is not None and x[1] is not None for x in q)
  if not edge_valid:return
  dd=[gdist(x,y) for x,y in zip(points,points[1:])];dk=np.diff([x[0] for x in q]);ds=np.diff([x[1] for x in q]);gk=float(np.max(abs(dk)/dd*100));gs=float(np.max(abs(ds)/dd*100));lk=float(np.sum(np.hypot(dd,dk)));ls=float(np.sum(np.hypot(dd,ds)))
  pk,ps=native_permission if native_permission is not None else (True,True)
  walk=bool(ps and gs<=12+1e-9);road=bool(ps and gs<=6+1e-9);wk=bool(pk and gk<=12+1e-9);rk=bool(pk and gk<=6+1e-9)
  edges.append({'id':f'E{len(edges)+1:05d}','from':a,'to':b,'length_m':ls,'horizontal_length_m':horizontal,'length_K5_m':lk,'max_grade_pct':gs,'max_grade_Hstrict_pct':gs,'max_grade_K5_pct':gk,'walk_ok':walk,'road_ok':road,'bus_ok':road,'walk_K5_ok':wk,'road_K5_ok':rk,'bus_K5_ok':rk,'geometry_class':kind,'sample_count':n,'both_terrain_computed':True})
 # metric district within ±600m, grid links not actual roads. Fixed center exact native anchor.
 coords={}
 for y in range(-600,601,100):
  for x in range(-600,601,100):
   role=roles.get((x,y),'GRID');name=role if role!='GRID' else f'G_{x:+04d}_{y:+04d}'
   add_node(name,point(x,y),role);coords[x,y]=name
 assert abs(nodes['HISTORIC']['z_m']-int(S[rr,cc]))<1e-5
 for (x,y),a in coords.items():
  for p in [(x+100,y),(x,y+100)]:
   if p in coords:add_edge(a,coords[p])
 # Native historical→service path only if verified W122 path record exists; interpolation does not create missing connections.
 cand=(sites.get(hid) or {}).get('preferred_min_radius_candidate');alt=None
 if cand:
  j=int(cand['center']['cell_id']);add_node('ALT',center(j),'ALT');paths={n:tr[n][hid]['historic_to_site'] for n in ['K5','Hstrict']};p=paths['Hstrict']['12'] or paths['K5']['12'];chain=['HISTORIC']
  if p is not None:
   native=p['path_cells'];assert native[0]==i and native[-1]==j
   for z,(a,b) in enumerate(zip(native,native[1:])):
    va,vb=center(a),center(b);steps=max(1,math.ceil(gdist(va,vb)/100))
    for t in range(1,steps+1):
     last=(z==len(native)-2 and t==steps);name='ALT' if last else f'ALT_PATH_{z:02d}_{t:03d}'
     if not last:add_node(name,slerp(va,vb,t/steps),'ALT_ROUTE')
     add_edge(chain[-1],name,'native_route_interpolated',(paths['K5']['12'] is not None,paths['Hstrict']['12'] is not None));chain.append(name)
  alt={'node_id':'ALT','native_cell_id':j,'original_W121_distance_km':cand['center']['distance_km'],'verified_native_path_K5':paths['K5']['12'],'verified_native_path_Hstrict':paths['Hstrict']['12'],'path_node_ids':chain if len(chain)>1 else [],'no_inferred_connection':p is None}
 # local role nodes all represent actual design probes; invalid land role remains isolated.
 out.append({'hub_id':hid,'country_id':h['country_id'],'center_native_cell_id':i,'historic_node_id':'HISTORIC','old_population_urban':int(U[rr,cc]),'old_population_rural':int(T[rr,cc]),'owner_index':owner,'catchment_index':cid,'nodes':list(nodes.values()),'edges':edges,'facilities':{r:r for r in ['WORK','SCHOOL','SHOP','CLINIC','TRANSIT']},'residential':['R1','R2','R3','R4'],'alternate_service':alt,'grid_step_m':100,'district_half_extent_m':600,'geometry':'synthetic metric interpolation of native coarse K5/Hstrict; probes not built or historical facilities','role_positions_verified_land':{n:nodes[n]['valid_land_territory_catchment'] for n in list(roles.values())}})
 print(hid,'nodes',len(nodes),'edges',len(edges),'walk',sum(e['walk_ok'] for e in edges),'road',sum(e['road_ok'] for e in edges),'alt',alt is not None)
doc={'status':'synthetic metric candidate only, no verified fine DEM, roads, facility capacity, actual construction or adopted urban role','pilots':out,'criteria':{'grid_step_m':100,'probe_half_extent_m':600,'walk_grade_cap_percent':12,'road_bus_grade_cap_percent':6,'edge_subsamples':5,'land_territory_catchment_gate':'all five samples nearest native land and same owner/catchment; positive bilinear support only same owner/catchment land','geometry_length':'spherical horizontal plus piecewise vertical length; Hstrict default; K5 separate','ALT_native_path':'only actual W122 route path cells, fine interpolated subdivisions, no invented links'},'source_sha':{'K5':sha(K),'Hstrict':sha(S),'land':sha(L),'owner':sha(O),'catchment':sha(C),'urban':sha(U),'rural':sha(T)}}
pathlib.Path('pilot-network.json').write_text(json.dumps(doc,indent=2));print('saved',len(out))
