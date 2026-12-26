"""Independent comparison of new passive connections against W127 immutable nodes/edges.
No assertion of ground survey, building egress or actual rights.
"""
import json,math,hashlib,itertools,sys,pathlib
P=pathlib.Path('.')
a=P/'w127-station/flow-expanded.json'; b=P/'w128-route/route-network.json';c=P/'w123-terrain/pilot-network.json'
base=json.loads(a.read_text());new=json.loads(b.read_text());source=json.loads(c.read_text())
print(type(source),list(source)[:4])
# Prove original station and graph records are unchanged. Check actual 3-D length
# and endpoint position, grade, nonpowered path and source validity.
old={(p['hub_id'],p['terrain']):p for p in base['pilots']}
src={p['hub_id']:{n['id']:n for n in p['nodes']} for p in source['pilots']}
rows=[];counters={'unchanged_edges':0,'unchanged_nodes':0,'unchanged_terminals':0}
for p in new['pilots']:
 h=p['hub_id'];prior=old[h,p['terrain']]
 edges={x['id']:x for x in p['added_edges']}; assert len(edges)==len(p['added_edges'])
 for e in prior['added_edges']:assert edges[e['id']]==e;counters['unchanged_edges']+=1
 assert p['new_nodes']==prior['new_nodes'];counters['unchanged_nodes']+=len(p['new_nodes'])
 assert p['terminal_nodes']==prior['terminal_nodes'];counters['unchanged_terminals']+=len(p['terminal_nodes'])
 ids={e['id'] for e in prior['added_edges']}
 for e in p['added_edges']:
  if e['id'] in ids:continue
  assert p['terrain']=='Hstrict' and e['kind'] in ('path','stairs') and e['geometry_pass']
  assert 0<=e['max_cut_m']<=3.000001 and 0<=e['max_fill_m']<=3.000001
  nodes=src[h];a,b=e['from'],e['to'];pts=e['points_xyz_m']
  assert nodes[a]['valid_land_territory_catchment'] and nodes[b]['valid_land_territory_catchment']
  for n,pt in [(nodes[a],pts[0]),(nodes[b],pts[-1])]:
   assert math.dist(pt,[n['x_m'],n['y_m'],n['z_Hstrict_m']])<1e-5,(e['id'],pt)
  length=sum(math.dist(x,y) for x,y in zip(pts,pts[1:]))
  assert abs(length-e['length_m'])<1e-5
  grade=max((100*abs(y[2]-x[2])/max(1e-10,math.dist(x[:2],y[:2])) for x,y in zip(pts,pts[1:])),default=0)
  if e['stepfree_candidate']:assert e['kind']=='path' and grade<=5.000001 and e['max_segment_grade_pct']<=5.000001
  rows.append({'hub':h,'edge':e['id'],'kind':e['kind'],'a':a,'b':b,'length_m':length,'max_grade_pct':grade,'width_m':2*e['footprint_halfwidth_m'],'cut_m':e['max_cut_m'],'fill_m':e['max_fill_m'],'stepfree':e['stepfree_candidate']})
out={'scope':'Independent unchanged prior geometry, source-node position/land, 3D distance, gradient/formation record bounds; not an independent field survey or numerical terrain interpolation.','counters':counters,'new_paths':rows}
(P/'w128-root/route-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
