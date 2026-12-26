import json,hashlib,math,itertools
from pathlib import Path
P=Path(__file__).resolve().parent.parent
A='w125-access/compact-network.json';F='w125-facilities/facility-candidates.json'
def read(f):return json.loads((P/f).read_text())
a=read(A);f=read(F)
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def pseg(p,a,b):
 dx=b[0]-a[0];dy=b[1]-a[1];d=dx*dx+dy*dy
 t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d)) if d else 0
 return math.hypot(p[0]-(a[0]+t*dx),p[1]-(a[1]+t*dy))
def segdist(a,b,c,d):
 if max(min(a[0],b[0]),min(c[0],d[0]))<=min(max(a[0],b[0]),max(c[0],d[0]))+1e-8 and max(min(a[1],b[1]),min(c[1],d[1]))<=min(max(a[1],b[1]),max(c[1],d[1]))+1e-8:
  if cross(a,b,c)*cross(a,b,d)<=1e-8 and cross(c,d,a)*cross(c,d,b)<=1e-8:return 0.
 return min(pseg(a,c,d),pseg(b,c,d),pseg(c,a,b),pseg(d,a,b))
def edges(p):return list(zip(p,p[1:]+p[:1]))
def inside(p,poly):
 c=[cross(a,b,p) for a,b in edges(poly)]
 return all(x>=-1e-8 for x in c) or all(x<=1e-8 for x in c)
def linepoly(x,y,p):
 if inside(x,p) or inside(y,p):return 0.
 return min(segdist(x,y,a,b) for a,b in edges(p))
def poly_overlap(a,b):
 # convex SAT strictly positive overlap with 1cm numerical tolerance; touching alone does not show interior intersection
 for poly in [a,b]:
  for x,y in edges(poly):
   z=(y[1]-x[1],x[0]-y[0]);l=math.hypot(*z)
   if l<1e-8:continue
   aa=[dot(x,z)/l for x in a];bb=[dot(x,z)/l for x in b]
   if min(max(aa),max(bb))-max(min(aa),min(bb))<=.01:return False
 return True
def min_linepoly(points,poly):
 # bounding box fast reject
 px=[x[0] for x in poly];py=[x[1] for x in poly]
 qx=[x[0] for x in points];qy=[x[1] for x in points]
 if max(qx)<min(px)-3 or min(qx)>max(px)+3 or max(qy)<min(py)-3 or min(qy)>max(py)+3:return 3.1
 return min(linepoly(x,y,poly) for x,y in zip(points,points[1:]))
hits=[];pair_count=0;facility_overlaps=[];lift_station_pairs=[];station_overlap_unknown=[];footprint_tests=0
for row in a['pilots']:
 if row['terrain']!='Hstrict':continue
 h=row['hub_id'];buildings=[x for x in f['facilities'] if x['hub_id']==h and x.get('geometry_screen_pass') and x.get('placement') and x['placement'].get('polygon_m')]
 for x,y in itertools.combinations(buildings,2):
  pair_count+=1
  if poly_overlap(x['placement']['polygon_m'],y['placement']['polygon_m']):facility_overlaps.append([h,x['facility_id'],y['facility_id']])
 station=[]
 for e in row['added_edges']:
  if not e['geometry_pass']:continue
  lines=[('path',e['points_xyz_m'],e.get('footprint_halfwidth_m',1.2))]
  em=e.get('parameters',{}).get('emergency_egress',{})
  if em.get('points_xyz_m'):lines.append(('emergency_stair',em['points_xyz_m'],em.get('footprint_halfwidth_m',1.2)))
  polys=e.get('station_rectangles_xy_m',[])
  for j,poly in enumerate(polys):station.append({'edge':e['id'],'side':j,'node':e['from'] if j==0 else e['to'],'poly':poly})
  for b in buildings:
   poly=b['placement']['polygon_m'];footprint_tests+=1
   for name,points,halfwidth in lines:
    if min_linepoly(points,poly)<halfwidth-1e-6:
     hits.append({'hub_id':h,'facility_id':b['facility_id'],'edge_id':e['id'],'part':name,'kind':e['kind']})
   for j,s in enumerate(polys):
    if poly_overlap(s,poly):hits.append({'hub_id':h,'facility_id':b['facility_id'],'edge_id':e['id'],'part':'station'+str(j),'kind':e['kind']})
 for x,y in itertools.combinations(station,2):
  if x['edge']==y['edge']:continue
  if poly_overlap(x['poly'],y['poly']):
   rec={'hub_id':h,'edge1':x['edge'],'edge2':y['edge'],'node1':x['node'],'node2':y['node']}
   (lift_station_pairs if x['node']==y['node'] else station_overlap_unknown).append(rec)
assert inside([0,0],[[-1,-1],[1,-1],[1,1],[-1,1]])
assert segdist([0,0],[1,1],[0,1],[1,0])==0 and abs(segdist([0,0],[1,0],[0,2],[1,2])-2)<1e-10
assert poly_overlap([[0,0],[2,0],[2,2],[0,2]],[[1,1],[3,1],[3,3],[1,3]]) and not poly_overlap([[0,0],[2,0],[2,2],[0,2]],[[2,0],[3,0],[3,1],[2,1]])
out={'scope':'Independent 2D convex footprint intersection and conservative corridor clearance; station intersections at shared node require actual shared terminal, cabin/door queue/clearance design, not automatically failure or success. Actual 3D clearance, emergency access, land/ground/civil safety remain unverified.','source_sha256':{p:hashlib.sha256((P/p).read_bytes()).hexdigest() for p in [A,F]},'facility_pair_tests':pair_count,'facility_vs_selected_edge_checks':footprint_tests,'facility_pair_overlaps':facility_overlaps,'facility_transport_intersections':hits,'shared_node_station_overlaps':lift_station_pairs,'different_node_station_overlaps':station_overlap_unknown}
(P/'w125-root/joint-clearance.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:len(v) if isinstance(v,list) else v for k,v in out.items() if k not in ['scope','source_sha256']})
print('facility transport',hits[:25]);print('same node',lift_station_pairs[:8]);print('different node',station_overlap_unknown[:8])
