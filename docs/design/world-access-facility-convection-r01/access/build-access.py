from pathlib import Path
import json,numpy as np,math,hashlib,collections,heapq
P=Path(__file__).resolve().parent.parent; D=P/'w121-recovered'; H,W=1500,3000; R=1250000.
K=np.fromfile(D/'terrain-base/K5-z.bin','i2').reshape(H,W);S=np.fromfile(D/'terrain-base/Hstrict-z.bin','i2').reshape(H,W);L=np.fromfile(D/'terrain-base/D-land.bin','u1').reshape(H,W).astype(bool)
O=np.load(D/'ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate']; C=np.load(D/'population/catchment-maps.npz')['new_hub_index']
npath=P/'w123-terrain/pilot-network.json'; old=json.loads(npath.read_text()); alt=json.loads((P/'w123-common/local-service-alternatives.json').read_text()); demand=json.loads((P/'w123-demand/pilot-demand.json').read_text());dm={p['hub_id']:p for p in demand['pilots']};at={(p['terrain'],p['hub_id']):p for p in alt['results']}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def center(i):
 r,c=divmod(i,W); lon=(c+.5)*2*np.pi/W-np.pi;lat=np.arcsin(1-2*(r+.5)/H)
 return np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
def sampler(p,terrain):
 u=center(p['center_native_cell_id']);lo=np.arctan2(u[1],u[0]);east=np.array([-np.sin(lo),np.cos(lo),0]);north=np.cross(u,east);owner=p['owner_index'];cid=p['catchment_index']; Z=K if terrain=='K5' else S
 def sample(xy):
  xy=np.asarray(xy); d=np.linalg.norm(xy,axis=1);s=d/R
  v=np.cos(s)[:,None]*u+np.divide(np.sin(s),d,out=np.zeros_like(d),where=d>0)[:,None]*(xy[:,0,None]*east+xy[:,1,None]*north)
  lon=np.arctan2(v[:,1],v[:,0]);lat=np.arcsin(np.clip(v[:,2],-1,1));r=(1-np.sin(lat))*H/2-.5;c=(lon+np.pi)*W/(2*np.pi)-.5
  r0=np.floor(r).astype(int);c0=np.floor(c).astype(int);dr=r-r0;dc=c-c0;rn=np.clip(np.rint(r).astype(int),0,H-1);cn=np.rint(c).astype(int)%W
  valid=L[rn,cn]&(O[rn,cn]==owner)&(C[rn,cn]==cid)&(rn*W+cn==p['center_native_cell_id']);q=np.zeros(len(r));wt=np.zeros(len(r))
  for a,b,w in [(r0,c0,(1-dr)*(1-dc)),(r0,c0+1,(1-dr)*dc),(r0+1,c0,dr*(1-dc)),(r0+1,c0+1,dr*dc)]:
   a=np.clip(a,0,H-1);b=b%W; ok=L[a,b]&(O[a,b]==owner)&(C[a,b]==cid);wt+=w*ok;q+=w*ok*Z[a,b]
  return np.divide(q,wt,out=np.zeros_like(q),where=wt>0),valid&(wt>0)
 return sample
def path_screen(points,sample,halfwidth,limit=2.0):
 # Footprint strip at 0.75m max longitudinal sample; endpoints and transverse width sampled.
 xy=[];zz=[];length=0
 for a,b in zip(points,points[1:]):
  a=np.asarray(a);b=np.asarray(b);delta=b[:2]-a[:2];d=np.linalg.norm(delta);dz=b[2]-a[2]
  if d<1e-8:
   # stairs vertical riser: evaluate at shared plan position on both vertical endpoints.
   if abs(dz)>1e-9:xy.extend([a[:2],b[:2]]);zz.extend([a[2],b[2]])
   length+=abs(dz);continue
  n=max(2,math.ceil(d/.75)+1);t=np.linspace(0,1,n);q=a+t[:,None]*(b-a);nrm=np.array([-delta[1],delta[0]])/d
  for side in [-halfwidth,0,halfwidth]:
   xy.extend(q[:,:2]+side*nrm);zz.extend(q[:,2])
  length+=math.hypot(d,dz)
 xyz=np.asarray(xy); zz=np.array(zz); ground,ok=sample(xyz);gap=zz-ground
 if not np.all(ok):return None,'footprint_outside_same_native_cell'
 if np.max(np.abs(xyz))>600+1e-7:return None,'footprint_outside_district'
 cut=max(0,-min(gap));fill=max(0,max(gap)); 
 if max(cut,fill)>limit:return None,'cut_fill_exceeds_candidate_limit'
 return dict(length_m=length,max_cut_m=float(cut),max_fill_m=float(fill),sample_count=len(zz),xy_bounds_m=[xyz.min(axis=0).tolist(),xyz.max(axis=0).tolist()]),None
