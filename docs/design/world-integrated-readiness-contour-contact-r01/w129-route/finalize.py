from pathlib import Path
import json,copy,math,hashlib,collections,numpy as np,sys,itertools
P=Path(__file__).resolve().parent.parent;OUT=P/'w129-route'
exec(compile((P/'w126-access/build.py').read_text().split('def construct(')[0],'geo','exec'))
P=OUT.parent
src=P/'w128-route/route-network.json';doc=json.load(open(src))
h='N21-U05';p=next(p for p in doc['pilots'] if p['hub_id']==h and p['terrain']=='Hstrict')
base=next(q for q in old['pilots'] if q['hub_id']==h);s=sampler(base,'Hstrict')
fixed=[]
for e in p['added_edges']:
 if e.get('geometry_class')=='station_connector_candidate':continue
 for a,b in zip(e['points_xyz_m'],e['points_xyz_m'][1:]):
  rr=strip(a,b,e.get('footprint_halfwidth_m',1.2))
  if rr:fixed.append((e['id'],rr))
 if e['kind']=='inclined_lift':
  er=e['parameters']['emergency_egress']
  for a,b in [(er['points_xyz_m'][0],er['points_xyz_m'][-1])]+er['platform_connectors_xyz_m']:
   rr=strip(a,b,1.2)
   if rr:fixed.append((e['id']+'egress',rr))
for t in p['terminal_nodes']:
 fixed.append((t['node_id'],t['common_circulation_polygon_xy_m']))
 for d in t['docks']:
  for typ,pp in d['polygons_xy_m'].items():
   if typ!='common_circulation':fixed.append((d['dock_node_id']+typ,pp))
fixed.extend(('facility',pp) for pp in polys[h])
report=json.load(open(OUT/'search.json')); audits=[];new=[]
def trim(a,b,front,back):
 v=(b[:2]-a[:2])/np.linalg.norm(b[:2]-a[:2]);return strip(a[:2]+front*v,b[:2]-back*v,1.2)
for r in report['routes']:
 if r['path'] is None:continue
 pts=np.array(r['path']);segs=[(a,b) for a,b in zip(pts,pts[1:])];strips=[strip(a,b,1.2) for a,b in segs]
 # Reject any non-adjacent strip overlap or crossing with previously accepted paths.
 # At consecutive turns allow mutual overlap inside a fixed 5m radius pad;
 # strips beyond this radius must not overlap. Full pad terrain and obstacles screened.
 reasons=[];count=0;maxgap=0
 for i,(a,b) in enumerate(segs):
  v=b[:2]-a[:2];ell=np.linalg.norm(v);n=np.array([-v[1],v[0]])/ell;t=np.linspace(0,1,math.ceil(ell/.25)+1);q=a+t[:,None]*(b-a)
  xx=np.concatenate([q[:,:2]+side*n for side in np.linspace(-1.2,1.2,13)]);z=np.tile(q[:,2],13);g,ok=s(xx);count+=len(g);maxgap=max(maxgap,max(abs(g-z)))
  if not np.all(ok) or abs(xx).max()>600+1e-7 or max(abs(g-z))>3 or abs(b[2]-a[2])/ell>.05+1e-8:reasons.append('fine_terrain_or_grade')
  for j in range(i+2,len(segs)):
   if hit(strips[i],strips[j]):reasons.append('nonadjacent_overlap')
  if i+1<len(segs):
   c,d=segs[i+1]
   if hit(trim(a,b,0,5),trim(c,d,5,0)):reasons.append('adjacent_outside_pad_overlap')
  endpts=[r['start']] if i==0 else [r['end']] if i==len(segs)-1 else []
  for oid,poly in fixed:
   pp=trim(a,b,2.5 if i==0 else 0,2.5 if i==len(segs)-1 else 0) if oid in endpts else strips[i]
   if hit(pp,poly):reasons.append('fixed_overlap')
 for i,b in enumerate(pts[1:-1],1):
  # Pad surface represented at waypoint elevation; max radius 5 m. Conservative square pad,
  # with slope of adjoining segments cleared by grading transitions <=3m from terrain;
  # construction blend and cross-slope are not certified.
  pad=rect(b[:2],np.array([1.,0]),-5,5,-5,5)
  xx=b[:2]+np.array(list(itertools.product(np.arange(-5,5.01,.5),repeat=2)));gg,ok=s(xx);count+=len(gg);maxgap=max(maxgap,max(abs(gg-b[2])))
  if not np.all(ok) or abs(xx).max()>600+1e-7 or max(abs(gg-b[2]))>3:reasons.append('pad_formation')
  if any(hit(pad,poly) for _,poly in fixed):reasons.append('pad_fixed_overlap')
  for j,ss in enumerate(strips):
   if j not in (i-1,i) and hit(pad,ss):reasons.append('pad_nonadjacent_overlap')
  for j,c in enumerate(pts[1:i-1],1):
   if hit(pad,rect(c[:2],np.array([1.,0]),-5,5,-5,5)):reasons.append('pad_pad_overlap')
  if any(hit(pad,other) for other in new):reasons.append('other_path_overlap')
 if any(hit(q,other) for q in strips for other in new):reasons.append('other_path_overlap')
 chk={'start':r['start'],'end':r['end'],'length_m':r['length_m'],'tested_points':count,'max_abs_formation_m':float(maxgap),'max_grade_pct':max(float(abs(b[2]-a[2])/np.linalg.norm(b[:2]-a[:2])*100) for a,b in segs),'turns':len(pts)-2,'rejection_counts':dict(collections.Counter(reasons)),'accepted':not reasons}
 audits.append(chk);print(chk)
 if reasons:continue
 k=len(p['added_edges'])
 # Single real geometry polyline, no shortcut: replay length includes every turn.
 e=dict(id=f'W129_N21-U05_{k}',kind='path',length_m=float(sum(np.linalg.norm(b-a) for a,b in segs)),geometry_pass=True,stepfree_candidate=True,max_segment_grade_pct=chk['max_grade_pct'],planned_speed_m_s=1,provisional_persons_per_hour=360,points_xyz_m=pts.tolist(),footprint_halfwidth_m=1.2,geometry_class='W129 multisegment contour candidate',structure_verified=False,ground_verified=False,capacity_verified=False,ownership_verified=False,parameters={'turn_pad_width_m':10,'turn_pad_locations_xyz_m':pts[1:-1].tolist(),'surface_transition_verified':False},max_cut_m=chk['max_abs_formation_m'],max_fill_m=chk['max_abs_formation_m'],sample_count=count,**{'from':r['start'],'to':r['end']})
 p['added_edges'].append(e);new.extend(strips+[rect(b[:2],np.array([1.,0]),-5,5,-5,5) for b in pts[1:-1]])
doc['w129']={'source_sha256':digest(src),'audit':audits}
(OUT/'route-network.json').write_text(json.dumps(doc,indent=2)+'\n')
(OUT/'audit.json').write_text(json.dumps(doc['w129'],indent=2)+'\n')
