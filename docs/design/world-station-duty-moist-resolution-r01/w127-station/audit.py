from pathlib import Path
import json,hashlib,itertools,collections,numpy as np,math
P=Path(__file__).resolve().parent.parent
OUT=P/'w127-station'; exec(compile((P/'w124-access/build-access.py').read_text().split('out=[];summary=[]')[0],'sample','exec'))
def load(p):return json.load(open(P/p))
baseline=load('w126-access/station-network.json')
forms=load('w125-facilities/facility-candidates.json')
geom={p['hub_id']:p for p in old['pilots']}
def digest_path(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def overlap(A,B):
 A=np.array(A);B=np.array(B)
 if np.any(np.min(A,axis=0)>=np.max(B,axis=0)-1e-7) or np.any(np.min(B,axis=0)>=np.max(A,axis=0)-1e-7):return False
 for poly in (A,B):
  e=np.roll(poly,-1,axis=0)-poly; normals=e[:,[1,0]]*np.array([1,-1]); normals=normals/np.linalg.norm(normals,axis=1)[:,None]
  for n in normals:
   a=A@n;b=B@n
   if min(a.max(),b.max())<=max(a.min(),b.min())+1e-7:return False
 return True
def polyarea(q):
 q=np.array(q);a=q-q[0];return abs(np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1))*.5)
def strip(a,b,w):
 a=np.array(a[:2]);b=np.array(b[:2]);d=b-a
 if np.linalg.norm(d)<1e-8:return None
 n=d[[1,0]]*np.array([-1,1])/np.linalg.norm(d)*w
 return [a+n,b+n,b-n,a-n]
def check(x,file):
 counts=collections.Counter(); rows=[]; maxgap=0.; overlaps=[]
 for p0,p in zip(baseline['pilots'],x['pilots'],strict=True):
  h,t=p['hub_id'],p['terrain'];assert (h,t)==(p0['hub_id'],p0['terrain']); assert p['new_nodes']==p0['new_nodes']
  s=sampler(geom[h],t); nodes={a['id']:a for a in p['new_nodes']}; F=[]; Q=[]
  forms_h=[f for f in forms['facilities'] if f['hub_id']==h and f.get('geometry_screen_pass') and f.get('placement')]
  F += [('building',f['facility_id'],f['placement']['polygon_m']) for f in forms_h]
  for a,b in zip(p0['added_edges'],p['added_edges'],strict=True):
   assert [a[k] for k in ('id','from','to','kind','points_xyz_m')]==[b[k] for k in ('id','from','to','kind','points_xyz_m')]
   counts['edges_preserved']+=1
   if a['kind']=='inclined_lift':
    assert a['parameters']==b['parameters']
    assert a['cycle']['cabin_persons']==b['cycle']['cabin_persons']==8
    cc=b['cycle']; tr=cc['travel_seconds_one_way']; dwell=cc['dwell_seconds_each_terminal']
    assert abs(cc['headway_seconds_per_direction']-2*(tr+dwell))<1e-8
    assert abs(cc['shared_persons_per_hour']-16*3600/cc['headway_seconds_per_direction'])<1e-8
    assert cc['single_cabin'];counts['mechanical_capacity']+=1
    em=b['parameters']['emergency_egress']; width=1.5
    for aa,bb in [(em['points_xyz_m'][0],em['points_xyz_m'][-1])]+list(em['platform_connectors_xyz_m']):
     f=strip(aa,bb,1.2)
     if f is not None:F.append(('egress',b['id'],f))
   else:width=b.get('footprint_halfwidth_m',1.2)
   if b.get('geometry_class')!='station_connector_candidate':
    for aa,bb in zip(b['points_xyz_m'],b['points_xyz_m'][1:]):
     f=strip(aa,bb,width)
     if f is not None:F.append(('track_path',b['id'],f))
  for st0,st in zip(p0['terminal_nodes'],p['terminal_nodes'],strict=True):
   assert st0['node_id']==st['node_id']; assert st['queue_spillover_allowed']==False
   assert st['common_circulation_polygon_xy_m']==st0['common_circulation_polygon_xy_m']
   F.append(('core',st['node_id'],st['common_circulation_polygon_xy_m']))
   for a,b in zip(st0['docks'],st['docks'],strict=True):
    id=b['dock_node_id']; assert id==a['dock_node_id']; assert b['lift_edge_id']==a['lift_edge_id']
    assert b['queue_capacity_persons']>=2
    polys=b['polygons_xy_m']; ar=polyarea(polys['queue']);assert abs(ar-b['queue_area_m2'])<1e-7 and b['queue_capacity_persons']<=ar/1.5+1e-7
    q=np.array(polys['queue']);d0=np.linalg.norm(q[1]-q[0]);d1=np.linalg.norm(q[3]-q[0])
    uv=np.array([q[0]+i*(q[1]-q[0])+j*(q[3]-q[0]) for i in np.linspace(0,1,math.ceil(d0/.25)+1) for j in np.linspace(0,1,math.ceil(d1/.25)+1)])
    g,ok=s(uv); gap=float(max(abs(g-nodes[id]['z_m'])));maxgap=max(maxgap,gap)
    assert np.all(ok) and max(abs(uv).ravel())<=600+1e-8 and gap<=3+1e-8; counts['ground_samples']+=len(uv)
    for k in ['dock','transfer_arm','common_circulation']:assert polys[k]==a['polygons_xy_m'][k]
    assert abs(polyarea(a['polygons_xy_m']['queue'])-3)<1e-8
    counts['queue_areas']+=1
    Q.append(('queue',id,polys['queue']))
    for k in ['dock','transfer_arm']:F.append((k,id,polys[k]))
  for a,b in itertools.combinations(Q,2):
   counts['queue_pair_tests']+=1
   if overlap(a[2],b[2]):overlaps.append((h,t,a[:2],b[:2]))
  for a in Q:
   for b in F:
    counts['queue_fixed_tests']+=1
    if overlap(a[2],b[2]):overlaps.append((h,t,a[:2],b[:2]))
  rows.append(dict(hub=h,terrain=t,queues=len(Q),slots=sum(d['queue_capacity_persons'] for st in p['terminal_nodes'] for d in st['docks']),area_m2=sum(polyarea(q[2]) for q in Q)))
 assert not overlaps, overlaps
 return dict(file=file,sha256=digest_path(OUT/file),counts=dict(counts),max_sampled_formation_m=maxgap,rows=rows)
assert overlap([[0,0],[2,0],[2,2],[0,2]],[[1,1],[3,1],[3,3],[1,3]])
assert not overlap([[0,0],[2,0],[2,2],[0,2]],[[2,0],[4,0],[4,2],[2,2]])
results=[check(load('w127-station/'+f),f) for f in ['queue-expanded.json','station-network.json','dwell35.json']]
(OUT/'audit.json').write_text(json.dumps(results,indent=2)+'\n')
print([(r['file'],r['counts'],r['max_sampled_formation_m']) for r in results])