def stair(d,z0,z1):
 dz=z1-z0;n=math.ceil(abs(dz)/.17)
 if not n:return None
 rise=abs(dz)/n
 if rise<.102:return None
 f=math.ceil(n/12); fs=[n//f+(j<n%f) for j in range(f)]
 tread=.30; xstep=n*tread;land=(d-xstep)/(f+1)
 if land<1.8:return None
 pts=[[0,0,z0]];x=0;z=z0;sgn=1 if dz>0 else -1;flight=[]
 for count in fs:
  x+=land;pts.append([x,0,z]);flight.append(count)
  for _ in range(count):
   x+=tread;pts.append([x,0,z]);z+=sgn*rise;pts.append([x,0,z])
 pts.append([d,0,z1]);return pts,dict(step_count=n,riser_m=rise,tread_m=tread,flight_steps=flight,landing_run_m=land,width_clear_m=1.8,headroom_design_m=2.1,handrails=True,stair_access_only=True)
def ramp(d,z0,z1):
 dz=z1-z0;n=max(1,math.ceil(abs(dz)/.75));rise=dz/n;landing=2.0
 # End and intermediate rectangular landing runs; horizontal length kept separate from run geometry.
 adv=(d-(n+1)*landing)/n
 if adv<3.0:return None,'turn_pitch_insufficient'
 required=abs(rise)/.075;amp=math.sqrt(max(0,required**2-adv**2))
 if amp>12:return None,'corridor_width_exceeds_limit'
 # y alternates around alignment; first/last transition is shorter; even n okay.
 yy=[0]+[(1 if i%2 else -1)*amp for i in range(1,n)]+[0]
 pts=[[0,0,z0]];x=0;z=z0;slopes=[];runs=[];segments=[]
 for j in range(n):
  x+=landing;pts.append([x,yy[j],z]);a=np.array(pts[-1][:2]);x+=adv;z=z0+(j+1)*rise;pts.append([x,yy[j+1],z]);b=np.array(pts[-1][:2]);segments.append((a,b));ll=np.linalg.norm((b-a));slopes.append(abs(rise)/ll*100);runs.append(ll)
 pts.append([d,0,z1])
 if max(slopes)>7.5+1e-8:return None,'actual_running_slope'
 # Conservative separation: nonadjacent runs require full width and reserved corridor margin.
 def pointseg(p,a,b):
  q=b-a;return np.linalg.norm(p-(a+np.clip(np.dot(p-a,q)/np.dot(q,q),0,1)*q))
 for i,(a,b) in enumerate(segments):
  for j,(c,d0) in enumerate(segments):
   if j<=i+1:continue
   if min(pointseg(a,c,d0),pointseg(b,c,d0),pointseg(c,a,b),pointseg(d0,a,b))<2.4:return None,'nonadjacent_run_clearance'
 return (pts,dict(run_count=n,max_rise_per_run_m=abs(rise),run_horizontal_m=runs,max_running_grade_pct=max(slopes),landing_clear_size_m=[2.0,2.0],cross_slope_design_pct=0.0,width_clear_m=1.8,handrails=True,edge_protection=True,accessible_route_design_only=True,maximum_lateral_offset_m=amp)),None
def transform(pts,a,b):
 a=np.asarray(a);b=np.asarray(b);v=(b-a)/np.linalg.norm(b-a);n=np.array([-v[1],v[0]]);return [[float(x) for x in [*(a+u*v+w*n),z]] for u,w,z in pts]
def reachable(p,terrain,added,mode):
 ns=[n['id'] for n in p['nodes']];adj=collections.defaultdict(set);k='_K5' if terrain=='K5' else ''
 for e in p['edges']:
  if e['geometry_class']!='district':continue
  g=e['max_grade_K5_pct'] if terrain=='K5' else e['max_grade_Hstrict_pct']
  if e['walk'+k+'_ok'] and (mode!='accessible' or g<=5.0):
   adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
 for e in added:
  if mode=='accessible' and e['kind']!='ramp':continue
  adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
 reach={}
 for r in p['residential']:
  seen={r};q=[r]
  while q:
   a=q.pop()
   for b in adj[a]-seen:seen.add(b);q.append(b)
  reach[r]=seen
 cnt=0;missing=collections.Counter();assign=[]
 q=at[(terrain,p['hub_id'])]
 for e in dm[p['hub_id']]['trips']:
  if e['direction']!='outbound':continue
  r=e['origin'];role=e['destination'];dests=[role]+[c['additional_candidate_grid_node'] for c in q['proposed_additional_roles'] if c['role']==role and r in c['residential_zones']]
  dest=next((d for d in dests if d in reach[r]),None)
  if dest:cnt+=e['persons']
  else:missing[role]+=e['persons']
  assign.append(dict(origin=r,role=role,persons=e['persons'],geometry_reachable=bool(dest)))
 return cnt,dict(missing),assign
out=[];summary=[]
for p in old['pilots']:
 nd={n['id']:n for n in p['nodes']}
 for terrain in ['K5','Hstrict']:
  k='_K5' if terrain=='K5' else '';zk='z_K5_m' if terrain=='K5' else 'z_Hstrict_m';s= sampler(p,terrain)
  cand=[];rejected=collections.Counter()
  if p['hub_id'] in ('N18-U04','N21-U05'):
   for e in p['edges']:
    if e['geometry_class']!='district':continue
    g=e['max_grade_K5_pct'] if terrain=='K5' else e['max_grade_Hstrict_pct'];a,b=nd[e['from']],nd[e['to']]
    xy0=[a['x_m'],a['y_m']];xy1=[b['x_m'],b['y_m']];d=float(np.linalg.norm(np.subtract(xy1,xy0)));z0,z1=a[zk],b[zk]
    if g<=5:continue
    for typ in ['ramp','stairs'] if not e['walk'+k+'_ok'] else ['ramp']:
     if typ=='ramp':q,reason=ramp(d,z0,z1)
     else:q=stair(d,z0,z1);reason='stairs_fit' if q is None else None
     if q is None:rejected[typ+':'+reason]+=1;continue
     pts,params=q;points=transform(pts,xy0,xy1)
     chk,reason=path_screen(points,s,1.2)
     if chk is None:rejected[typ+':'+reason]+=1;continue
     if typ=='ramp':grade=params['max_running_grade_pct'];speed=.9
     else:grade=None;speed=.55
     edge=dict(id='A124_'+terrain+'_'+e['id']+'_'+typ,from_=e['from'],to=e['to'],source_edge_id=e['id'],kind=typ,geometry_pass=True,structure_verified=False,ground_verified=False,ownership_verified=False,capacity_verified=False,geometry_class='synthetic_district_'+typ,provisional_persons_per_hour=360 if typ=='stairs' else 450,planned_speed_m_s=speed,max_segment_grade_pct=grade,**chk,parameters=params,points_xyz_m=points);edge['from']=edge.pop('from_');cand.append(edge)
  # Selection: first ramp candidates spanning accessible graph; then stairs to connect walk components.
  # Select deterministic minimal component-changing additions, avoids building every 100m corridor on speculation.
  def choose(cands,mode):
   parent={n['id']:n['id'] for n in p['nodes']}
   def f(x):
    while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
    return x
   def u(a,b):a,b=f(a),f(b);parent[a]=b;return a!=b
   for e in p['edges']:
    if e['geometry_class']=='district' and e['walk'+k+'_ok'] and (mode!='accessible' or (e['max_grade_K5_pct'] if terrain=='K5' else e['max_grade_Hstrict_pct'])<=5):u(e['from'],e['to'])
   return [e for e in sorted(cands,key=lambda x:(x['length_m'],x['id'])) if u(e['from'],e['to'])]
  ramps=choose([e for e in cand if e['kind']=='ramp'],'accessible');stairs=choose([e for e in cand if e['kind']=='stairs']+ramps,'walk');chosen={e['id']:e for e in ramps+stairs};selected=list(chosen.values())
  modes={}
  for mode in ['walk','accessible']:
   base=reachable(p,terrain,[],mode);pro=reachable(p,terrain,selected,mode)
   modes[mode]=dict(baseline=base[0],candidate=pro[0],baseline_missing=base[1],candidate_missing=pro[1])
  out.append(dict(hub_id=p['hub_id'],terrain=terrain,added_edges=selected,new_nodes=[],evaluated_candidate_count=len(cand),rejections=dict(rejected),scope='district only; no new macro / ALT edges'))
  summary.append(dict(hub_id=p['hub_id'],terrain=terrain,selected_ramps=sum(e['kind']=='ramp' for e in selected),selected_stairs=sum(e['kind']=='stairs' for e in selected),candidate_ramp_count=sum(e['kind']=='ramp' for e in cand),candidate_stair_count=sum(e['kind']=='stairs' for e in cand),**modes))
  print(summary[-1],flush=True)
doc=dict(status='candidate-only physical geometry; no actual works, accessibility certification, structural safety or service performance. Old graph unchanged.',criteria={'ramp_running_pct':7.5,'ramp_rise_m':.75,'landing_m':2,'walk_width_m':1.8,'footprint_halfwidth_m':1.2,'cut_fill_limit_m':2,'stairs_max_steps_per_flight':12,'accessibility_existing_surface_max_pct':5,'bridge':'not attempted; no water or unsupported gap identified by native/source land edges; no structural claim'},source_sha256={'network':digest(npath),'local_roles':digest(P/'w123-common/local-service-alternatives.json'),'demand':digest(P/'w123-demand/pilot-demand.json')},pilots=out,summary=summary)
(P/'w124-access/network-candidate.json').write_text(json.dumps(doc,indent=2)+'\n')
