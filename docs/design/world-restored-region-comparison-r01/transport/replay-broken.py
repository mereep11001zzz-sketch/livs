"""Recheck all 22 old affected sea routes, without claiming repaired route or vessel viability."""
import json,sys,pathlib,numpy as np
s=pathlib.Path(sys.argv[1]);o=pathlib.Path(sys.argv[2]);g=np.load(s/'combined-land-topology.npz');L=g['landmask'].ravel();O=g['largest_ocean_4near'].ravel()
j=json.load(open(s/'final-territorial-allocation-candidate-impact.json'));bad={r['route_id']:r for r in j['affected_routes'] if r['mode']=='sea'};a=json.load(open(s/'sea-corridors.json'))
def expand(turn):
 p=[turn[0]]
 for a,b in zip(turn,turn[1:]):
  r,c=divmod(a,3000);rr,cc=divmod(b,3000)
  if c==cc: step=3000 if rr>r else -3000; p.extend(range(a+step,b+step,step))
  elif r==rr:
   delta=(cc-c+1500)%3000-1500;step=1 if delta>0 else -1
   p.extend(r*3000+(c+step*k)%3000 for k in range(1,abs(delta)+1))
  else:raise ValueError((a,b))
 return p
result=[]
for e in a:
 if e['id'] not in bad:continue
 p=expand(e['path_turn_cells']);assert len(p)==e['cell_count'];invalid=[c for c in p if not O[c]]
 access=[expand(v) for v in e['port_access_paths']]
 invalid_l=[c for v in access for c in v if not L[c]]
 result.append({'route_id':e['id'],'from_hub':e['from_hub'],'to_hub':e['to_hub'],'old_path_cells':len(p),'invalid_sea_cells':invalid,'invalid_port_land_cells':invalid_l,'W106_invalid_old_medium_visits':bad[e['id']]['invalid_old_medium_visits'],'state':'old route not restored; not a usable route'})
assert len(result)==22 and all(r['invalid_sea_cells'] or r['invalid_port_land_cells'] for r in result)
json.dump({'count':22,'invalid_sea_cells_visits':sum(len(r['invalid_sea_cells']) for r in result),'invalid_port_land_cells_visits':sum(len(r['invalid_port_land_cells']) for r in result),'routes':result},open(o/'broken-routes.json','w'),indent=2)
